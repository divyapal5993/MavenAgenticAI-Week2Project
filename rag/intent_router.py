"""Use an LLM only to map conversation into an allowlisted retrieval request."""

from __future__ import annotations

import json
import re

from .ollama_client import OllamaClient

ALLOWED_INTENTS = {
    "missing_skills",
    "next_training",
    "team_expertise",
    "resources",
    "mentors",
    "relationship_lookup",
    "unsupported",
}

SYSTEM_PROMPT = """You route questions for an employee-training knowledge graph.
Return JSON only, with this exact shape:
{"intent":"...","entities":{"employee":null,"team":null,"skill":null,"topic":null,
"subject_type":null,"subject":null,"relationship":null}}

Allowed intents:
- missing_skills: employees lacking skills required by their work profile
- next_training: training modules to take next for an employee
- team_expertise: team/project members with a requested skill
- resources: resources linked to a module, training topic, or skill
- mentors: mentors for employees struggling with a skill/topic
- relationship_lookup: direct questions about any graph relationship. For this intent provide subject_type,
  subject, and relationship. subject_type must be employee, profile, skill, module, resource, or team.
  relationship must be HAS_PROFILE, ENROLLED_IN, HAS_SKILL, TEACHES, LINKED_RESOURCE,
  REQUIRES_SKILL, INCLUDES, or REQUIRES_MODULE. Use the named entity as the subject even when the
  requested relationship points toward it; the application supports reverse traversal.
- unsupported: everything else

Extract names exactly as the user writes them. Use recent conversation only to resolve references such as
"that employee" or "that module". Never answer the question and never invent a missing entity."""

INTENT_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"type": "string", "enum": sorted(ALLOWED_INTENTS)},
        "entities": {
            "type": "object",
            "properties": {
                key: {"type": ["string", "null"]}
                for key in ("employee", "team", "skill", "topic", "subject_type", "subject", "relationship")
            },
            "additionalProperties": False,
        },
    },
    "required": ["intent", "entities"],
    "additionalProperties": False,
}


class OllamaIntentRouter:
    def __init__(self, model: str, base_url: str = "http://localhost:11434"):
        self.client = OllamaClient(model, base_url)

    def classify(self, question: str, history: list[dict] | None = None) -> dict:
        recent = (history or [])[-6:]
        conversation = "\n".join(f"{item.get('role')}: {item.get('content')}" for item in recent)
        user_content = f"Recent conversation:\n{conversation or '(none)'}\n\nCurrent question:\n{question}"
        raw = self.client.complete(
            [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_content}],
            response_schema=INTENT_SCHEMA,
        )
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if not match:
            return {"intent": "unsupported", "entities": {}}
        try:
            parsed = json.loads(match.group(0))
        except (json.JSONDecodeError, TypeError):
            return {"intent": "unsupported", "entities": {}}
        intent = parsed.get("intent")
        entities = parsed.get("entities")
        if intent not in ALLOWED_INTENTS or not isinstance(entities, dict):
            return {"intent": "unsupported", "entities": {}}
        clean_entities = {
            key: value.strip() if isinstance(value, str) else None
            for key, value in entities.items()
            if key in {"employee", "team", "skill", "topic", "subject_type", "subject", "relationship"}
        }
        return {"intent": intent, "entities": clean_entities}

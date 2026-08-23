"""Deterministic, read-only retrieval functions for supported chatbot intents."""

from __future__ import annotations

from dataclasses import dataclass, field
from difflib import get_close_matches

import networkx as nx

from .graph_builder import node_id
from .graph_data import SKILL_ALIASES, SKILL_SCORE_THRESHOLD, STRUGGLING_SCORE_THRESHOLD


@dataclass
class QueryResult:
    answerable: bool
    intent: str
    facts: list[dict] = field(default_factory=list)
    entities: dict[str, str] = field(default_factory=dict)


def _nodes_of_kind(graph: nx.MultiDiGraph, kind: str) -> dict[str, str]:
    return {data["name"].lower(): identifier for identifier, data in graph.nodes(data=True) if data.get("kind") == kind}


def resolve_name(graph: nx.MultiDiGraph, kind: str, value: str | None) -> str | None:
    if not value:
        return None
    names = _nodes_of_kind(graph, kind)
    normalized = value.strip().lower()
    if kind == "skill":
        normalized = SKILL_ALIASES.get(normalized, value).lower()
    if normalized in names:
        return names[normalized]
    matches = get_close_matches(normalized, names, n=1, cutoff=0.82)
    return names[matches[0]] if matches else None


def _edges(graph, source, relationship):
    for _, target, data in graph.out_edges(source, data=True):
        if data.get("relationship") == relationship:
            yield target, data


def _completed_modules(graph, employee_id):
    return {
        target
        for target, edge in _edges(graph, employee_id, "ENROLLED_IN")
        if edge.get("completion_status") == "Completed"
    }


def _employee_skills(graph, employee_id):
    skills: dict[str, str] = {}
    for skill_id, edge in _edges(graph, employee_id, "HAS_SKILL"):
        skills[skill_id] = edge.get("evidence", "Explicit employee skill")
    for module_id, enrollment in _edges(graph, employee_id, "ENROLLED_IN"):
        score = enrollment.get("score")
        if enrollment.get("completion_status") == "Completed" and score is not None and score >= SKILL_SCORE_THRESHOLD:
            for skill_id, _ in _edges(graph, module_id, "TEACHES"):
                skills[skill_id] = f"Completed {graph.nodes[module_id]['name']} with score {score:g}"
    return skills


def find_missing_profile_skills(graph: nx.MultiDiGraph) -> QueryResult:
    facts = []
    for employee_id, employee in graph.nodes(data=True):
        if employee.get("kind") != "employee":
            continue
        profiles = list(_edges(graph, employee_id, "HAS_PROFILE"))
        if not profiles:
            continue
        profile_id, _ = profiles[0]
        required = {skill_id for skill_id, _ in _edges(graph, profile_id, "REQUIRES_SKILL")}
        missing = required - set(_employee_skills(graph, employee_id))
        if missing:
            facts.append({
                "employee": employee["name"],
                "profile": graph.nodes[profile_id]["name"],
                "missing_skills": sorted(graph.nodes[item]["name"] for item in missing),
            })
    return QueryResult(bool(facts), "missing_skills", facts)


def suggest_next_modules(graph: nx.MultiDiGraph, employee: str | None) -> QueryResult:
    employee_id = resolve_name(graph, "employee", employee)
    if not employee_id:
        return QueryResult(False, "next_training", entities={"employee": employee or ""})
    profiles = list(_edges(graph, employee_id, "HAS_PROFILE"))
    if not profiles:
        return QueryResult(False, "next_training")
    profile_id, _ = profiles[0]
    missing = {skill for skill, _ in _edges(graph, profile_id, "REQUIRES_SKILL")} - set(_employee_skills(graph, employee_id))
    completed = _completed_modules(graph, employee_id)
    facts = []
    for module_id, module in graph.nodes(data=True):
        if module.get("kind") != "module" or module_id in completed:
            continue
        taught = {skill for skill, _ in _edges(graph, module_id, "TEACHES")}
        matched = taught & missing
        if not matched:
            continue
        prerequisites = {item for item, _ in _edges(graph, module_id, "REQUIRES_MODULE")}
        if not prerequisites.issubset(completed):
            continue
        facts.append({"module": module["name"], "addresses_skills": sorted(graph.nodes[item]["name"] for item in matched)})
    facts.sort(key=lambda item: item["module"])
    return QueryResult(bool(facts), "next_training", facts, {"employee": graph.nodes[employee_id]["name"]})


def find_team_experts(graph: nx.MultiDiGraph, team: str | None, skill: str | None) -> QueryResult:
    team_id = resolve_name(graph, "team", team)
    skill_id = resolve_name(graph, "skill", skill)
    entities = {"team": team or "", "skill": skill or ""}
    if not team_id or not skill_id:
        return QueryResult(False, "team_expertise", entities=entities)
    facts = []
    for employee_id, _ in _edges(graph, team_id, "INCLUDES"):
        evidence = _employee_skills(graph, employee_id).get(skill_id)
        if evidence:
            facts.append({"employee": graph.nodes[employee_id]["name"], "evidence": evidence})
    return QueryResult(bool(facts), "team_expertise", facts, {"team": graph.nodes[team_id]["name"], "skill": graph.nodes[skill_id]["name"]})


def find_resources(graph: nx.MultiDiGraph, topic: str | None) -> QueryResult:
    module_id = resolve_name(graph, "module", topic)
    skill_id = resolve_name(graph, "skill", topic)
    modules = {module_id} if module_id else set()
    if skill_id:
        modules.update(source for source, _, data in graph.in_edges(skill_id, data=True) if data.get("relationship") == "TEACHES")
    facts = []
    for item in modules:
        for resource_id, _ in _edges(graph, item, "LINKED_RESOURCE"):
            resource = graph.nodes[resource_id]
            facts.append({"module": graph.nodes[item]["name"], "resource": resource["name"], "type": resource["resource_type"], "url": resource["url"]})
    return QueryResult(bool(facts), "resources", facts, {"topic": topic or ""})


def find_mentors(graph: nx.MultiDiGraph, skill: str | None) -> QueryResult:
    skill_id = resolve_name(graph, "skill", skill)
    if not skill_id:
        return QueryResult(False, "mentors", entities={"skill": skill or ""})
    experts = {employee_id: evidence for employee_id, employee in graph.nodes(data=True) if employee.get("kind") == "employee" for sid, evidence in _employee_skills(graph, employee_id).items() if sid == skill_id}
    struggling = []
    for employee_id, employee in graph.nodes(data=True):
        if employee.get("kind") != "employee":
            continue
        for module_id, enrollment in _edges(graph, employee_id, "ENROLLED_IN"):
            taught = {sid for sid, _ in _edges(graph, module_id, "TEACHES")}
            score = enrollment.get("score")
            if skill_id in taught and (score is None or score < STRUGGLING_SCORE_THRESHOLD):
                struggling.append((employee_id, graph.nodes[module_id]["name"], score))
    facts = []
    for learner_id, module, score in struggling:
        mentors = [graph.nodes[item]["name"] for item in experts if item != learner_id]
        if mentors:
            facts.append({"employee": graph.nodes[learner_id]["name"], "module": module, "score": score, "mentors": sorted(mentors)})
    return QueryResult(bool(facts), "mentors", facts, {"skill": graph.nodes[skill_id]["name"]})


RELATIONSHIP_TYPES = {
    "HAS_PROFILE": ("employee", "profile"),
    "ENROLLED_IN": ("employee", "module"),
    "HAS_SKILL": ("employee", "skill"),
    "TEACHES": ("module", "skill"),
    "LINKED_RESOURCE": ("module", "resource"),
    "REQUIRES_SKILL": ("profile", "skill"),
    "INCLUDES": ("team", "employee"),
    "REQUIRES_MODULE": ("module", "module"),
}


def lookup_relationship(
    graph: nx.MultiDiGraph,
    subject_type: str | None,
    subject: str | None,
    relationship: str | None,
) -> QueryResult:
    """Retrieve any allowlisted graph relationship in its natural or reverse direction."""
    normalized_type = (subject_type or "").strip().lower()
    normalized_relationship = (relationship or "").strip().upper()
    entities = {
        "subject_type": normalized_type,
        "subject": subject or "",
        "relationship": normalized_relationship,
    }
    if normalized_type not in {"employee", "profile", "skill", "module", "resource", "team"}:
        return QueryResult(False, "relationship_lookup", entities=entities)
    if normalized_relationship not in RELATIONSHIP_TYPES:
        return QueryResult(False, "relationship_lookup", entities=entities)
    subject_id = resolve_name(graph, normalized_type, subject)
    if not subject_id:
        return QueryResult(False, "relationship_lookup", entities=entities)

    source_kind, target_kind = RELATIONSHIP_TYPES[normalized_relationship]
    facts = []

    # Skills earned from successful training are derived evidence, not stored edges.
    if normalized_relationship == "HAS_SKILL" and normalized_type == "employee":
        for target_id, evidence in _employee_skills(graph, subject_id).items():
            facts.append({
                "source": graph.nodes[subject_id]["name"],
                "relationship": normalized_relationship,
                "target": graph.nodes[target_id]["name"],
                "properties": {"evidence": evidence},
            })
    elif normalized_relationship == "HAS_SKILL" and normalized_type == "skill":
        for employee_id, employee in graph.nodes(data=True):
            if employee.get("kind") != "employee":
                continue
            evidence = _employee_skills(graph, employee_id).get(subject_id)
            if evidence:
                facts.append({
                    "source": employee["name"],
                    "relationship": normalized_relationship,
                    "target": graph.nodes[subject_id]["name"],
                    "properties": {"evidence": evidence},
                })
    elif normalized_type == source_kind:
        for target_id, edge in _edges(graph, subject_id, normalized_relationship):
            facts.append({
                "source": graph.nodes[subject_id]["name"],
                "relationship": normalized_relationship,
                "target": graph.nodes[target_id]["name"],
                "properties": {key: value for key, value in edge.items() if key != "relationship" and value is not None},
            })
    elif normalized_type == target_kind:
        for source_id, _, edge in graph.in_edges(subject_id, data=True):
            if edge.get("relationship") == normalized_relationship:
                facts.append({
                    "source": graph.nodes[source_id]["name"],
                    "relationship": normalized_relationship,
                    "target": graph.nodes[subject_id]["name"],
                    "properties": {key: value for key, value in edge.items() if key != "relationship" and value is not None},
                })

    facts.sort(key=lambda item: (item["source"], item["target"]))
    entities["subject"] = graph.nodes[subject_id]["name"]
    return QueryResult(bool(facts), "relationship_lookup", facts, entities)

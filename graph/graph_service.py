"""Route validated intents to local graph retrieval functions."""

from __future__ import annotations

import networkx as nx

from .graph_queries import (
    QueryResult,
    find_mentors,
    find_missing_profile_skills,
    find_resources,
    find_team_experts,
    lookup_relationship,
    suggest_next_modules,
)


def retrieve(graph: nx.MultiDiGraph, request: dict) -> QueryResult:
    intent = request.get("intent", "unsupported")
    entities = request.get("entities") or {}
    if intent == "missing_skills":
        return find_missing_profile_skills(graph)
    if intent == "next_training":
        return suggest_next_modules(graph, entities.get("employee"))
    if intent == "team_expertise":
        return find_team_experts(graph, entities.get("team"), entities.get("skill"))
    if intent == "resources":
        return find_resources(graph, entities.get("topic"))
    if intent == "mentors":
        return find_mentors(graph, entities.get("skill"))
    if intent == "relationship_lookup":
        return lookup_relationship(
            graph,
            entities.get("subject_type"),
            entities.get("subject"),
            entities.get("relationship"),
        )
    return QueryResult(False, "unsupported")

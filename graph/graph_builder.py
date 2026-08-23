"""Build an in-memory NetworkX graph from uploaded records and local mock data."""

from __future__ import annotations

import re

import networkx as nx
import pandas as pd

from .graph_data import (
    EMPLOYEE_SKILLS,
    EXTRA_ENROLLMENTS,
    MODULE_PREREQUISITES,
    MODULE_RESOURCES,
    MODULE_SKILLS,
    PROFILE_SKILLS,
    TEAM_MEMBERS,
)


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")


def node_id(kind: str, name: str) -> str:
    return f"{kind}:{slug(name)}"


def _add_node(graph: nx.MultiDiGraph, kind: str, name: str, **properties) -> str:
    identifier = node_id(kind, name)
    graph.add_node(identifier, kind=kind, name=name, **properties)
    return identifier


def _add_edge(graph: nx.MultiDiGraph, source_id: str, target_id: str, relationship: str, **properties) -> None:
    graph.add_edge(source_id, target_id, key=relationship, relationship=relationship, **properties)


def _add_enrollment(graph: nx.MultiDiGraph, employee: str, module: str, status: str, score) -> None:
    employee_id = _add_node(graph, "employee", employee)
    module_id = _add_node(graph, "module", module)
    numeric_score = None if pd.isna(score) else float(score)
    _add_edge(
        graph,
        employee_id,
        module_id,
        "ENROLLED_IN",
        completion_status=status,
        score=numeric_score,
    )


def build_training_graph(training_data: pd.DataFrame) -> nx.MultiDiGraph:
    """Return a fresh, deterministic graph for the supplied cleaned dataframe."""
    graph = nx.MultiDiGraph()

    for row in training_data.itertuples(index=False):
        employee_id = _add_node(graph, "employee", row.Employee)
        profile_id = _add_node(graph, "profile", row.WorkProfile)
        _add_edge(graph, employee_id, profile_id, "HAS_PROFILE")
        _add_enrollment(graph, row.Employee, row.TrainingModule, row.CompletionStatus, row.Score)

    for employee, module, status, score in EXTRA_ENROLLMENTS:
        if node_id("employee", employee) in graph:
            _add_enrollment(graph, employee, module, status, score)

    for profile, skill in PROFILE_SKILLS:
        profile_id = _add_node(graph, "profile", profile)
        skill_id = _add_node(graph, "skill", skill)
        _add_edge(graph, profile_id, skill_id, "REQUIRES_SKILL")

    for module, skill in MODULE_SKILLS:
        module_id = _add_node(graph, "module", module)
        skill_id = _add_node(graph, "skill", skill)
        _add_edge(graph, module_id, skill_id, "TEACHES")

    for module, resource, resource_type, url in MODULE_RESOURCES:
        module_id = _add_node(graph, "module", module)
        resource_id = _add_node(graph, "resource", resource, resource_type=resource_type, url=url)
        _add_edge(graph, module_id, resource_id, "LINKED_RESOURCE")

    for team, employee in TEAM_MEMBERS:
        if node_id("employee", employee) in graph:
            team_id = _add_node(graph, "team", team)
            _add_edge(graph, team_id, node_id("employee", employee), "INCLUDES")

    for employee, skill, proficiency, evidence in EMPLOYEE_SKILLS:
        if node_id("employee", employee) in graph:
            skill_id = _add_node(graph, "skill", skill)
            _add_edge(
                graph,
                node_id("employee", employee),
                skill_id,
                "HAS_SKILL",
                proficiency=proficiency,
                evidence=evidence,
                source="explicit",
            )

    for module, prerequisite in MODULE_PREREQUISITES:
        module_id = _add_node(graph, "module", module)
        prerequisite_id = _add_node(graph, "module", prerequisite)
        _add_edge(graph, module_id, prerequisite_id, "REQUIRES_MODULE")

    return graph

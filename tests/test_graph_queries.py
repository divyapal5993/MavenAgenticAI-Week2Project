import pandas as pd

from graph.graph_builder import build_training_graph
from graph.graph_queries import find_mentors, find_missing_profile_skills, find_resources, find_team_experts, lookup_relationship, suggest_next_modules
from rag.grounding import FALLBACK_MESSAGE, render_grounded_answer


def sample_data():
    return pd.DataFrame([
        ("Alice", "Data Analyst", "Data Analysis", "Completed", 85),
        ("Alice", "Data Analyst", "Cloud Computing", "In Progress", 78),
        ("Bob", "Project Manager", "Project Management", "Completed", 80),
        ("Charlie", "AI Engineer", "AI Integration", "Completed", 93),
        ("Diana", "Cloud Architect", "Cloud Computing", "Not Started", None),
        ("Ethan", "Business Analyst", "Data Analysis", "Completed", 85),
    ], columns=["Employee", "WorkProfile", "TrainingModule", "CompletionStatus", "Score"])


def test_default_query_paths_are_answerable():
    graph = build_training_graph(sample_data())
    assert find_missing_profile_skills(graph).answerable
    assert [item["module"] for item in suggest_next_modules(graph, "Charlie").facts] == ["Deep Learning Foundations"]
    assert [item["employee"] for item in find_team_experts(graph, "Project Alpha", "cloud").facts] == ["Alice"]
    assert find_resources(graph, "Kubernetes").facts[0]["resource"] == "Kubernetes Basics"
    mentors = find_mentors(graph, "Data Analysis")
    assert mentors.facts[0]["employee"] == "Diana"
    assert mentors.facts[0]["mentors"] == ["Alice", "Ethan"]


def test_unknown_entity_returns_exact_fallback():
    graph = build_training_graph(sample_data())
    assert render_grounded_answer(suggest_next_modules(graph, "Unknown Person")) == FALLBACK_MESSAGE
    assert FALLBACK_MESSAGE == "Sorry I couldn't find the appropriate answer"


def test_completed_course_skill_is_evidence_based():
    graph = build_training_graph(sample_data())
    assert find_team_experts(graph, "Project Alpha", "Machine Learning").facts == [
        {"employee": "Charlie", "evidence": "Completed AI Integration with score 93"}
    ]


def test_all_direct_relationships_can_be_queried_in_both_directions():
    graph = build_training_graph(sample_data())
    cases = [
        ("employee", "Charlie", "HAS_PROFILE", "AI Engineer"),
        ("employee", "Charlie", "ENROLLED_IN", "AI Integration"),
        ("employee", "Charlie", "HAS_SKILL", "Machine Learning"),
        ("module", "AI Integration", "TEACHES", "Machine Learning"),
        ("module", "Kubernetes Fundamentals", "LINKED_RESOURCE", "Kubernetes Basics"),
        ("profile", "AI Engineer", "REQUIRES_SKILL", "Deep Learning"),
        ("team", "Project Alpha", "INCLUDES", "Charlie"),
        ("module", "Deep Learning Foundations", "REQUIRES_MODULE", "AI Integration"),
        ("skill", "Machine Learning", "TEACHES", "AI Integration"),
    ]
    for subject_type, subject, relationship, expected_name in cases:
        result = lookup_relationship(graph, subject_type, subject, relationship)
        assert result.answerable
        assert any(expected_name in (fact["source"], fact["target"]) for fact in result.facts)


def test_reverse_derived_skill_lookup_finds_employees():
    graph = build_training_graph(sample_data())
    result = lookup_relationship(graph, "skill", "Machine Learning", "HAS_SKILL")
    assert [fact["source"] for fact in result.facts] == ["Charlie"]

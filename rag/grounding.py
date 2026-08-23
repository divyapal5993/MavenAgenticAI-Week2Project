"""Render answers exclusively from structured graph-query results."""

from __future__ import annotations

from graph.graph_queries import QueryResult

FALLBACK_MESSAGE = "Sorry I couldn't find the appropriate answer"


def render_grounded_answer(result: QueryResult) -> str:
    if not result.answerable or not result.facts:
        return FALLBACK_MESSAGE

    if result.intent == "missing_skills":
        lines = [f"- **{fact['employee']}** ({fact['profile']}): {', '.join(fact['missing_skills'])}" for fact in result.facts]
        return "Employees with required skill gaps:\n\n" + "\n".join(lines)

    if result.intent == "next_training":
        lines = [f"- **{fact['module']}** - addresses {', '.join(fact['addresses_skills'])}" for fact in result.facts]
        return f"Suggested next training for **{result.entities['employee']}**:\n\n" + "\n".join(lines)

    if result.intent == "team_expertise":
        lines = [f"- **{fact['employee']}** - {fact['evidence']}" for fact in result.facts]
        return f"People in **{result.entities['team']}** with **{result.entities['skill']}** expertise:\n\n" + "\n".join(lines)

    if result.intent == "resources":
        lines = [f"- [{fact['resource']}]({fact['url']}) ({fact['type']}, {fact['module']})" for fact in result.facts]
        return "Resources found in the training graph:\n\n" + "\n".join(lines)

    if result.intent == "mentors":
        lines = []
        for fact in result.facts:
            score = "no valid score" if fact["score"] is None else f"score {fact['score']:g}"
            lines.append(f"- **{fact['employee']}** ({fact['module']}, {score}): {', '.join(fact['mentors'])}")
        return f"Potential mentors for **{result.entities['skill']}**:\n\n" + "\n".join(lines)

    if result.intent == "relationship_lookup":
        lines = []
        for fact in result.facts:
            details = []
            for key, value in fact["properties"].items():
                label = key.replace("_", " ")
                details.append(f"{label}: {value:g}" if isinstance(value, float) else f"{label}: {value}")
            suffix = f" ({'; '.join(details)})" if details else ""
            lines.append(f"- **{fact['source']}** - {fact['relationship'].replace('_', ' ').lower()} -> **{fact['target']}**{suffix}")
        return "Graph relationships found:\n\n" + "\n".join(lines)

    return FALLBACK_MESSAGE

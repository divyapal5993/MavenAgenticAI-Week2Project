"""Configurable feedback and learning recommendations."""

from __future__ import annotations

COURSE_CATALOGUE = {
    "Data Analyst": [
        ("Advanced SQL for Data Analysis", "SQL", "https://www.youtube.com/results?search_query=advanced+sql+for+data+analysis"),
        ("Power BI Dashboard Design", "Business intelligence", "https://www.youtube.com/results?search_query=power+bi+dashboard+design+course"),
        ("Python for Data Analysis", "Python", "https://www.youtube.com/results?search_query=python+for+data+analysis+course"),
    ],
    "Project Manager": [
        ("Agile Project Management", "Agile delivery", "https://www.youtube.com/results?search_query=agile+project+management+course"),
        ("Stakeholder Management", "Leadership", "https://www.youtube.com/results?search_query=stakeholder+management+training"),
        ("Project Risk Management", "Risk management", "https://www.youtube.com/results?search_query=project+risk+management+course"),
    ],
    "AI Engineer": [
        ("Production AI Systems", "MLOps", "https://www.youtube.com/results?search_query=mlops+course+production+ai"),
        ("LLM Application Development", "Generative AI", "https://www.youtube.com/results?search_query=llm+application+development+course"),
        ("Responsible AI", "AI governance", "https://www.youtube.com/results?search_query=responsible+ai+course"),
    ],
    "Cloud Architect": [
        ("Cloud Architecture Fundamentals", "Cloud design", "https://www.youtube.com/results?search_query=cloud+architecture+fundamentals+course"),
        ("Cloud Security Essentials", "Cloud security", "https://www.youtube.com/results?search_query=cloud+security+essentials+course"),
        ("Infrastructure as Code", "Automation", "https://www.youtube.com/results?search_query=infrastructure+as+code+course"),
    ],
}

GENERAL_COURSES = [
    ("Effective Business Communication", "Professional skills", "https://www.youtube.com/results?search_query=effective+business+communication+course"),
    ("Cybersecurity Awareness", "Security", "https://www.youtube.com/results?search_query=cybersecurity+awareness+training"),
    ("Time Management at Work", "Productivity", "https://www.youtube.com/results?search_query=time+management+at+work+course"),
]


def feedback(average_score: float | None, completion_rate: float) -> str:
    if completion_rate < 50:
        return "Prioritise completing the assigned training modules, then schedule time to revisit the key learning points."
    if average_score is None:
        return "Training progress is on track; complete score assessments to identify the best next learning focus."
    if average_score >= 90 and completion_rate >= 80:
        return "Excellent progress. Consider advanced, role-specific learning opportunities and share useful practices with the team."
    if average_score >= 75:
        return "Good progress. Focus on the remaining modules and use targeted practice to turn solid knowledge into mastery."
    if average_score >= 60:
        return "A helpful foundation is in place. Revisit lower-scoring topics and use the recommended resources to build confidence."
    return "Additional support is recommended. Complete pending training and arrange focused review time for lower-scoring topics."


def recommendations_for(work_profile: str, incomplete_modules: list[str], average_score: float | None):
    courses = list(COURSE_CATALOGUE.get(work_profile, GENERAL_COURSES))
    reason = f"Aligned to the {work_profile} role."
    if incomplete_modules:
        reason = "Supports completion of: " + ", ".join(incomplete_modules[:2]) + "."
    elif average_score is not None and average_score < 75:
        reason = "Builds confidence through focused practice in role-relevant skills."
    return [(title, topic, link, reason) for title, topic, link in courses]

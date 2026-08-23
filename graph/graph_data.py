"""Reviewable mock relationships that are not present in the training workbook."""

PROFILE_SKILLS = [
    ("Data Analyst", "Data Analysis"),
    ("Data Analyst", "SQL"),
    ("Project Manager", "Project Management"),
    ("Project Manager", "Leadership"),
    ("AI Engineer", "Machine Learning"),
    ("AI Engineer", "Deep Learning"),
    ("Cloud Architect", "Cloud Computing"),
    ("Cloud Architect", "Kubernetes"),
    ("Business Analyst", "Data Analysis"),
    ("Business Analyst", "SQL"),
]

MODULE_SKILLS = [
    ("Data Analysis", "Data Analysis"),
    ("Cloud Computing", "Cloud Computing"),
    ("Project Management", "Project Management"),
    ("AI Integration", "Machine Learning"),
    ("Advanced SQL", "SQL"),
    ("Deep Learning Foundations", "Deep Learning"),
    ("Leadership Essentials", "Leadership"),
    ("Kubernetes Fundamentals", "Kubernetes"),
]

MODULE_RESOURCES = [
    ("Data Analysis", "Data Analysis with Python", "MOOC", "https://www.coursera.org/learn/data-analysis-with-python"),
    ("Advanced SQL", "Advanced SQL Tutorial", "Documentation", "https://www.postgresql.org/docs/current/tutorial-sql.html"),
    ("Cloud Computing", "Cloud Computing Basics", "Video", "https://www.youtube.com/results?search_query=cloud+computing+basics"),
    ("AI Integration", "Machine Learning Foundations", "MOOC", "https://www.coursera.org/learn/machine-learning"),
    ("Deep Learning Foundations", "Deep Learning Foundations", "Video", "https://www.youtube.com/results?search_query=deep+learning+foundations"),
    ("Kubernetes Fundamentals", "Kubernetes Basics", "Documentation", "https://kubernetes.io/docs/tutorials/kubernetes-basics/"),
]

TEAM_MEMBERS = [
    ("Project Alpha", "Alice"),
    ("Project Alpha", "Charlie"),
    ("Project Alpha", "Diana"),
    ("Project Beta", "Bob"),
    ("Project Beta", "Ethan"),
]

# Explicit skills represent evidence outside the uploaded training records.
EMPLOYEE_SKILLS = [
    ("Alice", "Cloud Computing", "Intermediate", "Prior project experience"),
]

# Extra mock enrollments make relationship examples testable without modifying the source workbook.
EXTRA_ENROLLMENTS = [
    ("Diana", "Data Analysis", "In Progress", 58),
]

MODULE_PREREQUISITES = [
    ("Deep Learning Foundations", "AI Integration"),
    ("Kubernetes Fundamentals", "Cloud Computing"),
]

SKILL_ALIASES = {
    "cloud": "Cloud Computing",
    "cloud expertise": "Cloud Computing",
    "data analytics": "Data Analysis",
    "deep learning": "Deep Learning",
    "k8s": "Kubernetes",
    "project management": "Project Management",
    "sql": "SQL",
}

SKILL_SCORE_THRESHOLD = 75
STRUGGLING_SCORE_THRESHOLD = 70

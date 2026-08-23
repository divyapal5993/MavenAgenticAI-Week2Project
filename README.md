# Professional Training Tracker with local GraphRAG

A Streamlit employee-training app with dashboards, recommendations, and a conversational GraphRAG assistant. Its NetworkX graph is built locally from the supplied workbook and reviewable Python mock data—no Neo4j account or database server is required.

## How it works

- `Employee Training Tracker.xlsx` supplies employees, profiles, enrollments, status, and scores.
- `graph/graph_data.py` supplies mock skills, resources, teams, prerequisites, and explicit skill evidence.
- `graph/graph_builder.py` combines both sources into an in-memory directed graph.
- Hugging Face maps natural-language questions to specialized analytical intents or a constrained relationship lookup.
- Python traverses the graph and renders answers only from retrieved facts.
- Missing evidence returns exactly: `Sorry I couldn't find the appropriate answer`.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Before starting, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and provide:

```toml
HF_TOKEN = "hf_your_token_here"
HF_CHAT_MODEL = "Qwen/Qwen2.5-7B-Instruct-1M"
HF_PROVIDER = "auto"
```

Use a token with Hugging Face Inference Providers permission and a chat-completion model available to your account. Environment variables with the same names can be used instead. The dashboards and graph load without these settings, but the chatbot requires them.

## Accepted data

CSV, XLSX, and XLS uploads are supported. Required fields are:

`Employee`, `WorkProfile`, `TrainingModule`, `CompletionStatus`, and `Score`.

The supplied workbook is supported even though its worksheet stores CSV-style rows in a single Excel column.

## Graph questions

Starter questions come from `Example Queries.txt`. Specialized retrieval paths cover missing profile skills, next training, team expertise, linked resources, and potential mentors. Direct questions can also traverse every relationship defined in the local graph: profiles, enrollments, skills, module teaching, resources, profile requirements, teams, and prerequisites. Unknown entities, insufficient evidence, unsupported questions, and API failures receive the fixed not-found response.

Customize the local graph by editing `graph/graph_data.py`. It is rebuilt on each Streamlit rerun, so no database initialization is needed.

## Customising recommendations

Edit `COURSE_CATALOGUE` in `recommendations.py` to add roles, course titles, topics, and lecture links.

## Tests

```powershell
python -m pytest
```

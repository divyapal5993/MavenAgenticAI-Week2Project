# Professional Training Tracker with local GraphRAG

A Streamlit employee-training app with dashboards, recommendations, and a conversational GraphRAG assistant. Its NetworkX graph is built locally from the supplied workbook and reviewable Python mock data. Ollama interprets questions locally, so no hosted LLM API account or graph database is required.

## How it works

- `Employee Training Tracker.xlsx` supplies employees, profiles, enrollments, status, and scores.
- `graph/graph_data.py` supplies mock skills, resources, teams, prerequisites, and explicit skill evidence.
- `graph/graph_builder.py` combines both sources into an in-memory directed graph.
- A local Ollama model maps questions to specialized analytical intents or a constrained relationship lookup.
- Python traverses the graph and renders answers only from retrieved facts.
- Missing evidence returns exactly: `Sorry I couldn't find the appropriate answer`.

## Run locally

Install Ollama from <https://ollama.com/download>. On Windows it normally runs in the background and serves its API at `http://localhost:11434`.

```powershell
git clone <your-repository-url>
cd <repository-folder>
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
ollama pull qwen3:4b
streamlit run app.py
```

No API token or paid inference account is required. The first model download requires internet access and several gigabytes of disk space.

The first question after startup can take longer while Ollama loads the model into memory. The app keeps it loaded for ten minutes between questions. If `qwen3:4b` is too slow for the machine, use a smaller model such as `qwen3:1.7b` in both the `ollama pull` command and `OLLAMA_MODEL` setting.

Useful Ollama checks:

```powershell
ollama list
ollama run qwen3:4b
```

The default model is `qwen3:4b`. To use another locally installed model, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and edit:

```toml
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "qwen3:4b"
```

These values can also be supplied as environment variables. They are configuration, not secret credentials. The app checks whether Ollama is reachable and whether the configured model is installed, then displays corrective setup instructions when necessary.

## Accepted data

CSV, XLSX, and XLS uploads are supported. Required fields are:

`Employee`, `WorkProfile`, `TrainingModule`, `CompletionStatus`, and `Score`.

The supplied workbook is supported even though its worksheet stores CSV-style rows in a single Excel column.

## Graph questions

Starter questions come from `Example Queries.txt`. Specialized retrieval paths cover missing profile skills, next training, team expertise, linked resources, and potential mentors. Direct questions can also traverse every relationship defined in the local graph: profiles, enrollments, skills, module teaching, resources, profile requirements, teams, and prerequisites.

Unknown entities and insufficient graph evidence receive the fixed not-found response. Ollama service and model errors are shown separately with corrective instructions.

Customize the local graph by editing `graph/graph_data.py`. It is rebuilt on each Streamlit rerun, so no database initialization is needed.

## Customising recommendations

Edit `COURSE_CATALOGUE` in `recommendations.py` to add roles, course titles, topics, and lecture links.

## Tests

```powershell
python -m pytest
```

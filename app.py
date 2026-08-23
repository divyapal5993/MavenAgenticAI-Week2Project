import streamlit as st
import pandas as pd
import plotly.express as px
import os
from pathlib import Path

from data_processing import STATUS_ORDER, employee_summary, load_training_file, load_training_path, validate_and_clean
from graph import build_training_graph
from graph.graph_service import retrieve
from rag import OllamaClient, OllamaIntentRouter, render_grounded_answer
from recommendations import feedback, recommendations_for

st.set_page_config(page_title="Professional Training Tracker", page_icon="🎓", layout="wide")

st.markdown("""
<style>
    .block-container {max-width: 1200px; padding-top: 2rem;}
    [data-testid="stMetricValue"] {font-size: 1.65rem;}
</style>
""", unsafe_allow_html=True)

st.title("Professional Training Tracker")
st.caption("Track training performance, support employee development, and guide the next learning step.")

BASE_DIR = Path(__file__).resolve().parent


def configured_secret(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value:
        return value
    try:
        return str(st.secrets.get(name, default))
    except FileNotFoundError:
        return default


def default_questions() -> list[str]:
    path = BASE_DIR / "Example Queries.txt"
    if not path.exists():
        return []
    questions = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip().strip("“”\"�")
        if line and not line.lower().startswith("example queries"):
            questions.append(line)
    return questions


@st.cache_data(ttl=15, show_spinner=False)
def ollama_status(model: str, base_url: str) -> tuple[bool, str]:
    try:
        OllamaClient(model, base_url).check_ready()
        return True, ""
    except Exception as error:
        return False, str(error)


if "training_data" not in st.session_state:
    try:
        default_raw = load_training_path(BASE_DIR / "Employee Training Tracker.xlsx")
        st.session_state.training_data, _ = validate_and_clean(default_raw)
    except Exception:
        st.session_state.training_data = None
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

tab_upload, tab_dashboard, tab_learning, tab_chat = st.tabs([
    "1. Upload data",
    "2. Performance dashboard",
    "3. Learning recommendations",
    "4. Training assistant",
])

with tab_upload:
    st.subheader("Import training records")
    upload = st.file_uploader("Upload a CSV, XLSX, or XLS file", type=["csv", "xlsx", "xls"])
    st.caption("Required columns: Employee, WorkProfile, TrainingModule, CompletionStatus, Score")
    if upload:
        try:
            raw_data = load_training_file(upload)
            data, notes = validate_and_clean(raw_data)
            st.session_state.training_data = data
            st.success(f"Loaded {len(data):,} training record(s) for {data['Employee'].nunique():,} employee(s).")
            for note in notes:
                st.warning(note)
            st.dataframe(data, use_container_width=True, hide_index=True)
        except Exception as error:
            st.session_state.training_data = None
            st.error(f"Unable to process this file: {error}")

data = st.session_state.training_data
if data is None:
    for tab in (tab_dashboard, tab_learning, tab_chat):
        with tab:
            st.info("Upload valid training data in the first tab to view this section.")
else:
    summaries = employee_summary(data)
    employee_names = sorted(data["Employee"].unique())

    with tab_dashboard:
        st.subheader("Employee performance")
        selected_employee = st.selectbox("Select an employee", employee_names, key="dashboard_employee")
        employee_data = data[data["Employee"] == selected_employee].copy()
        summary = summaries[summaries["Employee"] == selected_employee].iloc[0]

        score_label = "—" if pd.isna(summary["AverageScore"]) else f"{summary['AverageScore']:.1f}%"
        metric_one, metric_two, metric_three = st.columns(3)
        metric_one.metric("Average score", score_label)
        metric_two.metric("Completion rate", f"{summary['CompletionRate']:.0f}%")
        metric_three.metric("Training modules", int(summary["TrainingCount"]))

        chart_left, chart_right = st.columns(2)
        with chart_left:
            score_data = employee_data.dropna(subset=["Score"])
            if score_data.empty:
                st.info("No scored assessments are available yet.")
            else:
                figure = px.bar(score_data, x="TrainingModule", y="Score", color="Score", color_continuous_scale="Blues", range_y=[0, 100], title="Scores by training module")
                figure.update_layout(coloraxis_showscale=False, margin=dict(t=45, l=0, r=0, b=0))
                st.plotly_chart(figure, use_container_width=True)
        with chart_right:
            status_counts = employee_data["CompletionStatus"].value_counts().reindex(STATUS_ORDER, fill_value=0).reset_index()
            status_counts.columns = ["Status", "Modules"]
            figure = px.pie(status_counts, names="Status", values="Modules", hole=0.55, title="Training completion status", color="Status", color_discrete_map={"Completed": "#2E8B57", "In Progress": "#F4A261", "Not Started": "#E76F51"})
            figure.update_layout(margin=dict(t=45, l=0, r=0, b=0))
            st.plotly_chart(figure, use_container_width=True)

        st.subheader("Development feedback")
        st.info(feedback(None if pd.isna(summary["AverageScore"]) else float(summary["AverageScore"]), float(summary["CompletionRate"])))
        st.dataframe(employee_data, use_container_width=True, hide_index=True)

    with tab_learning:
        st.subheader("Role-based learning recommendations")
        selected_employee = st.selectbox("Select an employee", employee_names, key="learning_employee")
        employee_data = data[data["Employee"] == selected_employee]
        summary = summaries[summaries["Employee"] == selected_employee].iloc[0]
        role = summary["WorkProfile"]
        incomplete = employee_data.loc[employee_data["CompletionStatus"] != "Completed", "TrainingModule"].tolist()
        average_score = None if pd.isna(summary["AverageScore"]) else float(summary["AverageScore"])

        st.write(f"**{selected_employee}** · {role}")
        st.caption("Recommendations are based on the employee's role, completion progress, and current assessment scores.")
        for title, topic, link, reason in recommendations_for(role, incomplete, average_score):
            with st.container(border=True):
                left, right = st.columns([4, 1])
                with left:
                    st.markdown(f"**{title}**  \\n+{topic} · {reason}")
                with right:
                    st.link_button("Watch lectures", link, use_container_width=True)

    with tab_chat:
        st.subheader("GraphRAG training assistant")
        st.caption("Answers are retrieved from the local training graph. If the graph has no supporting evidence, the assistant will say so.")

        graph = build_training_graph(data)
        ollama_url = configured_secret("OLLAMA_BASE_URL", "http://localhost:11434")
        model = configured_secret("OLLAMA_MODEL", "qwen3:4b")

        action_left, action_right = st.columns([5, 1])
        with action_left:
            st.markdown("**Try a question**")
        with action_right:
            if st.button("Clear chat", use_container_width=True):
                st.session_state.chat_messages = []
                st.rerun()

        selected_question = None
        questions = default_questions()
        for index, question in enumerate(questions):
            if st.button(question, key=f"default_question_{index}", use_container_width=True):
                selected_question = question

        ollama_ready, ollama_error = ollama_status(model, ollama_url)
        if ollama_ready:
            st.success(f"Local Ollama model ready: {model}")
        else:
            st.warning(ollama_error)

        for message in st.session_state.chat_messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        typed_question = st.chat_input("Ask about skills, training modules, teams, resources, or mentors")
        question = selected_question or typed_question
        if question:
            st.session_state.chat_messages.append({"role": "user", "content": question})
            with st.chat_message("user"):
                st.markdown(question)

            if ollama_ready:
                try:
                    with st.spinner(f"Interpreting the question with local model {model}..."):
                        router = OllamaIntentRouter(model, ollama_url)
                        request = router.classify(question, st.session_state.chat_messages[:-1])
                        answer = render_grounded_answer(retrieve(graph, request))
                except Exception as error:
                    answer = f"The local language model could not process this question: {error}"
            else:
                answer = ollama_error

            st.session_state.chat_messages.append({"role": "assistant", "content": answer})
            with st.chat_message("assistant"):
                st.markdown(answer)

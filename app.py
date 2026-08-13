import streamlit as st
import pandas as pd
import plotly.express as px

from data_processing import STATUS_ORDER, employee_summary, load_training_file, validate_and_clean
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

if "training_data" not in st.session_state:
    st.session_state.training_data = None

tab_upload, tab_dashboard, tab_learning = st.tabs(["1. Upload data", "2. Performance dashboard", "3. Learning recommendations"])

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
    for tab in (tab_dashboard, tab_learning):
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

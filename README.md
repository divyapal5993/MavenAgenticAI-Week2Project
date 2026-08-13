# Professional Training Tracker

A Streamlit app for importing employee training records, visualising performance and completion, and presenting role-aware learning recommendations.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Accepted data

CSV, XLSX, and XLS uploads are supported. Required fields are:

`Employee`, `WorkProfile`, `TrainingModule`, `CompletionStatus`, and `Score`.

The supplied workbook is supported even though its worksheet stores CSV-style rows in a single Excel column.

## Customising recommendations

Edit `COURSE_CATALOGUE` in `recommendations.py` to add roles, course titles, topics, and lecture links.

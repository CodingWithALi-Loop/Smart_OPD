# SMART OPD

A Flask-based AI-powered outpatient department (OPD) triage system.

## What it does

- Accepts patient details: name, age, symptoms.
- Sends the input to the Groq API using the `llama-3.1-8b-instant` model.
- Receives a triage result including department recommendation, priority, and advice.
- Saves each patient record to a local SQLite database (`opd.db`).
- Shows history of past submissions and allows PDF report download.

## Requirements

- Python 3.10+ (recommended)
- `Flask`
- `groq`
- `reportlab`

## Project files

- `app.py` — main Flask application
- `config.json` — stores `groq_api_key`
- `opd.db` — SQLite database created automatically
- `templates/index.html` — main UI page
- `templates/history.html` — history page
- `static/style.css` — styles for the app

## Setup

1. Open the project folder in a terminal.
2. Install dependencies:

```powershell
python -m pip install flask groq reportlab
```

3. Add your Groq API key in `config.json`:

```json
{
  "groq_api_key": "YOUR_API_KEY"
}
```

4. Run the application:

```powershell
python app.py
```

5. Open your browser at:

```
http://127.0.0.1:5000/
```

## How to use

- Fill in the patient name, age, and symptoms.
- Click **Generate Assessment**.
- The system generates a triage response and a token.
- Use the **History** tab to view saved patient records.
- Download a PDF report from the history page or the triage result section.

## Notes

- The app creates the SQLite database automatically on first run.
- PDF files are generated temporarily and removed after download.
- The history page uses stored records in `opd.db`.

## Troubleshooting

- If the page fails to load, verify Flask is installed and the app is running.
- If AI responses fail, confirm the Groq API key is valid and the API service is reachable.

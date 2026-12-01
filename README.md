# GrievanceLens AI

A hackathon prototype for identifying repeated grievance patterns, shared locations across service categories, and possible root-cause investigation leads.

## Features

- Complaint analysis from pasted text (one complaint per line)
- CSV upload (supports a `complaint`, `complaint_text`, `description`, or `text` column)
- Keyword-based service categorization
- Token-based cosine text similarity
- Shared-location, cross-service signals
- Evidence, heuristic signal score, root-cause hypotheses and suggested investigation steps
- Health endpoint at `/health`
- Dockerfile for Google Cloud Run

## Run locally (Windows PowerShell)

Open PowerShell in this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Open http://127.0.0.1:8000

If PowerShell blocks activation, run the install and server commands using your existing Python environment without activating the venv.

## CSV format

The CSV must have a header column named `complaint`, `complaint_text`, `description`, or `text`.

```csv
complaint
"Water supply stopped in Ward 4"
"Street lights not working in Ward 4"
"Garbage collection missed Market Area"
```

Maximum upload: 5 MB and 5,000 complaints.

## Deploy to Google Cloud Run

Prerequisites: a Google Cloud project with billing enabled, Cloud Run and Cloud Build permissions, and Google Cloud CLI installed and authenticated.

From this folder:

```bash
gcloud run deploy grievancelens-ai --source . --region asia-south1 --allow-unauthenticated
```

Choose your own project first if needed:

```bash
gcloud config set project YOUR_PROJECT_ID
```

After deployment, open the Cloud Run service URL and test `/health`.

## Important limitations

This is a prototype, not a trained machine-learning model. It uses transparent keyword rules and token-based cosine similarity. Location extraction supports a small set of patterns and should be expanded for real deployments. Root-cause statements are hypotheses, not verified findings. Scores are heuristic indicators, not calibrated probabilities. Demo records are synthetic; do not represent them as real public-sector data or validated impact.

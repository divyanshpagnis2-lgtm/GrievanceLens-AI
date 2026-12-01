import csv
import io
import re
from collections import defaultdict
from itertools import combinations
from typing import List

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="GrievanceLens AI", version="1.0.0")


class AnalyzeRequest(BaseModel):
    complaints: List[str]


HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>GrievanceLens AI</title>
<style>
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body { margin:0; padding:28px; background:#101827; color:#eef4fb; font-family:Arial,sans-serif; }
.container { max-width:1100px; margin:auto; }
h1 { color:#67e8f9; margin-bottom:6px; }
.subtitle,.muted { color:#aab8ca; }
.panel,.stat,.finding { background:#1c293b; border:1px solid #304158; border-radius:13px; }
.panel { padding:21px; margin:20px 0; }
textarea { width:100%; min-height:190px; padding:14px; color:#fff; background:#0d1726; border:1px solid #40516a; border-radius:9px; font:14px Arial; }
button { border:0; border-radius:8px; padding:11px 16px; margin:10px 8px 0 0; cursor:pointer; font-weight:700; background:#22d3ee; color:#102033; }
button.secondary { background:#40516a; color:white; }
input[type=file] { display:block; margin-top:12px; max-width:100%; }
.stats { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:13px; margin:18px 0; }
.stat { padding:17px; color:#aab8ca; }
.stat strong { display:block; margin-top:8px; font-size:29px; color:#67e8f9; }
.finding { padding:19px; margin:14px 0; border-left:4px solid #22d3ee; overflow-wrap:anywhere; }
.finding h3 { color:#67e8f9; margin-top:0; }
.finding p { line-height:1.5; color:#d5dfeb; }
.small { font-size:13px; color:#aab8ca; line-height:1.5; }
#error { color:#fca5a5; white-space:pre-wrap; }
#status { color:#86efac; }
@media(max-width:600px) { body { padding:15px; } }
</style>
</head>
<body>
<div class="container">
  <h1>GrievanceLens AI</h1>
  <p class="subtitle">Discover repeated complaint patterns, shared locations and possible root causes.</p>

  <section class="panel">
    <h2>Complaint Intelligence Input</h2>
    <p class="small">Enter one complaint per line, or upload a CSV file with a complaint/description/text column.</p>
    <textarea id="complaints" placeholder="Example: Water supply stopped in Ward 4..."></textarea>
    <div>
      <button class="secondary" type="button" onclick="loadDemo()">Load demo data</button>
      <button type="button" onclick="analyze()">Discover patterns</button>
    </div>
    <hr style="border-color:#304158;margin:20px 0">
    <label for="csvFile"><b>Import complaints from CSV</b></label>
    <input id="csvFile" type="file" accept=".csv,text/csv">
    <button class="secondary" type="button" onclick="uploadCSV()">Import CSV</button>
    <p id="status" class="small"></p>
    <p id="error"></p>
  </section>

  <div class="stats">
    <div class="stat">Complaints reviewed<strong id="total">0</strong></div>
    <div class="stat">Patterns discovered<strong id="patternCount">0</strong></div>
    <div class="stat">Cross-service signals<strong id="crossCount">0</strong></div>
  </div>

  <h2>Intelligence Findings</h2>
  <p id="summary" class="small"></p>
  <div id="findings"></div>

  <section class="panel">
    <h3>Method & limitations</h3>
    <p class="small">
      This prototype uses keyword-based service classification, token-based text similarity and location matching.
      Root-cause suggestions are hypotheses, not verified conclusions. Signal scores are heuristic indicators,
      not calibrated probabilities. Demo complaints are synthetic. Validate findings with authorized real-world records
      before operational decisions.
    </p>
  </section>
</div>

<script>
const demo = [
"Water supply stopped in Ward 4 since Monday",
"No water pressure in Ward 4 for three days",
"Water tanker did not arrive in Ward 4",
"Street lights not working near Government School",
"Street light failure reported near Government School again",
"Garbage collection truck missed Market Area",
"Waste not collected in Market Area for four days",
"Garbage is piling up near Market Area",
"Birth certificate application pending for two weeks",
"Municipal certificate status not updated after submission",
"Water supply stopped in Ward 4 near Main Road",
"Street lights not working in Ward 4 near Main Road"
];

function loadDemo() {
  document.getElementById("complaints").value = demo.join("\n");
  document.getElementById("status").textContent = "Synthetic demo data loaded.";
  document.getElementById("error").textContent = "";
}

async function uploadCSV() {
  const input = document.getElementById("csvFile");
  const status = document.getElementById("status");
  const error = document.getElementById("error");
  error.textContent = "";
  status.textContent = "";

  if (!input.files || !input.files.length) {
    error.textContent = "Please choose a CSV file first.";
    return;
  }

  const form = new FormData();
  form.append("file", input.files[0]);

  try {
    const response = await fetch("/api/upload-csv", { method: "POST", body: form });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "CSV upload failed.");
    document.getElementById("complaints").value = result.complaints.join("\n");
    status.textContent = result.count + " complaints imported. Click Discover patterns.";
  } catch (e) {
    error.textContent = "CSV import failed: " + e.message;
  }
}

async function analyze() {
  const complaints = document.getElementById("complaints").value
    .split(/\r?\n/).map(x => x.trim()).filter(Boolean);
  const error = document.getElementById("error");
  error.textContent = "";
  document.getElementById("status").textContent = "";

  if (!complaints.length) {
    error.textContent = "Enter complaints or load demo data first.";
    return;
  }

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({complaints})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Analysis failed.");

    document.getElementById("total").textContent = data.total;
    document.getElementById("patternCount").textContent = data.findings.length;
    document.getElementById("crossCount").textContent =
      data.findings.filter(f => f.kind === "cross_service").length;
    document.getElementById("summary").textContent = data.summary;

    const container = document.getElementById("findings");
    container.innerHTML = "";

    if (!data.findings.length) {
      container.textContent = "No repeated patterns found. Try adding more detailed complaints.";
      return;
    }

    data.findings.forEach(f => {
      const card = document.createElement("section");
      card.className = "finding";
      const title = document.createElement("h3");
      title.textContent = f.title;
      card.appendChild(title);

      const fields = [
        ["Signal score", f.confidence + "% (heuristic)"],
        ["Location", f.location],
        ["Explanation", f.explanation],
        ["Evidence", f.evidence.join(" | ")],
        ["Possible root cause", f.hypothesis],
        ["Recommended investigation", f.action]
      ];
      fields.forEach(([label, value]) => {
        const p = document.createElement("p");
        const b = document.createElement("b");
        b.textContent = label + ": ";
        p.appendChild(b);
        p.appendChild(document.createTextNode(String(value)));
        card.appendChild(p);
      });
      container.appendChild(card);
    });
  } catch (e) {
    error.textContent = "Analysis failed: " + e.message;
  }
}
</script>
</body>
</html>
"""

STOP_WORDS = {
    "the", "and", "for", "has", "have", "was", "were", "near", "this",
    "that", "with", "from", "after", "again", "been", "not", "did", "are",
    "in", "of", "since", "three", "four", "two", "into", "over", "under"
}

SERVICE_TYPES = {
    "Water supply": {"water", "tanker", "pressure", "supply", "drinking"},
    "Street lighting": {"streetlight", "street", "light", "lights", "lamp"},
    "Waste collection": {"garbage", "waste", "collection", "collected", "truck"},
    "Document services": {"certificate", "application", "document", "municipal", "status"}
}

ROOT_CAUSES = {
    "Water supply": (
        "A local distribution, supply scheduling or tanker dispatch bottleneck may be involved.",
        "Compare ward supply schedules, tanker dispatch logs, pressure records and outage duration."
    ),
    "Street lighting": (
        "A shared power, maintenance or fault-reporting issue may be affecting nearby lights.",
        "Compare maintenance tickets, power faults and repeat failures along the affected street."
    ),
    "Waste collection": (
        "A route, staffing or collection-frequency gap may be causing missed pickups.",
        "Review vehicle route logs, collection schedules and missed-stop records."
    ),
    "Document services": (
        "A processing queue, document-verification delay or status-update gap may be involved.",
        "Review application ageing, pending verification stages and status-update timestamps."
    )
}

LOCATION_PATTERNS = [
    (re.compile(r"\\bward\\s+\\d+\\b", re.I), "ward"),
    (re.compile(r"\\bmarket\\s+area\\b", re.I), "market area"),
    (re.compile(r"\\bgovernment\\s+school\\b", re.I), "government school"),
    (re.compile(r"\\bmain\\s+road\\b", re.I), "main road"),
    (re.compile(r"\\bmarket\\b", re.I), "market"),
    (re.compile(r"\\bschool\\b", re.I), "school"),
]


def tokens(text: str) -> List[str]:
    words = re.findall(r"[a-z]{3,}", text.lower())
    return [word for word in words if word not in STOP_WORDS]


def detect_service(words: List[str]) -> str:
    word_set = set(words)
    scores = {name: len(word_set & keywords) for name, keywords in SERVICE_TYPES.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "Unclassified"


def extract_location(text: str) -> str:
    for pattern, label in LOCATION_PATTERNS:
        match = pattern.search(text)
        if match:
            return f"ward {match.group().split()[-1]}" if label == "ward" else label
    return "Location not specified"


def cosine_similarity(a: List[str], b: List[str]) -> float:
    if not a or not b:
        return 0.0
    vocabulary = set(a) | set(b)
    dot = sum(a.count(word) * b.count(word) for word in vocabulary)
    norm_a = sum(a.count(word) ** 2 for word in vocabulary) ** 0.5
    norm_b = sum(b.count(word) ** 2 for word in vocabulary) ** 0.5
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


def build_records(complaints: List[str]):
    records = []
    for complaint in complaints:
        words = tokens(complaint)
        records.append({
            "text": complaint,
            "tokens": words,
            "service": detect_service(words),
            "location": extract_location(complaint)
        })
    return records


@app.get("/", response_class=HTMLResponse)
def home():
    return HTML


@app.get("/health")
def health():
    return {"status": "ok", "service": "GrievanceLens AI"}


@app.post("/api/upload-csv")
async def upload_csv(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a .csv file.")

    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV file must be 5 MB or smaller.")

    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            content = raw.decode("latin-1")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="Could not read this CSV encoding.")

    try:
        reader = csv.DictReader(io.StringIO(content))
        if not reader.fieldnames:
            raise HTTPException(status_code=400, detail="CSV needs a header row.")

        normalized = {name.strip().lower(): name for name in reader.fieldnames if name}
        accepted = ("complaint", "complaint_text", "description", "text")
        chosen = next((normalized[key] for key in accepted if key in normalized), None)
        if chosen is None:
            raise HTTPException(
                status_code=400,
                detail="CSV must have a column named complaint, complaint_text, description or text."
            )

        complaints = [
            (row.get(chosen) or "").strip()
            for row in reader
            if (row.get(chosen) or "").strip()
        ]
    except csv.Error:
        raise HTTPException(status_code=400, detail="CSV format is invalid.")

    if not complaints:
        raise HTTPException(status_code=400, detail="No complaint rows found in the CSV.")
    if len(complaints) > 5000:
        raise HTTPException(status_code=400, detail="Maximum 5,000 complaints per upload.")

    return {"count": len(complaints), "complaints": complaints}


@app.post("/api/analyze")
def analyze(data: AnalyzeRequest):
    complaints = [item.strip() for item in data.complaints if item and item.strip()]
    if len(complaints) > 5000:
        raise HTTPException(status_code=400, detail="Maximum 5,000 complaints per analysis.")

    records = build_records(complaints)
    service_groups = defaultdict(list)
    location_groups = defaultdict(list)

    for record in records:
        service_groups[record["service"]].append(record)
        if record["location"] != "Location not specified":
            location_groups[record["location"]].append(record)

    findings = []

    for service, items in service_groups.items():
        if service == "Unclassified" or len(items) < 2:
            continue

        similarities = [
            cosine_similarity(a["tokens"], b["tokens"])
            for a, b in combinations(items, 2)
        ]
        average_similarity = sum(similarities) / len(similarities) if similarities else 0.0
        score = min(95, round(35 + average_similarity * 40 + min(len(items), 5) * 4))
        hypothesis, action = ROOT_CAUSES[service]

        findings.append({
            "kind": "service_repeat",
            "title": f"{service} — repeated service signal",
            "explanation": (
                f"{len(items)} complaints were classified under {service}. "
                f"Average text similarity: {round(average_similarity * 100)}%. "
                "This is an investigation signal, not proof of a shared cause."
            ),
            "confidence": score,
            "location": ", ".join(sorted({x["location"] for x in items})),
            "evidence": [x["text"] for x in items],
            "hypothesis": hypothesis,
            "action": action
        })

    for location, items in location_groups.items():
        services = sorted({x["service"] for x in items if x["service"] != "Unclassified"})
        if len(services) < 2:
            continue

        findings.append({
            "kind": "cross_service",
            "title": f"Cross-service connection — {location}",
            "explanation": (
                f"{len(items)} complaints across {len(services)} service categories "
                f"mention the same location. This may indicate a shared local "
                "service-delivery concern."
            ),
            "confidence": 60,
            "location": location,
            "evidence": [x["text"] for x in items],
            "hypothesis": (
                "Different service issues may share a location-level operational factor. "
                "Further investigation is required."
            ),
            "action": (
                "Ask the relevant departments to jointly inspect the location "
                "and compare their service records."
            )
        })

    return {
        "total": len(records),
        "findings": findings,
        "summary": (
            f"Reviewed {len(records)} complaints and discovered "
            f"{len(findings)} repeated or cross-service signals."
        )
    }

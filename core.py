"""
Campus Cleanliness Reporter - core logic.

Everything that is not user interface lives here so the Streamlit app (app.py)
and the terminal app (main.py) behave identically.
"""
from __future__ import annotations

import csv
import io
import json
import random
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_JSON = ROOT / "reports.json"
DATA_CSV = ROOT / "reports.csv"
REPORT_MD = ROOT / "summary_report.md"
REPORT_TXT = ROOT / "audit_log.txt"
CHART_DIR = ROOT / "charts"
SAMPLE_JSON = ROOT / "sample_reports.json"
SAMPLE_CSV = ROOT / "sample_reports.csv"

CATEGORIES = ["Litter", "Overflowing Bin", "Dirty Toilet", "Water Stagnation", "Food Waste", "Other"]
STATUSES = ["Pending", "In Progress", "Resolved"]
PRIORITIES = ["Low", "Medium", "High"]
FIELDS = ["id", "date", "location", "category", "description", "priority", "status"]

MAX_LOCATION = 100
MAX_DESCRIPTION = 300

DEMO_LOCATIONS = ["Library", "Main Canteen", "Block A", "Block B", "Hostel North",
                  "Hostel South", "Sports Ground", "Auditorium", "Parking Area", "Science Lab"]
DEMO_DESCRIPTIONS = ["Litter scattered near the walkway", "Bin is overflowing", "Area needs cleaning",
                     "Food waste left behind", "Water collecting near drain", "Plastic bottles on the ground"]


# --------------------------------------------------------------------------
# Loading and saving
# --------------------------------------------------------------------------
def read_records(path: Path | None = None):
    """Return (records, warnings). Never raises; problems become warnings."""
    path = path or DATA_JSON
    warnings: list[str] = []
    if not path.exists():
        return [], warnings
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        return [], [f"Could not read {path.name} ({exc}). Starting with an empty list."]
    if not isinstance(data, list):
        return [], [f"{path.name} has an unexpected format. Starting with an empty list."]
    cleaned, skipped = [], 0
    for row in data:
        if isinstance(row, dict) and all(k in row for k in FIELDS):
            cleaned.append({k: row[k] for k in FIELDS})
        else:
            skipped += 1
    if skipped:
        warnings.append(f"{skipped} saved record(s) were skipped because they were missing required fields.")
    return cleaned, warnings


def save_records(records, json_path: Path | None = None, csv_path: Path | None = None):
    """Write the same records to JSON and CSV."""
    json_path = json_path or DATA_JSON
    csv_path = csv_path or DATA_CSV
    json_path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)


def next_id(records) -> int:
    ids = []
    for r in records:
        try:
            ids.append(int(r.get("id", 0)))
        except (TypeError, ValueError):
            pass
    return max(ids + [0]) + 1


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------
def valid_date(raw: str) -> bool:
    """True for a real YYYY-MM-DD date that is not in the future."""
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date() <= date.today()
    except (ValueError, TypeError):
        return False


def _match(value: str, options):
    """Case-insensitive match against canonical options; returns the option or None."""
    lookup = {o.lower(): o for o in options}
    return lookup.get(str(value).strip().lower())


def validate_report(location, category, description, priority, status="Pending", raw_date=None):
    """Return (clean_dict_without_id, error_message). Exactly one of them is None."""
    location = str(location or "").strip()
    description = str(description or "").strip()
    raw_date = str(raw_date or date.today().isoformat()).strip()
    if not location:
        return None, "Location is required."
    if len(location) > MAX_LOCATION:
        return None, f"Location must be {MAX_LOCATION} characters or fewer."
    if not description:
        return None, "Description is required."
    if len(description) > MAX_DESCRIPTION:
        return None, f"Description must be {MAX_DESCRIPTION} characters or fewer."
    cat = _match(category, CATEGORIES)
    if cat is None:
        return None, f"Category '{category}' is not valid. Use one of: {', '.join(CATEGORIES)}."
    pri = _match(priority, PRIORITIES)
    if pri is None:
        return None, f"Priority '{priority}' is not valid. Use one of: {', '.join(PRIORITIES)}."
    sta = _match(status, STATUSES)
    if sta is None:
        return None, f"Status '{status}' is not valid. Use one of: {', '.join(STATUSES)}."
    if not valid_date(raw_date):
        return None, "Date must be a real date in YYYY-MM-DD format and not in the future."
    return {"date": raw_date, "location": location, "category": cat,
            "description": description, "priority": pri, "status": sta}, None


def add_report(records, location, category, description, priority):
    """Validate, append and return (report, error). Caller is responsible for saving."""
    clean, err = validate_report(location, category, description, priority)
    if err:
        return None, err
    report = {"id": next_id(records), **clean}
    records.append(report)
    return report, None


def update_status(records, report_id, new_status):
    """Set a report's status. Returns True if the report was found and the status is valid."""
    if new_status not in STATUSES:
        return False
    for r in records:
        if str(r.get("id")) == str(report_id):
            r["status"] = new_status
            return True
    return False


# --------------------------------------------------------------------------
# Search and statistics
# --------------------------------------------------------------------------
def filter_records(records, keyword="", category="All", status="All", priority="All"):
    keyword = (keyword or "").strip().lower()
    found = []
    for r in records:
        text = " ".join(str(r.get(k, "")) for k in ("location", "description", "category")).lower()
        if keyword and keyword not in text:
            continue
        if category != "All" and r.get("category") != category:
            continue
        if status != "All" and r.get("status") != status:
            continue
        if priority != "All" and r.get("priority") != priority:
            continue
        found.append(r)
    return found


def compute_stats(records):
    """All numbers shown in the executive summary. Returns None when there is no data."""
    if not records:
        return None
    total = len(records)
    status_counts = Counter(r.get("status", "Unknown") for r in records)
    resolved = status_counts.get("Resolved", 0)
    unique_days = len({r.get("date") for r in records if r.get("date")})
    critical = [r for r in records if r.get("priority") == "High" and r.get("status") != "Resolved"]
    return {
        "total": total,
        "resolved": resolved,
        "pending": status_counts.get("Pending", 0),
        "in_progress": status_counts.get("In Progress", 0),
        "resolution_rate": resolved / total * 100,
        "avg_per_day": (total / unique_days) if unique_days else None,
        "critical_pending": critical,
        "categories": Counter(r.get("category", "Unknown") for r in records).most_common(),
        "locations": Counter(r.get("location", "Unknown") for r in records).most_common(5),
        "priorities": Counter(r.get("priority", "Unknown") for r in records).most_common(),
        "statuses": status_counts,
        "trend": sorted(Counter(r.get("date", "Unknown") for r in records).items()),
    }


# --------------------------------------------------------------------------
# Charts
# --------------------------------------------------------------------------
CHART_COLORS = {"bar": "#0F6B6B", "Pending": "#D9822B", "In Progress": "#3C7DD9", "Resolved": "#2E9E6B",
                "line": "#0F6B6B"}


def make_charts(records, out_dir: Path | None = None):
    """Create the three PNG charts. Returns {name: Path}. Raises RuntimeError without matplotlib."""
    if not records:
        return {}
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError("Matplotlib isn't installed. Run: pip install matplotlib") from exc

    out_dir = out_dir or CHART_DIR
    out_dir.mkdir(exist_ok=True)
    categories = Counter(r.get("category", "Unknown") for r in records)
    statuses = Counter(r.get("status", "Unknown") for r in records)
    dates = Counter(r.get("date", "Unknown") for r in records)
    paths = {}

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(list(categories.keys()), list(categories.values()), color=CHART_COLORS["bar"])
    ax.set_title("Cleanliness Reports by Category")
    ax.set_xlabel("Category")
    ax.set_ylabel("Number of reports")
    ax.spines[["top", "right"]].set_visible(False)
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
    fig.tight_layout()
    paths["category_chart"] = out_dir / "category_chart.png"
    fig.savefig(paths["category_chart"], dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.pie(list(statuses.values()), labels=list(statuses.keys()), autopct="%1.1f%%",
           colors=[CHART_COLORS.get(s, "#999999") for s in statuses.keys()],
           wedgeprops={"edgecolor": "white"})
    ax.set_title("Report Status Distribution")
    fig.tight_layout()
    paths["status_chart"] = out_dir / "status_chart.png"
    fig.savefig(paths["status_chart"], dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    sorted_dates = sorted(dates)
    ax.plot(sorted_dates, [dates[d] for d in sorted_dates], marker="o", color=CHART_COLORS["line"])
    ax.set_title("Reports Over Time")
    ax.set_xlabel("Date")
    ax.set_ylabel("Reports")
    ax.spines[["top", "right"]].set_visible(False)
    step = max(1, len(sorted_dates) // 12)
    ax.set_xticks(range(0, len(sorted_dates), step))
    ax.set_xticklabels(sorted_dates[::step], rotation=25, ha="right")
    fig.tight_layout()
    paths["daily_trend"] = out_dir / "daily_trend.png"
    fig.savefig(paths["daily_trend"], dpi=150)
    plt.close(fig)
    return paths


# --------------------------------------------------------------------------
# Exports
# --------------------------------------------------------------------------
def build_summary_markdown(records) -> str:
    s = compute_stats(records)
    lines = ["# Campus Cleanliness Reporter — Executive Summary", "",
             f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", "",
             f"- **Total reports:** {s['total']}",
             f"- **Resolved:** {s['resolved']}",
             f"- **Pending:** {s['pending']}",
             f"- **In Progress:** {s['in_progress']}",
             f"- **Resolution rate:** {s['resolution_rate']:.1f}%", "",
             "## Category breakdown", ""]
    lines += [f"- {k}: {v}" for k, v in s["categories"]]
    lines += ["", "## Top locations", ""]
    lines += [f"- {k}: {v}" for k, v in s["locations"]]
    lines += ["", "## All records", "",
              "| ID | Date | Location | Category | Priority | Status |", "|---|---|---|---|---|---|"]
    lines += [f"| {r['id']} | {r['date']} | {r['location']} | {r['category']} | {r['priority']} | {r['status']} |"
              for r in records]
    return "\n".join(lines)


def build_audit_log(records) -> str:
    return "\n".join(f"[{r['date']}] #{r['id']} {r['location']} — {r['category']}: "
                     f"{r['description']} ({r['status']})" for r in records)


def export_summary(records):
    """Write summary_report.md and audit_log.txt. Returns (md_text, txt_text)."""
    if not records:
        raise ValueError("No reports to export.")
    md, txt = build_summary_markdown(records), build_audit_log(records)
    REPORT_MD.write_text(md, encoding="utf-8")
    REPORT_TXT.write_text(txt, encoding="utf-8")
    return md, txt


# --------------------------------------------------------------------------
# Import
# --------------------------------------------------------------------------
def parse_csv_text(text: str):
    """Parse CSV text. Returns (valid_rows, errors) where errors is [(row_number, message)].

    Rows have no id yet; ids are assigned when they are added to the data set.
    Missing priority defaults to Medium, missing status to Pending, missing date to today.
    """
    valid, errors = [], []
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff"), newline=""))
    if reader.fieldnames is None:
        return [], [(1, "File is empty or has no header row.")]
    headers = {h.strip().lower() for h in reader.fieldnames if h}
    missing = {"location", "category", "description"} - headers
    if missing:
        return [], [(1, f"Missing required column(s): {', '.join(sorted(missing))}.")]
    for row_num, raw in enumerate(reader, start=2):
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items() if k}
        clean, err = validate_report(
            row.get("location"), row.get("category"), row.get("description"),
            row.get("priority") or "Medium", row.get("status") or "Pending",
            row.get("date") or date.today().isoformat())
        if err:
            errors.append((row_num, err))
        else:
            valid.append(clean)
    return valid, errors


def append_rows(records, rows):
    """Give each validated row a fresh id and append it. Returns the number added."""
    for row in rows:
        records.append({"id": next_id(records), **row})
    return len(rows)


def import_csv_file(records, file_path: Path):
    """Terminal helper: import a CSV from disk. Returns (added, errors)."""
    text = Path(file_path).read_text(encoding="utf-8-sig")
    rows, errors = parse_csv_text(text)
    return append_rows(records, rows), errors


# --------------------------------------------------------------------------
# Demo and sample data
# --------------------------------------------------------------------------
def generate_demo(records, count=40, rng: random.Random | None = None):
    """Append `count` random records spread over the last 30 days. Returns number added."""
    rng = rng or random
    start = date.today() - timedelta(days=29)
    for _ in range(count):
        records.append({
            "id": next_id(records),
            "date": (start + timedelta(days=rng.randint(0, 29))).isoformat(),
            "location": rng.choice(DEMO_LOCATIONS),
            "category": rng.choice(CATEGORIES),
            "description": rng.choice(DEMO_DESCRIPTIONS),
            "priority": rng.choice(PRIORITIES),
            "status": rng.choices(STATUSES, weights=[4, 3, 3])[0],
        })
    return count


def load_sample(records, source="json"):
    """Append the supplied sample file (json or csv) with fresh ids. Returns (added, errors)."""
    if source == "csv":
        if not SAMPLE_CSV.exists():
            return 0, [(0, f"{SAMPLE_CSV.name} was not found in the project folder.")]
        return import_csv_file(records, SAMPLE_CSV)
    if not SAMPLE_JSON.exists():
        return 0, [(0, f"{SAMPLE_JSON.name} was not found in the project folder.")]
    data, warnings = read_records(SAMPLE_JSON)
    rows, errors = [], [(0, w) for w in warnings]
    for i, row in enumerate(data, start=1):
        clean, err = validate_report(row["location"], row["category"], row["description"],
                                     row["priority"], row["status"], row["date"])
        if err:
            errors.append((i, err))
        else:
            rows.append(clean)
    return append_rows(records, rows), errors

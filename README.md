# Campus Cleanliness Reporter

A campus cleanliness tracker with a modern **Streamlit** web interface and a classic terminal version. Both share the same logic (`core.py`) and the same local data files.

## Requirements
- Python 3.10+
- Packages in `requirements.txt` (Streamlit, Matplotlib, pandas)

## Run
1. Open this folder in VS Code or a terminal.
2. (Recommended) Create a virtual environment:
   - Windows: `py -m venv .venv` then `.venv\Scripts\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
3. Install dependencies: `python -m pip install -r requirements.txt`
4. Start the GUI: `streamlit run app.py`
   Or the terminal version: `python main.py` (Windows may use `py main.py`)

## Pages in the GUI
| Page | What it does |
|---|---|
| Dashboard | Totals, resolution rate, high-priority alert, category, location, priority and date trend |
| Add report | Validated form; date is today, status starts as Pending, ID is automatic |
| All reports | Sortable table with colour-coded status and priority, CSV download |
| Search and filter | Keyword plus category, status and priority filters |
| Update status | Pick a report and change its status; saved immediately |
| Charts | Category, status and date charts; saved to `charts/` and downloadable |
| Export | Writes `summary_report.md` and `audit_log.txt`, with downloads |
| Import CSV | Upload, preview valid rows, see rejected rows with reasons |
| Demo data | 40 random records, or the supplied `sample_reports.json` / `sample_reports.csv` |

## Data files
`reports.json` and `reports.csv` are created when you save records and stay in this folder. Delete them to start fresh.

## CSV import format
Required columns: `location`, `category`, `description`. Optional: `date` (YYYY-MM-DD, not in the future), `priority` (default Medium), `status` (default Pending). Category, priority and status are matched without regard to capitalisation. Any `id` column is ignored and new IDs are assigned.

Categories: Litter, Overflowing Bin, Dirty Toilet, Water Stagnation, Food Waste, Other.

## Files
- `app.py` Streamlit interface
- `main.py` terminal interface
- `core.py` shared logic (storage, validation, stats, charts, exports, import, demo data)
- `sample_reports.csv`, `sample_reports.json` 40 example reports

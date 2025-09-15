
# 🍍 Pineapple Can Planner — Streamlit Web App (Starter)

A minimal, friendly web app to plan production time for canned pineapple (with chunks). Enter order quantity and days, then simulate extra crew.

## 🚀 Quick start (local)

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Open the URL shown (usually http://localhost:8501).

## 📦 Files

- `app.py` — Streamlit app
- `requirements.txt` — dependencies
- `config.json` — planning parameters (WorkingHoursPerDay, ShiftsPerDay, OEE, MinCrew)
- `rates.csv` — per-step capacities and labor minutes

## 🔧 Customize

- Edit `config.json` and `rates.csv` with your factory data.
- In the app sidebar, you can upload your own `config.json` and `rates.csv` to test scenarios quickly.

## ☁️ Deploy (one of)

- **Streamlit Community Cloud**: create a public Git repo with these files → deploy in minutes.
- **Docker**: build a small image and run behind your intranet.
- **VM**: `pip install -r requirements.txt && streamlit run app.py` and reverse proxy via Nginx.

## 📐 Model (simplified)

- Required throughput = Qty / (WorkingHoursPerDay × ShiftsPerDay × Days × OEE)
- Bottleneck = step with min( machine_rate × parallel × availability × efficiency )
- Crew (base) = ceil( (Qty × Σ man_min_per_unit) / (WorkingMinutesTotal) ), not below MinCrew
- Finish days = LaborMinutesTotal / (Crew × WorkingMinutesPerDay × ShiftsPerDay × 60)

Adjust as needed for changeovers, batch/retort cycles, or QC holds.

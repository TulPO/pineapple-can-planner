
import json
import pandas as pd
import streamlit as st

st.set_page_config(page_title="🍍 Pineapple Can Planner", page_icon="🍍", layout="centered")

st.title("🍍 Pineapple Can Planner")
st.caption("Enter order quantity and planning horizon, then simulate crew changes. Upload your own Rates/Config or use defaults.")

# --- Sidebar: data sources ---
st.sidebar.header("Data Sources")
cfg_file = st.sidebar.file_uploader("Upload config.json (optional)", type=["json"])
rates_file = st.sidebar.file_uploader("Upload rates.csv (optional)", type=["csv"])

# --- Load Config ---
DEFAULT_CFG = {
    "WorkingHoursPerDay": 8,
    "ShiftsPerDay": 1,
    "OEE": 0.8,
    "MinCrew": 3
}

def load_config(file):
    if file is None:
        return DEFAULT_CFG
    try:
        return json.loads(file.read().decode("utf-8"))
    except Exception as e:
        st.sidebar.error(f"Config load error: {e}")
        return DEFAULT_CFG

cfg = load_config(cfg_file)

# --- Load Rates ---
DEFAULT_RATES = pd.DataFrame([
    {"step":"Cut & Trim","machine_rate":1200,"man_min_per_unit":0.03,"parallel":2,"availability":0.9,"efficiency":0.9},
    {"step":"Blanching","machine_rate":1500,"man_min_per_unit":0.01,"parallel":1,"availability":0.9,"efficiency":0.85},
    {"step":"Can Filling","machine_rate":1000,"man_min_per_unit":0.02,"parallel":1,"availability":0.95,"efficiency":0.9},
    {"step":"Seaming","machine_rate":950,"man_min_per_unit":0.01,"parallel":1,"availability":0.95,"efficiency":0.92},
    {"step":"Retort","machine_rate":800,"man_min_per_unit":0.005,"parallel":1,"availability":0.9,"efficiency":0.9},
    {"step":"Label & Pack","machine_rate":1300,"man_min_per_unit":0.015,"parallel":1,"availability":0.95,"efficiency":0.9},
])

def load_rates(file):
    if file is None:
        return DEFAULT_RATES.copy()
    try:
        df = pd.read_csv(file)
        # basic sanity columns
        needed = {"step","machine_rate","man_min_per_unit","parallel","availability","efficiency"}
        missing = needed - set(df.columns.str.lower())
        # Normalize to lower-case column names to be forgiving
        df.columns = [c.lower() for c in df.columns]
        if missing:
            st.sidebar.error("rates.csv missing columns: " + ", ".join(sorted(missing)))
            return DEFAULT_RATES.copy()
        return df
    except Exception as e:
        st.sidebar.error(f"Rates load error: {e}")
        return DEFAULT_RATES.copy()

rates = load_rates(rates_file)

# --- Inputs ---
st.subheader("Inputs")
col1, col2, col3 = st.columns(3)
qty = col1.number_input("Order Qty (units)", min_value=1, value=10000, step=100)
days = col2.number_input("Days Available", min_value=1, value=5, step=1)
extra_crew = col3.number_input("Extra Crew (+)", min_value=0, value=0, step=1)

with st.expander("Planning Parameters (from config.json)"):
    st.write(cfg)

# --- Core calculations ---
WorkingHoursPerDay = float(cfg.get("WorkingHoursPerDay", 8))
ShiftsPerDay = float(cfg.get("ShiftsPerDay", 1))
OEE = float(cfg.get("OEE", 0.8))
MinCrew = int(cfg.get("MinCrew", 1))

total_hours = WorkingHoursPerDay * ShiftsPerDay * days * OEE

# Ensure columns correct case for internal use
rates = rates.rename(columns={
    "step":"step",
    "machine_rate":"machine_rate",
    "man_min_per_unit":"man_min_per_unit",
    "parallel":"parallel",
    "availability":"availability",
    "efficiency":"efficiency",
})

rates["capacity_u_per_hr"] = rates["machine_rate"] * rates["parallel"] * rates["availability"] * rates["efficiency"]

# Bottleneck
if (rates["capacity_u_per_hr"] <= 0).all():
    bottleneck_step = None
    bottleneck_cap = 0.0
else:
    idx = rates["capacity_u_per_hr"].idxmin()
    bottleneck_step = str(rates.loc[idx, "step"])
    bottleneck_cap = float(rates.loc[idx, "capacity_u_per_hr"])

required_throughput = qty / total_hours if total_hours > 0 else float("inf")
machine_feasible = bottleneck_cap >= required_throughput if total_hours > 0 else False

# Labor
man_min_per_unit_sum = float(rates["man_min_per_unit"].sum())
labor_min_total = qty * man_min_per_unit_sum  # minutes
working_minutes_total = WorkingHoursPerDay * ShiftsPerDay * 60 * days
crew_base = max(MinCrew, int((labor_min_total / max(1, working_minutes_total) + 0.9999)//1))  # ceiling

def finish_days(crew):
    if crew <= 0: 
        return float("inf")
    return labor_min_total / (crew * WorkingHoursPerDay * ShiftsPerDay * 60)

finish_base = finish_days(crew_base)
finish_with_extra = finish_days(crew_base + int(extra_crew))

# --- Output cards ---
st.subheader("Results")
m1, m2 = st.columns(2)
with m1:
    st.metric("Required Throughput", f"{required_throughput:,.2f} u/hr")
    st.metric("Bottleneck Step", bottleneck_step if bottleneck_step else "—")
    st.metric("Bottleneck Capacity", f"{bottleneck_cap:,.0f} u/hr")
with m2:
    st.metric("Machine Feasible?", "YES" if machine_feasible else "NO")
    st.metric("Crew Needed (Base)", f"{crew_base} persons")
    st.metric("Labor Minutes Total", f"{labor_min_total:,.0f} min")

st.divider()
st.subheader("Schedule Estimate")
s1, s2 = st.columns(2)
s1.metric("Finish Days (Base)", f"{finish_base:,.2f} d")
s2.metric("Finish Days (With Extra)", f"{finish_with_extra:,.2f} d")

# Recommendations
st.subheader("Recommendations")
recs = []
if not machine_feasible:
    recs.append("⚠️ Machine bottleneck too tight vs. required throughput. Consider speed-up, parallel machine, or reduce changeover losses.")
if finish_with_extra < finish_base:
    recs.append(f"✅ Adding +{int(extra_crew)} crew reduces finish time from {finish_base:,.2f} d to {finish_with_extra:,.2f} d.")
if crew_base > MinCrew:
    recs.append(f"👥 Crew requirement exceeds minimum ({MinCrew}). Verify MTM and balance staffing across steps.")
if not recs:
    recs.append("All good. Plan meets horizon with current parameters.")
for r in recs:
    st.write("- " + r)

with st.expander("Step Capacities"):
    show_cols = ["step","machine_rate","parallel","availability","efficiency","capacity_u_per_hr","man_min_per_unit"]
    st.dataframe(rates[show_cols], use_container_width=True)

st.caption("Tip: Export this app to Streamlit Cloud or run locally with `streamlit run app.py`.")

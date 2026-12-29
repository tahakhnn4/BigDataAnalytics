"""Next-day ridership estimate for Zu Peshawar BRT. Model: fitted on 2021-2022, frozen. Run: python gradio_app/app.py"""
import sys
from datetime import date, datetime
from pathlib import Path
import joblib, numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from src.utilities.calendar_pk import features
B = joblib.load(ROOT / "models/daily_B.joblib"); LO, HI = 1_000, 400_000
FIRST, LAST = date(2021, 1, 30), date(2023, 12, 31)

def predict(day, lag1, lag7, lag14, roll7, roll28):
    try: d = datetime.strptime(str(day).strip(), "%Y-%m-%d").date()
    except ValueError: raise ValueError("Enter the date as YYYY-MM-DD, for example 2023-10-16.")
    if not FIRST <= d <= LAST: raise ValueError(f"Choose a date from {FIRST} to {LAST}. The holiday calendar and the study stop there.")
    vals = {"Yesterday": lag1, "Same weekday last week": lag7, "Two weeks ago": lag14, "7-day average": roll7, "28-day average": roll28}
    for k, v in vals.items():
        if v is None or not np.isfinite(float(v)): raise ValueError(f"{k}: enter a number.")
        if not LO <= float(v) <= HI: raise ValueError(f"{k}: must be between {LO:,} and {HI:,} riders.")
    X = features([pd.Timestamp(d)]); X[["lag1", "lag7", "lag14", "roll7", "roll28"]] = [float(v) for v in vals.values()]
    p = float(B["model"].predict(X[B["columns"]])[0]); r = X.iloc[0]
    notes = [n for n, c in (("Ramadan", r.ramadan), ("Eid day", r.eid_fitr_day or r.eid_adha_day), ("days after Eid", r.eid_fitr_after or r.eid_adha_after), ("public holiday", r.holiday)) if c]
    return p, f"{d:%A}" + (f", {', '.join(notes)}" if notes else "")

def ui(*a):
    import gradio as gr
    try: p, n = predict(*a)
    except ValueError as e: raise gr.Error(str(e))
    return f"## {p:,.0f} riders\n{n}\n\nOn 2023 test days this model was off by 22,600 riders on average, and it tends to guess high. Holidays and disrupted days are its weakest cases."

def build():
    import gradio as gr
    with gr.Blocks(title="Zu Peshawar BRT ridership estimate") as app:
        gr.Markdown("# Zu Peshawar BRT: next-day ridership estimate\nEnter a date and the recent daily totals. This is a student model, not an official TransPeshawar forecast.")
        with gr.Row():
            with gr.Column():
                i = [gr.Textbox("2023-10-16", label="Date (YYYY-MM-DD)")] + [gr.Number(v, label=l, precision=0) for l, v in (("Yesterday", 137000), ("Same weekday last week", 243000), ("Two weeks ago", 246000), ("7-day average", 212000), ("28-day average", 211000))]
                b = gr.Button("Estimate ridership", variant="primary")
            o = gr.Markdown()
        b.click(ui, i, o, api_name="estimate")
    return app
if __name__ == "__main__": build().launch()

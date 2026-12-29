from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd, seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
ROOT = Path(__file__).resolve().parents[2]; F = ROOT / "outputs/figures"; P = ROOT / "data/processed"; EV = ROOT / "outputs/evaluation"
INK, SEC, GRID, BASE = "#191919", "#666666", "#e7e7e7", "#c2c2c2"; BLUE, ORANGE, AQUA, CRIT = "#257de0", "#f47230", "#00b894", "#dc3c3d"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": SEC, "xtick.color": SEC, "ytick.color": SEC, "axes.edgecolor": BASE, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": .8, "axes.axisbelow": True, "ytick.major.size": 0, "savefig.dpi": 200, "savefig.bbox": "tight", "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlepad": 12})
k = lambda ax, a="y": getattr(ax, a + "axis").set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v/1000:.0f}k"))
def save(f, n): f.savefig(F / f"{n}.png"); plt.close(f)
D = pd.read_csv(P / "brt_daily.csv", parse_dates=["date"]).set_index("date"); y = D.ridership_published.where(D.operational == 1)

f, ax = plt.subplots(figsize=(10, 4)); ax.plot(y.index, y, color="#84b9f3", lw=.8, label="Daily riders"); ax.plot(y.index, y.where(D.copy_error == 0).rolling(28, min_periods=14).mean(), color="#1757ac", lw=2, label="28-day average")
c = D[D.copy_error == 1]; ax.scatter(c.index, c.ridership_published, s=48, color=CRIT, edgecolor="white", lw=1.5, zorder=5, label="Copy-paste error in the source")
ax.axvline(pd.Timestamp("2023-01-01"), color=SEC, lw=1); ax.set_ylim(0, 325000); ax.text(pd.Timestamp("2022-12-22"), 312000, "Training", ha="right", color=SEC); ax.text(pd.Timestamp("2023-01-12"), 312000, "Test", color=SEC)
k(ax); ax.set_title("Ridership recovered through 2021, then levelled off"); ax.legend(frameon=False, ncol=3, loc="upper left", bbox_to_anchor=(0, -.08)); save(f, "01_daily_ridership")

H = pd.read_csv(P / "brt_hourly.csv", parse_dates=["date"]).query("operational==1 and copy_error==0"); dw = H.date.dt.dayofweek; H["type"] = np.select([dw == 6, dw == 5], ["Sunday", "Saturday"], "Weekday")
q = H.groupby(["type", "hour"]).ridership.mean().unstack(0); f, ax = plt.subplots(figsize=(8, 4.2))
for n, col in (("Weekday", BLUE), ("Saturday", ORANGE), ("Sunday", AQUA)): ax.plot(q.index, q[n], color=col, lw=2, label=n)
for n, h, dy in (("Weekday", 14, 700), ("Saturday", 14, 700), ("Sunday", 16, 700)): ax.text(h, q.loc[h, n] + dy, n, ha="center")
ax.set_ylim(0); ax.set_xticks(range(6, 23, 2)); ax.set_xticklabels([f"{h}:00" for h in range(6, 23, 2)]); k(ax); ax.set_ylabel("Riders per hour"); ax.set_title("Weekdays have a sharp 8:00 peak; Sundays build slowly to 17:00"); ax.legend(frameon=False, ncol=3, loc="upper left", bbox_to_anchor=(0, -.1)); save(f, "02_hourly_profile")

m = H[H.date.dt.year == 2023].assign(d=dw).pivot_table(index="d", columns="hour", values="ridership"); m.index = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
f, ax = plt.subplots(figsize=(9, 3.4)); sns.heatmap(m / 1000, cmap=LinearSegmentedColormap.from_list("b", ["#eef5fe", "#84b9f3", "#257de0", "#0e3d7e"]), linewidths=2, linecolor="white", ax=ax, cbar_kws={"label": "Thousand riders per hour"}); ax.set_xlabel("Hour starting"); ax.set_ylabel(""); ax.tick_params(length=0); plt.setp(ax.get_yticklabels(), rotation=0); ax.set_title("Friday dips at 13:00, then recovers (2023)"); save(f, "03_heatmap_2023")

S = pd.read_csv(P / "brt_station_daily.csv", parse_dates=["date"]); S = S[S.date.isin(D.index[D.operational == 1])]; t = S[S.date.dt.year == 2023].groupby("station").ridership.mean().sort_values()
f, ax = plt.subplots(figsize=(8, 7.6)); ax.barh(t.index, t, color=BLUE, height=.7); ax.grid(axis="y", visible=False); ax.grid(axis="x"); k(ax, "x"); ax.spines["bottom"].set_visible(False); ax.spines["left"].set_visible(True); ax.set_title("Saddar Bazar is the busiest corridor station (2023 daily average)")
for i, v in enumerate(t):
    if i >= 25 or i == 0: ax.text(v + 120, i, f"{v:,.0f}", va="center", fontsize=9)
save(f, "04_station_rank_2023")

p = pd.read_csv(EV / "daily_forecast_predictions_2023.csv", parse_dates=["date"]).set_index("date"); p = p[p.copy_error == 0].asfreq("D"); A, B = "A strict | ElasticNet (log)", "B day-ahead | Ridge (log)"
f, axs = plt.subplots(2, 1, figsize=(10, 6.6), sharex=True, sharey=True)
for ax, c, tt in ((axs[0], A, "Strict model (calendar only): expected growth that never came"), (axs[1], B, "Day-ahead model: follows demand, misses sudden disruptions")):
    ax.plot(p.index, p.actual_published, color=BLUE, lw=1.6, label="Actual"); ax.plot(p.index, p[c], color=ORANGE, lw=1.6, label="Predicted"); k(ax); ax.set_ylim(0); ax.set_title(tt, fontsize=11)
axs[1].legend(frameon=False, ncol=2, loc="upper left", bbox_to_anchor=(0, -.1)); f.tight_layout(); save(f, "05_actual_vs_predicted_2023")

R = pd.read_csv(EV / "daily_forecast_metrics.csv"); R = R[(R.subset == "All verified days") & ~R.model.str.contains("POST")]; f, axs = plt.subplots(1, 2, figsize=(11, 3.6), sharex=True)
for ax, pr, tt in ((axs[0], "A strict", "Strict: nothing from 2023"), (axs[1], "B day-ahead", "Day-ahead: recent totals known")):
    r = R[R.protocol == pr].iloc[::-1]; n = [x.replace("Baseline: weekday mean, last 12 months", "Baseline: weekday mean").replace("Baseline: same weekday last week", "Baseline: last week") + ("  (selected)" if s else "") for x, s in zip(r.model, r.selected)]
    ax.barh(n, r.RMSE, color=[BLUE if s else "#c2c2c2" for s in r.selected], height=.62); ax.set_title(tt, fontsize=11); ax.grid(axis="y", visible=False); ax.grid(axis="x"); k(ax, "x"); ax.set_xlim(0, 97000); ax.set_xlabel("RMSE on 2023, riders per day (lower is better)")
    for i, v in enumerate(r.RMSE): ax.text(v + 900, i, f"{v:,.0f}", va="center", fontsize=9)
f.tight_layout(); save(f, "06_model_comparison")

e = (p[B] - p.actual_published).dropna(); w = e.loc[e.abs().nlargest(10).index].iloc[::-1]; f, ax = plt.subplots(figsize=(8, 4)); ax.barh([d.strftime("%a %d %b") for d in w.index], w, color=[ORANGE if v > 0 else BLUE for v in w], height=.62); ax.axvline(0, color=BASE); ax.grid(axis="y", visible=False); ax.grid(axis="x"); k(ax, "x")
ax.set_xlabel("Predicted minus actual riders"); ax.set_title("The ten largest day-ahead misses are mostly holidays or disrupted days"); save(f, "07_largest_errors")

s = pd.read_csv(ROOT / "outputs/tables/sentiment_vs_rating.csv").set_index("sentiment").loc[["negative", "neutral", "positive"]]; f, ax = plt.subplots(figsize=(6.5, 2.8)); ax.barh(s.index.str.title(), s.recommended_pct, color=BLUE, height=.55); ax.set_xlim(0, 100); ax.grid(axis="y", visible=False); ax.grid(axis="x"); ax.invert_yaxis(); ax.set_xlabel("Reviewers who recommend the airline (%)"); ax.set_title("TextBlob sentiment agrees with what reviewers recommend")
for i, (v, n) in enumerate(zip(s.recommended_pct, s.reviews)): ax.text(v + 1, i, f"{v:.0f}%  ({n:,} reviews)" if v < 60 else f"{v:.0f}%  ({n:,})", va="center", fontsize=9)
save(f, "08_sentiment")

r = pd.read_csv(ROOT / "outputs/tables/spark_route_by_year.csv").set_index("route") / 1e6; r = r.sort_values("2023"); f, ax = plt.subplots(figsize=(8, 5)); h = .26
for i, (c, col) in enumerate((("2021", "#84b9f3"), ("2022", "#338ced"), ("2023", "#0f4a96"))): ax.barh(np.arange(len(r)) + (i - 1) * h, r[c], height=h - .03, color=col, label=c)
ax.set_yticks(range(len(r)), r.index); ax.grid(axis="y", visible=False); ax.grid(axis="x"); ax.legend(frameon=False, ncol=3, loc="upper left", bbox_to_anchor=(0, -.1)); ax.set_xlabel("Million riders per year", loc="right"); ax.set_title("ER-09 and DR-06 carried the most feeder riders in 2023"); save(f, "09_feeder_routes")

# architecture
f, ax = plt.subplots(figsize=(12, 5.6)); ax.axis("off"); ax.set_xlim(0, 12); ax.set_ylim(0, 5.6)
def box(x, y0, t, s, c="#eef5fe", w=2.05, h=1.15): ax.add_patch(matplotlib.patches.FancyBboxPatch((x, y0), w, h, boxstyle="round,pad=.02,rounding_size=.08", fc=c, ec=BASE)); ax.text(x + w / 2, y0 + h * .68, t, ha="center", va="center", weight="bold", fontsize=10); ax.text(x + w / 2, y0 + h * .3, s, ha="center", va="center", fontsize=8, color=SEC)
def arr(a, b): ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color=SEC, lw=1.2, shrinkA=2, shrinkB=2))
box(.05, 3.9, "3 official PDFs", "2021, 2022, 2023"); box(2.5, 3.9, "Extraction", "text layer + OCR\nchecksum per column"); box(4.95, 3.9, "Clean tables", "CSV and Parquet\nquality flags"); box(7.4, 3.9, "Spark", "SQL, windows, joins\nMLlib"); box(9.85, 3.9, "Forecast models", "fit 2021-22\ntest 2023")
box(4.95, 2.1, "Simulated stream", "24 files, watermark\ncheckpoint"); box(7.4, 2.1, "Star schema", "MySQL (run)\nPower BI (ready)"); box(9.85, 2.1, "Gradio app", "next-day estimate")
box(.05, .3, "Public datasets", "retail, reviews,\nsurvey, NYC taxi 2018", "#f4f4f4"); box(2.5, .3, "Spark + SQL tasks", "cleaning, sentiment,\nclassification", "#f4f4f4"); box(4.95, .3, "BigQuery SQL", "validated locally\ncloud run pending", "#f4f4f4")
for a, b in (((2.13, 4.47), (2.47, 4.47)), ((4.58, 4.47), (4.92, 4.47)), ((7.03, 4.47), (7.37, 4.47)), ((9.48, 4.47), (9.82, 4.47)), ((5.97, 3.87), (5.97, 3.28)), ((6.9, 3.87), (7.7, 3.28)), ((10.87, 3.87), (10.87, 3.28)), ((2.13, .87), (2.47, .87)), ((4.58, .87), (4.92, .87))): arr(a, b)
ax.text(.05, 5.35, "Real BRT data", weight="bold", fontsize=11); ax.text(.05, 1.72, "Separate public data, never merged with BRT", weight="bold", fontsize=11); save(f, "10_architecture")
import shutil; shutil.copy(F / "10_architecture.png", ROOT / "docs/architecture/architecture.png")

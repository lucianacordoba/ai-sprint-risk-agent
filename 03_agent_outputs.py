"""
03_agent_outputs.py
--------------------
Uses the risk model built in 02_build_risk_model.py to generate the
three concrete outputs the AI agents were designed to produce. This
is the Python "engine" behind what became three Atlassian Rovo
agents (using Gemini) I configured for a mobile engineering team:

1. Pre-Testing Risk Scoring — scores every ticket in a NEW backlog
   (not yet in Testing) as Low/Medium/High/Critical risk, estimates
   its testing time using the compound delay formula, and drafts a
   ready-to-post escalation comment in English AND Spanish for any
   High/Critical ticket — mirroring the bilingual, event-driven
   escalation agent used day-to-day by the real team.
   -> data/agent_risk_alerts.md

2. Weekly Executive Report — takes a snapshot of ticket status
   transitions for an active cycle and rolls it up into an
   executive-friendly weekly update (Ready for product / Rejected /
   In Progress / Blocked + metrics), the same structure used by the
   weekly-reporting agent.
   -> data/weekly_executive_report.md

3. Daily QA Digest — generates a personal "what to test today" report
   grouped by cycle and priority, the same structure used by the
   daily-QA-assistant agent.
   -> data/daily_qa_digest.md

Also renders the dashboard: dashboard/ai_sprint_agent_dashboard.png
"""

import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib as mpl

RNG = np.random.default_rng(77)

with open("data/risk_model.json") as f:
    model = json.load(f)

backlog = pd.read_csv("data/current_backlog_raw.csv")

# ---------------------------------------------------------------
# 1. Pre-Testing risk scoring + bilingual escalation drafts
# ---------------------------------------------------------------
def estimate_testing_days(sp, multi_area):
    base = model["base_testing_days_per_sp"] * sp
    if sp == 5:
        base *= model["sp_5_multiplier"]
    if sp == 8:
        base *= model["sp_8_multiplier"]
    baseline_rejections = 1.8 if multi_area else 1.1  # nav overhaul = higher baseline
    k = model["compound_k"]
    return round(base * (1 + k * baseline_rejections), 1)

def score_risk(sp, multi_area, ac_defined):
    if not ac_defined:
        return "Blocked (missing AC)"
    if sp >= 8 or (multi_area and sp >= 5):
        return "Critical"
    if sp >= 5:
        return "High"
    if sp >= 3 and multi_area:
        return "Medium"
    return "Low"

backlog["risk_level"] = backlog.apply(
    lambda r: score_risk(r.story_points, r.multi_area, r.acceptance_criteria_defined), axis=1)
backlog["est_testing_days"] = backlog.apply(
    lambda r: estimate_testing_days(r.story_points, r.multi_area), axis=1)
backlog.to_csv("data/current_backlog_scored.csv", index=False)

n_by_risk = backlog["risk_level"].value_counts()
print("Backlog risk distribution:")
print(n_by_risk)

alert_lines = ["# Pre-Testing Risk Alerts — Global Navigation Overhaul\n",
               f"Scored {len(backlog)} tickets against the historical risk model "
               f"(base {model['base_testing_days_per_sp']} testing days/SP, "
               f"{model['sp_5_multiplier']}x multiplier at 5 SP, compound_k={model['compound_k']}).\n"]

for _, r in backlog[backlog.risk_level.isin(["Critical", "High", "Blocked (missing AC)"])].iterrows():
    alert_lines.append(f"## {r.ticket_id} — {r.title}")
    alert_lines.append(f"**Risk level:** {r.risk_level}  |  **SP:** {r.story_points}  |  "
                        f"**Multi-area UI:** {'Yes' if r.multi_area else 'No'}  |  "
                        f"**Est. testing time:** {r.est_testing_days}d\n")
    if r.risk_level == "Blocked (missing AC)":
        alert_lines.append("**EN:** 🛑 Missing Definition: this ticket has no documented "
                            "acceptance criteria. Testing cannot be reliably estimated or "
                            "executed until AC is defined. Returning to Product for definition.")
        alert_lines.append("**ES:** 🛑 Definición faltante: este ticket no tiene criterios de "
                            "aceptación documentados. No se puede estimar ni ejecutar el testing "
                            "de forma confiable hasta que se definan. Se devuelve a Producto.\n")
    else:
        formula_note_en = (f"Total Testing Time ≈ Base × (1 + {model['compound_k']} × Rejections). "
                            f"At this ticket's size/UI-scope, the historical baseline points to "
                            f"~{r.est_testing_days} days in Testing.")
        formula_note_es = (f"Tiempo total en Testing ≈ Base × (1 + {model['compound_k']} × Rechazos). "
                            f"Según el tamaño/alcance de UI de este ticket, la base histórica indica "
                            f"~{r.est_testing_days} días en Testing.")
        alert_lines.append(f"**EN:** ⚠️ {r.risk_level} Risk Predictor: based on historical "
                            f"patterns, tickets of this size/type carry a baseline of elevated "
                            f"rejections. {formula_note_en} Requesting an extra peer Dev Review "
                            f"before this moves to Testing.")
        alert_lines.append(f"**ES:** ⚠️ Predictor de Riesgo {r.risk_level}: según patrones "
                            f"históricos, este tamaño/tipo de ticket tiene una base de rechazos "
                            f"elevada. {formula_note_es} Se solicita un Dev Review adicional antes "
                            f"de pasar a Testing.\n")

with open("data/agent_risk_alerts.md", "w") as f:
    f.write("\n".join(alert_lines))
print(f"\nWrote {len(backlog[backlog.risk_level.isin(['Critical','High','Blocked (missing AC)'])])} "
      f"escalation drafts -> data/agent_risk_alerts.md")

# ---------------------------------------------------------------
# 2. Weekly executive report (synthetic snapshot of an active cycle)
# ---------------------------------------------------------------
READY = [
    ("TCK-6201", "Add multi-factor recovery codes", "Lets users regain account access without support tickets."),
    ("TCK-6215", "Dark mode toggle now persists across sessions", "Removes a top user-reported annoyance."),
    ("TCK-6230", "Export activity report to CSV", "Unblocks a recurring request from enterprise customers."),
]
REJECTED = [
    ("TCK-6244", "Bulk-archive items from list view", "QA found data loss when archiving mid-sync; sent back for a fix.", 3),
    ("TCK-6251", "Push notification grouping", "Group summaries showed stale counts on Android after 2 rejections.", 2),
]
IN_PROGRESS = [
    ("TCK-6260", "Redesign empty-state illustrations", "In Testing, no blockers."),
    ("TCK-6266", "Add inline validation to signup form", "In Testing, verified on staging build 4.2.1."),
]
BLOCKED = [
    ("TCK-6270", "Cross-platform recording sync", "Blocked on a shared component from the web team.", ["TCK-6271"]),
]

report = []
report.append("# Weekly Sprint Update — Mobile Engineering\n")
report.append("This week's cycle made solid progress on account-recovery and reporting "
               "features, with three items ready for release. The main risk is a bulk-archive "
               "data-loss bug that required two QA rejections to resolve, plus one item blocked "
               "on a cross-team dependency.\n")

report.append("## Ready for product")
for k, title, impact in READY:
    report.append(f"- **{k} – {title}**\n  Impact: {impact}")
report.append("")

report.append("## Rejected")
for k, title, reason, n_rej in REJECTED:
    report.append(f"- **{k} – {title}** ({n_rej} rejections)\n  {reason}")
report.append("")

report.append("## In Progress")
for k, title, note in IN_PROGRESS:
    report.append(f"- **{k} – {title}**\n  {note}")
report.append("")

report.append("## Blocked")
for k, title, reason, related in BLOCKED:
    report.append(f"- **{k} – {title}**\n  Blocker: {reason} Related: {', '.join(related)}")
report.append("")

report.append("## New bug tickets: 2")
report.append("- TCK-6280: Nav bar renders wrong height on tablets")
report.append("- TCK-6281: Export CSV drops last row when filtered\n")

report.append("## Risks")
report.append("- **Schedule:** the bulk-archive rejection (3 rounds) consumed ~40% of this "
               "week's QA capacity, per the compound-delay model.")
report.append("- **Dependency:** the cross-platform sync blocker has no committed date from "
               "the web team yet.\n")

report.append("## Metrics summary")
report.append(f"- Completed (ready for product): {len(READY)}")
report.append(f"- In testing: {len(IN_PROGRESS)}")
report.append(f"- Blocked: {len(BLOCKED)}")
report.append(f"- Rejected: {len(REJECTED)}")
report.append("- New bugs: 2")

with open("data/weekly_executive_report.md", "w") as f:
    f.write("\n".join(report))
print("Wrote weekly executive report -> data/weekly_executive_report.md")

# ---------------------------------------------------------------
# 3. Daily QA digest
# ---------------------------------------------------------------
digest = ["# Daily QA Report\n", "## Routine Reminders",
          "- Check your email: remember to check your inbox.",
          "- Check HubSpot: check for pending mentions or comments.\n",
          "## These are the tickets you have to work on today\n",
          "### Hotfix",
          "- **TCK-6299 – Crash on cold start (Android 14)** — High priority, another QA already commented.\n",
          "### Global Navigation Overhaul",
          "- TCK-5041 – Persist last visited tab (Low complexity)",
          "- TCK-5058 – Add breadcrumb trail to nested views (Medium complexity)",
          "- TCK-5073 – Migrate role-based section visibility (High complexity — Critical risk per model)\n",
          "## Recent Mentions",
          "- TCK-6244 – Bulk-archive items from list view: \"@qa can you re-check the sync edge case?\"",
          "- TCK-6270 – Cross-platform recording sync: \"@qa flagging this blocked, need your input on scope\"",
          ]
with open("data/daily_qa_digest.md", "w") as f:
    f.write("\n".join(digest))
print("Wrote daily QA digest -> data/daily_qa_digest.md")

# ---------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------
BG = "#0e1116"
PANEL = "#161b22"
TEXT = "#e6edf3"
ACCENT = "#5eead4"
ACCENT2 = "#818cf8"
ACCENT3 = "#f472b6"
GRID = "#30363d"

mpl.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": PANEL, "savefig.facecolor": BG,
    "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT, "ytick.color": TEXT,
    "axes.edgecolor": GRID, "grid.color": GRID, "font.size": 10,
})

hist = pd.read_csv("data/historical_tickets_clean.csv")
hist_features = hist[hist["type"] == "Feature"]
sp_summary = pd.read_csv("data/summary_by_story_points.csv")

fig, axes = plt.subplots(2, 2, figsize=(13, 9))
fig.suptitle("AI Sprint Risk Agent — Knowledge Base & Live Scoring", fontsize=15, color=TEXT, y=0.98)

# Panel 1: Sweet spot of risk
ax = axes[0, 0]
colors = [ACCENT3 if sp == 5 else (ACCENT2 if sp == 8 else ACCENT) for sp in sp_summary.story_points]
ax.bar(sp_summary.story_points.astype(str), sp_summary.avg_testing_days, color=colors)
ax.set_title("Avg. Testing Days by Story Points\n(the \"sweet spot of risk\")", color=TEXT)
ax.set_xlabel("Story Points"); ax.set_ylabel("Avg. Testing Days")
ax.grid(axis="y", alpha=0.3)

# Panel 2: Rejection rate multi-area vs single-area
ax = axes[0, 1]
multi = hist_features.loc[hist_features.multi_area, "rejections"].mean()
single = hist_features.loc[~hist_features.multi_area, "rejections"].mean()
ax.bar(["Single UI area", "Multi UI area"], [single, multi], color=[ACCENT, ACCENT3])
ax.set_title("Avg. Rejections: Single vs. Multi-Area UI Tickets", color=TEXT)
ax.set_ylabel("Avg. Rejections")
ax.grid(axis="y", alpha=0.3)

# Panel 3: Current backlog risk distribution
ax = axes[1, 0]
order = ["Low", "Medium", "High", "Critical", "Blocked (missing AC)"]
counts = backlog["risk_level"].value_counts().reindex(order).fillna(0)
bar_colors = ["#3fb950", ACCENT2, "#d29922", ACCENT3, "#f85149"]
ax.bar(order, counts, color=bar_colors)
ax.set_title("Live Agent Scoring — Current Backlog Risk", color=TEXT)
ax.set_ylabel("Tickets")
ax.tick_params(axis="x", labelrotation=20)
ax.grid(axis="y", alpha=0.3)

# Panel 4: Weekly report metrics KPI panel
ax = axes[1, 1]
ax.axis("off")
kpis = [
    ("Ready for product", len(READY)),
    ("In Testing", len(IN_PROGRESS)),
    ("Rejected", len(REJECTED)),
    ("Blocked", len(BLOCKED)),
    ("Bug : Feature ratio", f"{model['bug_to_feature_ratio']}"),
    ("Marginal days / rejection", f"{model['marginal_days_per_rejection_at_avg_base']}d"),
]
ax.set_title("Weekly Report KPI Summary", color=TEXT, loc="left")
for i, (label, val) in enumerate(kpis):
    y = 0.85 - i * 0.15
    ax.text(0.02, y, label, fontsize=11, color=TEXT, transform=ax.transAxes)
    ax.text(0.75, y, str(val), fontsize=12, color=ACCENT, fontweight="bold", transform=ax.transAxes)

plt.tight_layout(rect=[0, 0, 1, 0.96])
plt.savefig("dashboard/ai_sprint_agent_dashboard.png", dpi=160)
print("\nSaved dashboard -> dashboard/ai_sprint_agent_dashboard.png")

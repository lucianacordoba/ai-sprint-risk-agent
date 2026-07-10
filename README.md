# AI Sprint Risk & Reporting Agent

A Python project that turns historical Jira delivery data into the
"knowledge base" behind three AI agents I designed and configured
(using **Atlassian Rovo + Google Gemini**) for the mobile engineering
team of a **US-based software company** (client details withheld —
this project uses a fully **synthetic dataset** that reproduces the
same statistical patterns discovered in the real analysis, without any
real tickets, sprint names, or company information).

## What this project does

Instead of a one-off analysis, this project builds the actual scoring
engine and output generators that power three always-on Jira/AI
agents:

1. **Pre-Testing Risk Scoring Agent** — scores every ticket in a new
   backlog *before* it reaches QA, estimates its testing time using an
   empirically-derived "compound delay" formula, and drafts a
   ready-to-post escalation comment in **English and Spanish** for any
   ticket flagged High/Critical risk.
2. **Weekly Executive Reporting Agent** — rolls up ticket status
   transitions (Ready for product / Rejected / In Progress / Blocked)
   into a skimmable, business-facing weekly update.
3. **Daily QA Digest Agent** — generates a personal "what to test
   today" report, grouped by priority and complexity, plus recent
   @mentions that need a response.

## Pipeline

```bash
pip install pandas numpy matplotlib
python 01_generate_data.py       # synthetic historical tickets + new backlog
python 02_build_risk_model.py    # cleans data, derives the risk model (the agent's "knowledge base")
python 03_agent_outputs.py       # scores the backlog, generates agent-style reports, renders the dashboard
```

## Why an agent, not just a report

A static analysis tells you what happened last quarter. An agent
wired into Jira can catch a high-risk ticket *before* it enters
Testing and draft the exact comment a tech lead needs to post — that
shift, from "reporting on the past" to "flagging risk in real time,"
is what I designed and configured Rovo/Gemini to do. This repo is the
Python layer that makes that possible: the statistical model that
decides what "high risk" even means, and the logic that turns a raw
score into a specific, actionable, bilingual message.

## The empirical risk model (`data/risk_model.json`)

Derived from 219 cleaned historical tickets across 9 delivery cycles:

| Finding | Result |
|---|---|
| "Sweet spot of risk" | 5-story-point tickets spend **16% longer in Testing** than 8-point tickets — they're complex enough to bounce back from QA but not large enough to get the extra peer review that larger tickets receive. |
| Compound delay formula | `Testing Days ≈ Base Testing Time × (1 + 0.75 × Rejections)` — each additional QA rejection adds ~3.4 days of rework at the average ticket size, once fix time, re-review, and re-deployment are counted. |
| Multi-area UI risk | Tickets touching multiple UI areas get rejected **59% more often** than single-area tickets, due to cross-section visual dependencies. |
| Bug load | 1.31 bugs are logged per feature ticket in these cycles — used to size QA capacity for a sprint. |

## Data cleaning (`02_build_risk_model.py`)

1. **Casing standardization** on ticket type.
2. **Duplicate removal** — a handful of tickets logged twice by a sync
   glitch.
3. **Impossible values** — negative durations treated as missing and
   imputed with the **median for that story-point tier** (not a global
   median), since typical duration is very different across tiers.
4. **Missing staging-queue time** — imputed with the **median for that
   delivery cycle**, since deployment bottlenecks tend to be specific
   to which part of the system a cycle depends on.

## Sample agent outputs (included in `data/`)

- `agent_risk_alerts.md` — 12 ready-to-post risk escalations (bilingual
  EN/ES) generated for a new 26-ticket backlog, including 2 tickets
  automatically flagged as blocked due to missing acceptance criteria.
- `weekly_executive_report.md` — a full weekly report in the exact
  structure (Ready for product / Rejected / In Progress / Blocked +
  metrics) used by the real reporting agent.
- `daily_qa_digest.md` — a daily "what to test today" digest grouped
  by hotfix priority and complexity.

## Dashboard

`dashboard/ai_sprint_agent_dashboard.png` — 4 panels: the sweet-spot-
of-risk curve by story points, rejection rate for single vs. multi-
area UI tickets, live risk distribution for the current backlog, and a
KPI summary matching the weekly report's metrics.

## Files

```
project5_ai_sprint_agent/
├── 01_generate_data.py
├── 02_build_risk_model.py
├── 03_agent_outputs.py
├── data/
│   ├── historical_tickets_raw.csv
│   ├── historical_tickets_clean.csv
│   ├── summary_by_story_points.csv
│   ├── risk_model.json
│   ├── current_backlog_raw.csv
│   ├── current_backlog_scored.csv
│   ├── agent_risk_alerts.md
│   ├── weekly_executive_report.md
│   └── daily_qa_digest.md
├── dashboard/
│   └── ai_sprint_agent_dashboard.png
├── README.md
└── PROCESS.md
```

## Confidentiality note

This project is inspired by real agent-design work I did for a private
client. All company names, product names, ticket IDs, sprint names,
and figures in this repository are **synthetic** — generated to
reproduce the same *type* of statistical pattern and agent behavior
discovered in the real project, without exposing any of the client's
actual data.

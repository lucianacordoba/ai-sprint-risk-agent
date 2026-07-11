# AI Sprint Risk & Reporting Agent

This project turns a Jira delivery history into the rule set behind three AI agents I designed and configured (Atlassian Rovo + Google Gemini) for a mobile engineering team at a US-based software company. Client details are withheld — everything here runs on a synthetic dataset that reproduces the same statistical patterns from the real analysis, without any of the real tickets, sprint names, or company information.

## The three agents

1. **Pre-Testing Risk Scoring** — scores every ticket in a new backlog before it hits QA, estimates testing time with an empirically-derived formula, and drafts a ready-to-post escalation in English and Spanish for anything High/Critical.
2. **Weekly Executive Reporting** — rolls ticket status transitions into a business-facing weekly update.
3. **Daily QA Digest** — a personal "what to test today" report, grouped by priority and complexity.

## Pipeline

```bash
pip install pandas numpy matplotlib
python 01_generate_data.py       # synthetic historical tickets + new backlog
python 02_build_risk_model.py    # cleans the data, derives the risk model
python 03_agent_outputs.py       # scores the backlog, generates the agent-style reports, builds the dashboard
```

## Why an agent instead of a report

A static analysis tells you what already happened. An agent wired into Jira can catch a risky ticket before it enters Testing and hand a tech lead the exact comment to post — that shift is what I designed Rovo/Gemini to do. This repo is the Python layer underneath it: the model that decides what "high risk" actually means, and the logic that turns a score into a specific, bilingual message.

## The risk model (`data/risk_model.json`)

From 219 cleaned tickets across 9 delivery cycles:

- 5-point tickets spend 16% longer in Testing than 8-point tickets — complex enough to bounce back from QA, not big enough to get the extra review larger tickets receive.
- `Testing Days ≈ Base Testing Time × (1 + 0.75 × Rejections)` — each rejection adds roughly 3.4 days of rework at the average ticket size, once fix time, re-review, and re-deploy are counted.
- Tickets touching multiple UI areas get rejected 59% more often than single-area tickets.
- 1.31 bugs get logged per feature ticket in these cycles.

## Cleaning (`02_build_risk_model.py`)

Casing standardized, duplicates dropped. Negative durations treated as missing and filled with the median for that story-point tier, not a global median, since typical duration varies a lot by tier. Missing staging-queue time filled with the median for that delivery cycle, since deployment bottlenecks tend to be specific to what part of the system a cycle touches.

## Sample outputs (in `data/`)

- `agent_risk_alerts.md` — 12 bilingual risk escalations for a new 26-ticket backlog, including 2 flagged as blocked on missing acceptance criteria.
- `weekly_executive_report.md` — a full weekly report in the same structure the real reporting agent uses.
- `daily_qa_digest.md` — a daily digest grouped by hotfix priority and complexity.

## Dashboard

`dashboard/ai_sprint_agent_dashboard.png`: the risk curve by story points, rejection rate for single vs. multi-area UI, live risk distribution for the current backlog, and a KPI panel.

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

This is inspired by real agent-design work for a private client. Company names, product names, ticket IDs, sprint names, and every figure here are synthetic, built to reproduce the type of pattern and agent behavior from the real project without exposing any of the client's actual data.

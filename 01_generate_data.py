"""
01_generate_data.py
--------------------
Generates two synthetic datasets simulating a mobile engineering
team's Jira history and an active backlog:

1. historical_tickets_raw.csv — 9 completed delivery cycles ("sprints"),
   ~95 feature tickets that have already been through Testing, used to
   discover the empirical risk patterns that later feed an AI agent's
   knowledge base.
2. current_backlog_raw.csv — ~26 tickets from a new, not-yet-tested
   delivery cycle ("Global Navigation Overhaul"), used later to
   demonstrate the agent scoring NEW work before it enters Testing.

Why synthetic data?
This project is based on real work I did designing a set of Jira/AI
automation agents (built with Atlassian Rovo + Gemini) for a US-based
software company's mobile team. The client's real tickets, sprint
names, and product details are confidential, so this dataset
reproduces the same statistical patterns (discovered during the real
analysis) with entirely synthetic feature names, IDs, and numbers.

Injected patterns (on purpose, to be "discovered" by 02_build_risk_model.py):
1. 5-story-point tickets take disproportionately longer in Testing than
   their size would suggest (a "sweet spot of risk": complex enough to
   bounce back from QA, not large enough to get extra scrutiny).
2. 8-point tickets test FASTER than 5-point tickets, because larger
   tickets get a mandatory extra peer review before Testing in this
   simulated team's process.
3. 13-point tickets are rare, extreme outliers (high rejections, long
   testing cycles).
4. Each QA rejection compounds testing time (the "compound delay"
   relationship recovered in 02_build_risk_model.py).
5. Tickets touching multiple UI areas ("multi_area" flag) get rejected
   more often, because of cross-section visual dependencies.
6. A handful of dirty-data issues (duplicates, missing values,
   impossible negative durations, inconsistent casing) are injected on
   purpose so the cleaning step has real work to do.
"""

import numpy as np
import pandas as pd

RNG = np.random.default_rng(2026)

# Generic, non-identifying delivery-cycle names (functional areas only)
CYCLES = [
    "Search & Filtering",
    "Account Recovery Flow",
    "Document Upload",
    "Timeline & Activity Feed",
    "Profile Fields Redesign",
    "Quick Actions Shortcuts",
    "Billing Summary View",
    "Task Dashboard",
    "Two-Factor Authentication",
]

STORY_POINTS = [1, 2, 3, 5, 8, 13]
SP_WEIGHTS = [0.09, 0.16, 0.30, 0.24, 0.15, 0.06]

N_FEATURES = 95
N_BUGS = 124

rows = []
ticket_num = 1000

for i in range(N_FEATURES):
    cycle = RNG.choice(CYCLES)
    sp = int(RNG.choice(STORY_POINTS, p=SP_WEIGHTS))

    # Tickets touching multiple UI areas are more complex & more likely
    # to be rejected — more common in the larger tickets.
    multi_area = bool(RNG.random() < (0.10 + 0.05 * STORY_POINTS.index(sp)))

    # Base testing time scales with story points, EXCEPT the 5-SP
    # "sweet spot of risk": these skip a review step in this simulated
    # workflow, so they run disproportionately longer. 8-SP tickets get
    # an extra mandatory peer review, so they're actually faster.
    base_testing = sp * 0.5
    if sp == 5:
        base_testing *= 1.9
    if sp == 8:
        base_testing *= 0.85

    # Rejections: Poisson, boosted for multi-area tickets and large tickets
    lam = 0.5 + (0.35 if multi_area else 0) + (0.4 if sp >= 13 else 0)
    rejections = int(RNG.poisson(lam=lam))
    rejections = min(rejections, 6)

    # Compound delay: total testing time compounds with each rejection
    testing_days = base_testing * (1 + 0.75 * rejections) + rejections * 1.5
    testing_days += RNG.normal(0, 0.5)
    testing_days = max(0.3, testing_days)

    dev_days = max(0.4, RNG.normal(loc=sp * 0.6, scale=0.9))

    stuck_in_staging = RNG.random() < 0.14
    staging_days = float(RNG.uniform(1.5, 5.5)) if stuck_in_staging else float(RNG.uniform(0.1, 1.0))

    ticket_num += RNG.integers(1, 4)
    rows.append({
        "ticket_id": f"TCK-{ticket_num}",
        "type": "Feature",
        "cycle": cycle,
        "story_points": sp,
        "multi_area": multi_area,
        "dev_days": round(dev_days, 2),
        "testing_days": round(testing_days, 2),
        "rejections": rejections,
        "staging_days": round(staging_days, 2),
    })

for i in range(N_BUGS):
    cycle = RNG.choice(CYCLES)
    ticket_num += RNG.integers(1, 3)
    rows.append({
        "ticket_id": f"TCK-{ticket_num}",
        "type": "Bug",
        "cycle": cycle,
        "story_points": int(RNG.choice([1, 2, 3], p=[0.5, 0.35, 0.15])),
        "multi_area": bool(RNG.random() < 0.2),
        "dev_days": round(max(0.2, RNG.normal(1.0, 0.6)), 2),
        "testing_days": round(max(0.2, RNG.normal(1.2, 0.7)), 2),
        "rejections": int(RNG.poisson(0.3)),
        "staging_days": round(max(0.1, RNG.normal(0.5, 0.4)), 2),
    })

df = pd.DataFrame(rows)

# --- Inject realistic dirty-data issues on purpose ---
dirty_idx = RNG.choice(df.index, size=5, replace=False)
df.loc[dirty_idx[:3], "testing_days"] = -1.0
df.loc[dirty_idx[3:], "dev_days"] = -0.5

missing_idx = RNG.choice(df.index, size=9, replace=False)
df.loc[missing_idx, "staging_days"] = np.nan

case_idx = RNG.choice(df.index, size=7, replace=False)
df.loc[case_idx, "type"] = df.loc[case_idx, "type"].str.lower()

dupes = df.sample(4, random_state=3)
df = pd.concat([df, dupes], ignore_index=True)
df = df.sample(frac=1, random_state=11).reset_index(drop=True)

df.to_csv("data/historical_tickets_raw.csv", index=False)
print(f"Generated {len(df)} historical ticket rows -> data/historical_tickets_raw.csv")

# ---------------------------------------------------------------
# Current backlog: a NEW delivery cycle not yet in Testing, used to
# demonstrate the agent scoring upcoming work before it ships.
# ---------------------------------------------------------------
BACKLOG_CYCLE = "Global Navigation Overhaul"
FEATURE_TITLES = [
    "Replace bottom tab bar with new IA", "Add collapsible side drawer menu",
    "Migrate role-based section visibility", "Standardize card padding app-wide",
    "Split combined settings screen in two", "Add breadcrumb trail to nested views",
    "Rework empty states for list screens", "Add swipe-to-dismiss on notifications",
    "Update deep-link routing for new nav", "Add section reordering (drag & drop)",
    "Persist last visited tab across sessions", "Add badge counters to nav icons",
    "Rework search entry point placement", "Add contextual quick actions menu",
    "Migrate legacy screen to new shell", "Add animated transitions between tabs",
    "Update accessibility labels for nav", "Add tablet/split-view layout support",
    "Rework onboarding tour for new nav", "Add offline-state banner in shell",
    "Update analytics events for new nav", "Add feature flag rollout controls",
    "Rework error boundary for shell crashes", "Add localization for new nav labels",
    "Update push-notification deep links", "Add dark-mode support for new shell",
]

backlog_rows = []
tnum = 5000
for i, title in enumerate(FEATURE_TITLES):
    sp = int(RNG.choice(STORY_POINTS, p=SP_WEIGHTS))
    multi_area = bool(RNG.random() < 0.55)  # nav overhaul touches many areas
    ac_defined = bool(RNG.random() < 0.82)  # some tickets missing acceptance criteria
    tnum += RNG.integers(1, 4)
    backlog_rows.append({
        "ticket_id": f"TCK-{tnum}",
        "title": title,
        "cycle": BACKLOG_CYCLE,
        "story_points": sp,
        "multi_area": multi_area,
        "acceptance_criteria_defined": ac_defined,
        "status": "In Development",
    })

backlog_df = pd.DataFrame(backlog_rows)
backlog_df.to_csv("data/current_backlog_raw.csv", index=False)
print(f"Generated {len(backlog_df)} backlog ticket rows -> data/current_backlog_raw.csv")

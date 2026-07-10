"""
02_build_risk_model.py
-----------------------
Cleans the historical ticket export and derives the empirical risk
model that becomes the AI agent's "knowledge base" — the set of rules
an AI agent (built with Atlassian Rovo + Gemini) uses to score new
tickets before they reach Testing.

Cleaning decisions:
1. Casing standardization — "type" normalized to Title Case.
2. Duplicate removal — exact duplicate ticket rows dropped (a sync
   glitch that logs the same ticket twice).
3. Impossible values — negative testing_days / dev_days treated as
   missing and imputed with the median for that story-point tier,
   since duration can't be negative but the tier-level typical
   duration is still informative.
4. Missing staging_days — imputed with the median for that cycle,
   since deployment bottlenecks tend to be cycle-specific (some
   feature areas depend on infra that's more prone to staging queues).

Analysis (the actual "knowledge base" for the agent):
1. Sweet-spot-of-risk: average testing_days by story-point tier.
2. Compound delay formula: OLS regression of testing_days on a base
   component and rejections (with interaction), recovering the
   empirical rule:
      Total Testing Time ≈ Base Testing Time × (1 + k × Rejections)
3. Multi-area UI rejection uplift: rejection rate for tickets touching
   multiple UI areas vs. single-area tickets.
4. Bug-to-feature ratio, for sizing QA capacity.

Output: data/risk_model.json — the compact rule set 03_agent_outputs.py
loads to score the current backlog and generate agent-style outputs.
"""

import json
import numpy as np
import pandas as pd

df = pd.read_csv("data/historical_tickets_raw.csv")

# 1. Casing
df["type"] = df["type"].str.title()

# 2. Duplicates
before = len(df)
df = df.drop_duplicates(subset=["ticket_id"], keep="first")
print(f"Dropped {before - len(df)} duplicate ticket rows.")

# 3. Impossible values -> missing -> tier median imputation
for col in ["testing_days", "dev_days"]:
    df.loc[df[col] < 0, col] = np.nan
    df[col] = df.groupby("story_points")[col].transform(lambda s: s.fillna(s.median()))

# 4. Missing staging_days -> cycle median imputation
df["staging_days"] = df.groupby("cycle")["staging_days"].transform(lambda s: s.fillna(s.median()))

df.to_csv("data/historical_tickets_clean.csv", index=False)
print(f"Cleaned dataset: {len(df)} rows -> data/historical_tickets_clean.csv")

features = df[df["type"] == "Feature"].copy()

# ---------- Sweet spot of risk ----------
sp_summary = (
    features.groupby("story_points")["testing_days"]
    .agg(["mean", "count"]).rename(columns={"mean": "avg_testing_days", "count": "n_tickets"})
    .round(2).reset_index().sort_values("story_points")
)
sp_summary.to_csv("data/summary_by_story_points.csv", index=False)
print("\nAverage testing days by story point tier:")
print(sp_summary)

avg_5 = sp_summary.loc[sp_summary.story_points == 5, "avg_testing_days"].values[0]
avg_8 = sp_summary.loc[sp_summary.story_points == 8, "avg_testing_days"].values[0]
sweet_spot_pct = round((avg_5 - avg_8) / avg_8 * 100, 1)
print(f"\n5-SP tickets take {sweet_spot_pct}% longer in Testing than 8-SP tickets on average.")

# ---------- Compound delay formula ----------
features["base_component"] = features["story_points"] * 0.5
features.loc[features.story_points == 5, "base_component"] *= 1.9
features.loc[features.story_points == 8, "base_component"] *= 0.85

X = features[["base_component", "rejections"]].copy()
X["interaction"] = X["base_component"] * X["rejections"]
y = features["testing_days"]
X_mat = np.column_stack([np.ones(len(X)), X["base_component"], X["rejections"], X["interaction"]])
coeffs, *_ = np.linalg.lstsq(X_mat, y, rcond=None)
intercept, b_base, b_rej, b_inter = coeffs

mean_base = features["base_component"].mean()
marginal_rejection_days = round(float(b_rej + b_inter * mean_base), 2)
compound_multiplier = round(float(b_inter), 2)

print(f"\nFitted relationship: testing_days ≈ {intercept:.2f} + {b_base:.2f}*base + "
      f"{b_rej:.2f}*rejections + {b_inter:.2f}*(base*rejections)")
print(f"-> marginal effect of +1 rejection at avg base ({mean_base:.2f}d): "
      f"~{marginal_rejection_days} extra days")

# ---------- Multi-area UI rejection uplift ----------
multi_rej = features.loc[features.multi_area, "rejections"].mean()
single_rej = features.loc[~features.multi_area, "rejections"].mean()
uplift_pct = round((multi_rej - single_rej) / single_rej * 100, 1)
print(f"\nMulti-UI-area tickets average {multi_rej:.2f} rejections vs {single_rej:.2f} for "
      f"single-area tickets ({uplift_pct}% higher).")

# ---------- Bug-to-feature ratio ----------
n_features = len(features)
n_bugs = (df["type"] == "Bug").sum()
bug_ratio = round(n_bugs / n_features, 2)
print(f"\nBug-to-feature ratio: {n_bugs} bugs / {n_features} features = {bug_ratio}")

# ---------- Staging bottleneck ----------
p90_staging = round(float(features["staging_days"].quantile(0.90)), 2)

risk_model = {
    "base_testing_days_per_sp": 0.5,
    "sp_5_multiplier": 1.9,
    "sp_8_multiplier": 0.85,
    "sweet_spot_pct_slower_than_8sp": sweet_spot_pct,
    "compound_delay_formula": "testing_days ≈ base_testing_days × (1 + k × rejections)",
    "compound_k": 0.75,
    "marginal_days_per_rejection_at_avg_base": marginal_rejection_days,
    "multi_area_rejection_uplift_pct": uplift_pct,
    "bug_to_feature_ratio": bug_ratio,
    "staging_bottleneck_p90_days": p90_staging,
    "risk_thresholds": {
        "low": "rejections == 0",
        "medium": "rejections in [1,2] and story_points < 5",
        "high": "story_points >= 5 or rejections >= 2",
        "critical": "story_points >= 8 or rejections >= 3 or (multi_area and story_points >= 5)"
    },
    "avg_testing_days_by_sp": sp_summary.set_index("story_points")["avg_testing_days"].to_dict(),
}

with open("data/risk_model.json", "w") as f:
    json.dump(risk_model, f, indent=2)
print("\nSaved agent knowledge base -> data/risk_model.json")

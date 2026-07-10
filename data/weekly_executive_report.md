# Weekly Sprint Update — Mobile Engineering

This week's cycle made solid progress on account-recovery and reporting features, with three items ready for release. The main risk is a bulk-archive data-loss bug that required two QA rejections to resolve, plus one item blocked on a cross-team dependency.

## Ready for product
- **TCK-6201 – Add multi-factor recovery codes**
  Impact: Lets users regain account access without support tickets.
- **TCK-6215 – Dark mode toggle now persists across sessions**
  Impact: Removes a top user-reported annoyance.
- **TCK-6230 – Export activity report to CSV**
  Impact: Unblocks a recurring request from enterprise customers.

## Rejected
- **TCK-6244 – Bulk-archive items from list view** (3 rejections)
  QA found data loss when archiving mid-sync; sent back for a fix.
- **TCK-6251 – Push notification grouping** (2 rejections)
  Group summaries showed stale counts on Android after 2 rejections.

## In Progress
- **TCK-6260 – Redesign empty-state illustrations**
  In Testing, no blockers.
- **TCK-6266 – Add inline validation to signup form**
  In Testing, verified on staging build 4.2.1.

## Blocked
- **TCK-6270 – Cross-platform recording sync**
  Blocker: Blocked on a shared component from the web team. Related: TCK-6271

## New bug tickets: 2
- TCK-6280: Nav bar renders wrong height on tablets
- TCK-6281: Export CSV drops last row when filtered

## Risks
- **Schedule:** the bulk-archive rejection (3 rounds) consumed ~40% of this week's QA capacity, per the compound-delay model.
- **Dependency:** the cross-platform sync blocker has no committed date from the web team yet.

## Metrics summary
- Completed (ready for product): 3
- In testing: 2
- Blocked: 1
- Rejected: 2
- New bugs: 2
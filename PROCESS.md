# How I Built This: AI Sprint Risk & Reporting Agent

## Where this started

A mobile engineering team kept running into the same question: why do some "small" tickets blow up the sprint, and can we see it coming? I framed it as an agent-design problem rather than a one-time report, since the goal was something that kept working sprint after sprint, not a slide that gets stale in a month.

## Mining the history first

Before configuring anything, I analyzed 8+ completed sprints — story points, rejection counts, time in each stage. An agent is only as good as the rules behind it. Configuring the agent first and hoping it figures out patterns from raw Jira access would have produced generic advice; doing the statistics first meant every rule the agent applies traces back to an actual number from the team's own history.

## The compound delay formula

The useful version of "5-point tickets are risky" isn't the label, it's the number. I fit a regression of testing time on ticket size and rejection count, with an interaction term (since a rejection doesn't add a fixed cost, it compounds on the ticket's existing complexity):

```
Testing Days ≈ Base Testing Time × (1 + k × Rejections)
```

"This ticket might get rejected" is a shrug. "A second rejection adds ~3.4 days, more than a third of this sprint's QA capacity" is something a team lead acts on immediately.

## Three agents, not one

I split this into three agents because each serves a different moment: risk scoring runs during planning, before a risky ticket costs QA time; the weekly report runs on a fixed cadence for people who don't touch Jira directly; the daily digest runs for one QA engineer's morning. A single agent trying to do all three tends to do all three poorly — splitting by who it's for and when kept each prompt focused.

## Making the output actionable

The risk-scoring agent doesn't stop at a label. Every High/Critical ticket gets a ready-to-post comment, in English and Spanish, because the real team had bilingual stakeholders and I didn't want a language gap to slow down an escalation. The point isn't to produce insight someone else has to translate into action — it's to hand over the text that triggers the action.

## Building the portfolio version

The real project used real tickets and real company data, none of which I can share. To keep this honest without exposing any of that, I rebuilt the dataset from scratch with synthetic cycles, IDs, and numbers, seeded to reproduce the same shape of findings — verified by rerunning the same regression method on the new data and checking it recovers a similar formula. I also rewrote every prompt/config description in my own words rather than reusing the real agent configuration, since that's client work product too. What I kept faithful is the architecture: three agents, event-driven scoring, bilingual escalations, and a knowledge base anchored to a regression instead of hand-picked thresholds, because that structure is the actual skill being demonstrated.

## What was actually hard here

Not the regression — resisting the urge to hand-wave the agent's rules ("tickets over 5 points are risky") and instead pinning every rule to a number the data supports. That's the difference between an agent that sounds smart and one a team trusts enough to act on.

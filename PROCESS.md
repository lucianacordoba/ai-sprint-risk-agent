# How I Built This: AI Sprint Risk & Reporting Agent

A step-by-step walkthrough of how I went from a real agent-design
project for a private client to this anonymized, portfolio-safe
version — what I did, and why each decision mattered.

## 1. The real-world starting point

I was asked to help a mobile engineering team answer a recurring
question: *"Why do some 'small' tickets blow up the sprint, and can we
see it coming?"* Rather than a one-time report, the ask was for
something that would keep working sprint after sprint — so I framed it
as an agent-design problem, not just an analysis problem.

## 2. Mining the historical data for real patterns

Before writing a single line of agent configuration, I analyzed 8+
completed sprints of ticket history — story points, rejection counts
(how many times a ticket bounced from QA back to development), and
time spent in each workflow stage. The goal was to find rules solid
enough that an AI agent could apply them automatically, not just
describe them in a slide.

**Why this order matters:** an agent is only as good as the rules
behind it. Configuring the agent first and hoping it "figures out"
the patterns from raw Jira access would have produced generic,
unreliable advice. Doing the statistical work first meant every rule
the agent applies is backed by an actual number from the team's own
history.

## 3. Turning findings into a "compound delay" formula

The single most useful pattern wasn't "5-point tickets are risky" in
the abstract — it was being able to say precisely how risky, in days.
I fit a regression of testing time on a base-size term and the number
of rejections (with an interaction term, since each rejection doesn't
just add a fixed cost — it compounds on top of the ticket's existing
complexity). That produced an empirical formula:

```
Testing Days ≈ Base Testing Time × (1 + k × Rejections)
```

**Why this matters:** "this ticket might get rejected" is a shrug. "A
second rejection on this ticket adds ~3.4 days, which is more than a
third of this sprint's QA capacity" is a number a team lead can act on
immediately — pull in another reviewer, split the ticket, or flag it
in planning.

## 4. Designing the agent around the model, not the other way around

With the model in hand, I designed three separate agents rather than
one do-everything bot, because each serves a different moment in the
workflow:

- **Pre-Testing risk scoring** — runs when a sprint is being planned,
  so risky tickets get an extra review *before* they cost QA time.
- **Weekly executive reporting** — runs on a fixed cadence, translating
  raw ticket movement into language a non-technical stakeholder can
  read in under a minute.
- **Daily QA digest** — runs for an individual QA engineer, turning
  "everything assigned to me" into "here's what to do first, and why."

**Why this matters:** a single agent trying to serve a planning
meeting, an exec update, and one person's morning triage tends to do
all three poorly. Splitting by *when* and *who* the output is for kept
each agent's prompt focused and its output format predictable.

## 5. Making the output actionable, not just informative

For the risk-scoring agent specifically, I didn't stop at a risk label.
Every High/Critical ticket gets a ready-to-post comment — pre-written,
in both English and Spanish, because the team includes bilingual
stakeholders and I didn't want a language gap to slow down an
escalation. The agent's job isn't to produce insight someone then has
to translate into action; it's to hand over the exact text that
triggers the action.

## 6. Building this portfolio version

The real project used real tickets, real product areas, and real
company data — none of which I can share. To make an honest, complete
portfolio piece without exposing any of that, I:

1. Rebuilt the dataset from scratch with **synthetic** delivery cycles,
   ticket IDs, and numbers, seeded to reproduce the *same shape* of
   findings (the 5-SP sweet spot, the compound delay relationship, the
   multi-area UI risk uplift) — verified by rerunning the same
   regression method used in the real project on entirely new data,
   and confirming it recovers a similar formula.
2. Rewrote every prompt/config description in my own words, rather
   than copying the real agent configuration, since agent prompts
   built for a client are their work product too.
3. Kept the *architecture* faithful: three agents, event-driven
   scoring, bilingual escalations, and a knowledge base explicitly
   derived from a regression rather than hand-picked thresholds —
   because that structure is the actual skill being demonstrated, and
   it doesn't depend on which company's tickets it was originally
   built for.

## Key takeaway

The hardest part of this project wasn't the regression — it was
resisting the urge to hand-wave the agent's rules ("tickets over 5
points are risky") and instead pin every rule to a number the data
actually supports. That's what makes the difference between an agent
that sounds smart and one a team actually trusts enough to act on.

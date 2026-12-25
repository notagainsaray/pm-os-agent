# Build Insights: Cortex PM Chief-of-Staff Agent

> Module 6 · ★ Deliverable 4, what I learned building it

## Friction

The critic was harder than the agent. An early version rejected a correct draft three times in a row: green was wrong, then yellow was wrong, then green was wrong again. The revision cap stopped the loop, but the human never got a usable update.

## Learning

1. **Fixed rules belong in code.** Status colour, the queue cap and "was the data pulled?" don't need judgement, so a model shouldn't decide them.
2. **Evals need checking too.** One of my checks passed a draft that reported last week's numbers as this week's. It only came to light by reading the drafts.
3. **The cheapest model can cost more.** It saved a fraction of a cent a run and never flagged the prompt injection.

## Aha moment

A critic isn't a safety guarantee. It is another model that can be wrong. Safety came from what Cortex cannot do: no posting tool, hard limits, and a human at the end.

## What you'd do differently

I'd write the evals before the prompts. The prompts came first, and I only learned what was broken when the same scenarios ran many times. I'd also move to real project data sooner, because mock data is tidier than real work.

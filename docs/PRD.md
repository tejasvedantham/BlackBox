# BlackBox | Product requirements

**Status** Draft · **First milestone** Experiment Zero · [Technical implementation plan](IMPLEMENTATION_PLAN.md)

## Product

BlackBox helps engineers modernize software when the original implementation is unavailable or poorly documented. An engineer supplies a recording of an authorized application walkthrough. BlackBox turns visible behavior into an evidence-backed specification, asks for demonstrations that resolve gaps, and generates a runnable replacement backend.

The central question is how closely the replacement behaves like the original on **transactions it has never seen**. A screen recording cannot establish the original database layout or private API contract. BlackBox labels those design choices as proposals.

## Who needs it

A migration engineer needs to know which business rules a replacement must preserve. A domain expert can demonstrate the old system but may struggle to explain every exception. Both need to see which conclusions follow from evidence and which still require review.

## Core experience

1. **Observe.** Upload a local walkthrough. Inspect detected screens, actions and changes in visible state on a timestamped timeline.
2. **Infer.** Explore a proposed data model, workflows and rules. Open a rule to see supporting examples, contradictions and unresolved cases.
3. **Investigate.** Answer targeted requests by recording additional transactions. Review what changed and why.
4. **Rebuild.** Export a FastAPI backend, SQLite migrations, synthetic fixtures, tests and a manifest linking implemented behavior to evidence.
5. **Verify.** In the controlled demo, replay unseen transactions against both systems and inspect the first divergence in each failing scenario.

For example, two recorded orders may suggest a bulk discount without establishing the exact cutoff. BlackBox should request orders immediately below, at and above the suspected cutoff. Until the evidence distinguishes the alternatives, the threshold stays unresolved.

## First release scope

**Experiment Zero** tests the reconstruction pipeline from the command line before investing in a full interface. Use a synthetic Meridian order application with customers, products, orders, inventory, discounts and tax. Start with ten hidden rules, a five-minute silent walkthrough and 40 withheld scenarios.

Compare a description alone (A), the same description plus the walkthrough (B), and those inputs plus targeted follow-up recordings (C). Each run produces a separate frozen backend. The generator never receives the reference source, hidden tests or evaluation feedback.

**Laptop demo** adds a visual workspace and synchronized comparison using the original frontend. Expand to approvals, invoices, payments, roles and reports only after the first experiment supports further investment. Processing and execution run locally except for the selected evidence and inference requests sent to the OpenAI API.

## Success criteria

| Question | Measure |
|---|---|
| Does observation help? | Compare B against A on identical unseen scenarios. |
| Does investigation help? | Compare C against B and count resolved questions, regressions and extra recording effort. |
| Is the result usable? | Start the exported backend from a clean environment, apply migrations and complete a new order. |
| Can we trust the explanation? | Trace every asserted rule to evidence or an explicit assumption. Report incorrect rules, unknowns and unsupported operations separately. |
| Can we afford to repeat it? | Report elapsed time, API usage and spend per run against the configured cap. |

Proposed pilot target: C passes at least 30 of 40 scenarios and improves on A by at least four. Publish all three results, including failures. One synthetic application establishes feasibility only.

## Boundaries

Use synthetic data for the pilot. Require explicit selection of recordings for remote processing. Keep generated code isolated and review it before reuse. Exclude production deployment, real customer data, automatic access to live systems and guarantees about invisible behavior from this release.

# BlackBox

BlackBox explores how much of an application's backend behavior can be reconstructed from a screen recording of someone using it.

## Experiment Zero

Use a synthetic order management app with hidden business rules. Compare three inputs to GPT-6.3 Astra.

1. A general description of the app.
2. A recorded walkthrough.
3. The walkthrough plus targeted follow-up observations.

Freeze each generated backend before evaluating it against the same withheld scenarios. Measure behavioral matches, incorrect inferences and unresolved rules. Keep reference code and evaluation fixtures outside the reconstruction agent's accessible workspace.

This repository currently contains the project outline only.

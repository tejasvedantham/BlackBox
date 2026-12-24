# Implementation and verification status

The local pilot is reproducible without credentials. The hosted experiment is pending explicit budget approval and live verification. Results here distinguish the independently measured local baseline from model performance.

| Phase | Implemented and checked locally | Remaining evidence |
|---|---|---|
| 0 · Protocol | A/B/C CLI runs, locked dependencies, preflight, per-run and shared budget reservations, cancellation and fake-provider checks | Run the two-second hosted probe, verify charge accounting, deletion and cancellation using the approved key |
| 1 · Reference | Pilot uses an atomic SQLite ledger and integer cents. Two fresh HTTP resets matched 40/40. A broken pricing calculation failed all eight discount checks. The silent recording includes 20 labeled checkpoints | Synthetic ERP only |
| 2 · Evidence | Typed events, original time ranges, reinspection, per-run cache and citations. On the pilot recording whole-frame OCR matched 17/20 labeled checkpoints. A later extraction with a magnified stock region matched 20/20 | Check Astra extraction and transcription independently. The improved extraction check was separate from the packaged first replay |
| 3 · Inference | Tested ambiguous, resolved and contradicted rules. Two recorded probes narrowed the offline threshold search. Specification and revision diffs are reviewable | Validate the model's proposed schema, workflow, false claims and question quality |
| 4 · Generation | Executed synthetic services inside non-root disposable containers. Tested persistence across a fresh interpreter, isolated dependencies, missing sentinel, no network route, repair loop and altered archives | Validate a newly model-generated implementation and review its mapping, migrations and assumptions |
| 5 · Evaluation | Frozen candidate scoring with fresh workers, first divergence, categories, visibility, pairwise deltas and aggregate statistics. A clean offline checkout reproduced the shipped results | Apply the PRD decision gate only to the live experiment |
| 6 · Review | Angular UI, SSE resume, cancellation, cleanup, timeline, rule citations, model view, source, ZIP export and score breakdown. Two Chromium contexts verified stock rejection, reservation and release. The negative control diverged on tax | Repeat with live artifacts |
| 7 · Extended | 15 reference views. Roles, approvals, invoices, partial payments, receipts, balances and reporting. Two fresh HTTP resets matched the 150-case seal. The extended browser script checks 43 transitions | Evaluate newly generated extended backends. A matched narration experiment needs a supplied narration track and hosted evaluation |

## Interpreting the numbers

The packaged pilot was built from the same five-minute silent walkthrough for B and C. Arm C additionally received the two requested boundary clips. The reference implementation, test cases and expected responses were absent from the model input and candidate runtime. The public task contract gives all arms the operations and field names. The offline scaffold supplies CRUD, storage and inventory behavior. Only the pricing calculation changes in the local OCR experiment.

| Pilot category | A | B | C |
|---|---:|---:|---:|
| Customer and product | 6/6 | 6/6 | 6/6 |
| Order lifecycle | 4/8 | 8/8 | 8/8 |
| Discounts | 0/8 | 4/8 | 8/8 |
| Tax | 1/6 | 6/6 | 6/6 |
| Inventory | 2/8 | 6/8 | 6/8 |
| Cross-feature exceptions | 0/4 | 1/4 | 1/4 |
| **Total** | **13/40** | **31/40** | **35/40** |

Improved pricing can turn a lifecycle or inventory scenario green because all replies in a scenario must agree. It does not imply new lifecycle logic was inferred. Two stock-edit cases, two category-exception cases and one quantity-limit case still fail. The local search grid includes the reference rates and the true cutoff among alternatives. The authors had access to the synthetic reference while building the scaffold. This is a development benchmark, not a blind study of unrelated software.

The fixed negative control passed 13/40 on each pilot arm and 0/150 on each extended arm. Every extended scenario checks a snapshot or another extended operation. The control lacks the additional ledgers, so even empty invoice and payment lists diverge. No claim of extended reconstruction accuracy is justified.

## Reproduce or audit

- Use [the demo guide](DEMO.md) for setup and replay. View the scored candidate through **Results**. Use **Evidence** and **Rules** to review visible facts separately from assumptions.
- Run `./bb python -m evaluation.verify` after sealing. This replays the golden cases against fresh test clients without putting reference code into candidate containers.
- Run `./bb python infrastructure/audit.py` to scan tracked files, verify frozen exports and check nested ZIPs for excluded material. The check compares against the configured credential in memory without displaying it.
- Run `./bb python infrastructure/pilot.py recordings/pilot.mp4 recordings/boundary-50000.mp4 recordings/boundary-100000.mp4 --repeat 3` to repeat the recorded local experiment. Each attempt starts fresh and reuses the recorded follow-up evidence. The report records every attempt and the range of observed scores.
- Keep the existing suite fixed. If it informs changes to the reconstruction algorithm, use new withheld scenarios for any claim of generalization.

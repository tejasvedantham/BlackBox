# Implementation and verification status

## Hosted Astra pilot

One paired experiment passed the pilot gate. Run `./bb replay --astra` to reproduce the scores locally. A fresh clone without credentials reproduced every score using cached dependencies and the local Docker image. The archive excludes recordings, reference code, hidden tests and credentials.

| Arm | Score | Estimated cost | Active time |
|---|---:|---:|---:|
| A · Brief only | 12/40 | $0.99 | 347 s |
| B · Silent walkthrough | 34/40 | $2.30 | 589 s |
| C · Same observations and two follow-ups | 37/40 | $5.31 | 1,135 s |

Astra recovered 20/20 labeled action and state pairs in the pilot with valid replay coordinates. B and C started with identical extracted events. C used fresh inference and generation plus sampled images from the additional basket and boundary recordings. The first clip compared customer tiers and baskets. The second tested a candidate threshold from the initial questions. The operator ended questioning after two clips. Independent video extraction variability was not measured.

C gained 25 passes over A and three over B with no regressions. All three gains were in discounts. Rule R011 initially included exactly $1,000. The final specification marks it contradicted and R042 uses a strict greater-than comparison. C passed 6/6 catalog, 8/8 lifecycle, 8/8 inventory, 8/8 discount, 6/6 tax and 1/4 exception cases. Two product category cases and a quantity limit failed. The browser comparisons for B and C matched the reference on setup, rejection, submit, cancellation and pricing. Review UI checks verified results, failure inspection, a video citation and desktop and mobile widths.

The observation prompt uses Meridian vocabulary. The finite arithmetic grid includes the correct cutoff among alternatives. This pilot measures a synthetic application with a known operation contract, not general recovery of arbitrary software. There was no independent replication of model generation. No withheld failures went back into a repair prompt.

## Extended live experiment

A clean offline checkout reproduced both extended reports exactly, including every recorded divergence. The 150-case suite includes the 40 pilot cases and 110 additional workflows. A is the same frozen service in both comparisons. Each other arm generated its own backend. The score counts complete scenarios. Partial matches earn no credit.

| Recording | A · Brief | B · Walkthrough | C · Walkthrough and follow-up | B minus A | C minus B |
|---|---:|---:|---:|---:|---:|
| Silent | 12/150 | 116/150 | 128/150 | +104 | +12 |
| Spoken introduction | 12/150 | 128/150 | 37/150 | +116 | −91 |

The silent follow-up gained twelve cases and lost none. It passed 94/105 visible, 29/36 follow-up-discoverable and 5/9 unobserved cases. It missed five review and four role scenarios among its 22 failures. The narrated follow-up gained one case and lost 92 compared with its own B. Neither evaluation reported a worker error.

**Why the scores diverged.** In 92 of the narrated C failures, the first difference was a permission error on a report request. The service allowed only managers and finance to see reports. The public contract defaults an omitted actor to sales. Meridian allowed that role. This single assumption affected whole workflows, even when earlier actions agreed. The other 18 extended failures began at submission, cancellation, payment, approval or rejection. Three pilot exceptions also failed. The original 14 browser steps all passed on the four video-derived services because the report check ran as finance. A separate post-evaluation check now switches to sales and reproduces the difference. The frozen services, benchmark cases and scores were left unchanged.

**Controls.** Both videos have the same 967.96 seconds of picture. One has a 30-second synthetic spoken introduction and silence thereafter. Preflight matched 288 sampled images and timestamps across the overview and nine scheduled event clips. Each B analyzed the overview and first clip separately. The narrated B reused the eight remaining event reads after checking for digital silence, identical images and timestamps, and the same prompts. Focused rechecks were separate. B and C shared the initial observations within each pair. Both C runs independently prioritized pricing cutoffs and tax rounding. The operator recorded eight quotes in one 24.20-second follow-up and ended questioning there. Its event log was shared between the two C runs. Rule inference and generation remained separate. Three builds required a local positional-argument fix in generated test helpers. No service logic or assertions were changed by that fix.

One run per condition cannot separate a narration effect from model variability. Shared observations also mean the arms are paired. Treat these as descriptive results on one synthetic app. No generalization or production readiness claim follows from the scores.

| Extended run | Active time | Estimated incremental cost |
|---|---:|---:|
| A, shared | 190 s | $0.60 |
| Silent B | 450 s | $4.61 |
| Silent C | 424 s | $1.76 |
| Narrated B | 361 s | $2.49 |
| Narrated C | 456 s | $1.46 |

The local ledger estimates $19.56 across the $0.04 probe, $8.60 pilot and $10.92 extended experiment. The pilot includes $0.65 for a redundant cancelled request. No reservations remain. The ledger rounds up each response and ignores discounts. The key dashboard displayed $16.05 of $20 at the final check. The dashboard reading may lag billing. All replays run offline.

## Phase checks

| Phase | Implemented and checked locally | Verification and limits |
|---|---|---|
| 0 · Protocol | A/B/C CLI runs, locked dependencies, preflight, per-run and shared budget reservations, cancellation and fake-provider checks | Probe passed. Upload deletion, usage accounting and cancellation observed |
| 1 · Reference | Pilot uses an atomic SQLite ledger and integer cents. Two fresh HTTP resets matched 40/40. A broken pricing calculation failed all eight discount checks. The silent recording includes 20 labeled checkpoints | Synthetic ERP only |
| 2 · Evidence | Typed events, original time ranges, reinspection, per-run cache and citations. On the pilot recording whole-frame OCR matched 17/20 labeled checkpoints. A later extraction with a magnified stock region matched 20/20 | Hosted pilot 20/20. Extended evidence extracted for both recordings |
| 3 · Inference | Tested ambiguous, resolved and contradicted rules. Two recorded probes narrowed the offline threshold search. Specification and revision diffs are reviewable | Reviewed pricing revision. No exhaustive rule audit |
| 4 · Generation | Executed synthetic services inside non-root disposable containers. Tested persistence across a fresh interpreter, isolated dependencies, missing sentinel, no network route, repair loop and altered archives | Three pilot and five extended live services froze. Production suitability unverified |
| 5 · Evaluation | Frozen candidate scoring with fresh workers, first divergence, categories, visibility, pairwise deltas and aggregate statistics. A clean offline checkout reproduced the shipped results | Live pilot gate passed |
| 6 · Review | Angular UI, SSE resume, cancellation, cleanup, timeline, rule citations, model view, source, ZIP export and score breakdown. Two Chromium contexts verified stock rejection, reservation and release. The negative control diverged on tax | B and C browser checks passed |
| 7 · Extended | 15 reference views. Roles, approvals, invoices, partial payments, receipts, balances and reporting. Two fresh HTTP resets matched the 150-case seal. The extended browser script checks 43 transitions | Both live comparisons scored. The added sales report check exposes a real discrepancy |

## Separate offline OCR baseline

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

## Offline verification record

- The silent pilot video is 314.92 seconds and the extended video is 967.96 seconds. Both are 1440 × 900. The two boundary clips each run for 17.12 seconds. Recordings stay in the local ignored directory.
- Three additional fresh offline batches reproduced A 13/40, B 31/40 and C 35/40 each time. The B minus A delta was 18 and C minus B was 4 in all three. This tests deterministic repeatability on the same footage.
- The final offline C comparison matched setup, insufficient-stock rejection, inventory after order submission, inventory after cancellation and the displayed pricing check. The negative control stopped on the tax mismatch as intended.
- The clean local clone used cached dependencies, the prebuilt image and no key. Both UI builds, reference resets, test suite at that revision, replay verification and export audit passed. The subsequent narration-pair test uses mocked media metadata. The main checkout passed 55 tests including credit handling, review settings and sampled narration controls.
- The installed SDK serialized upload, hosted video input, usage handling and cleanup through an in-memory HTTP transport with a dummy key. Hosted verification is reported separately above.
- The original checkout can compare reports with `./bb python -m evaluation.narration SILENT_REPORT NARRATED_REPORT`. Source recordings are needed for the video digest checks. The portable archives support scoring without the recordings.

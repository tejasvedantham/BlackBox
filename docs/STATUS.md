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

## Budget and extended experiment

The application ledger estimates $9.82 across all tests, including the $0.04 probe, $8.60 pilot and $1.18 extended work. C includes $0.65 for a redundant inference request cancelled before its output could replace the first proposal. Completed proposals are now restored directly. No reservations remain. The estimate uses standard token prices with per-request rounding and no cache discounts. Check actual billing separately. The $20 project cap remains in effect.

Both extended branches received HTTP 429 with `credit_balance_exhausted`. The run clock is suspended. The silent and narrated recordings have matching video stream digests. The narrated version adds a synthetic 30-second spoken introduction followed by silence. Offline preflight matched 288 sampled images and their timestamps across the overview and nine scheduled clips. Only the narrated side included audio. No extended live score or narration effect is available. After credit is available, resume in this checkout only, keeping the existing ledger.

```sh
./bb budget
BLACKBOX_ALLOW_LIVE=1 ./bb run --live --resume ddbb275df1dc4daa9645ed3d73a66f75
BLACKBOX_ALLOW_LIVE=1 ./bb run --live --resume 1ec9f4226d4f4c16bd8a18c0b2f9cbfb --approve-upload
```

Use `--extended --sampled` for the remaining new runs, pair C with the corresponding B source, and reuse the same A control. Compare the silent and narrated reports only after checking identical follow-up recordings. Stop at the existing cumulative cap even if the comparison is incomplete.

## Phase checks

| Phase | Implemented and checked locally | Remaining evidence |
|---|---|---|
| 0 · Protocol | A/B/C CLI runs, locked dependencies, preflight, per-run and shared budget reservations, cancellation and fake-provider checks | Probe passed. Upload deletion, usage accounting and cancellation observed |
| 1 · Reference | Pilot uses an atomic SQLite ledger and integer cents. Two fresh HTTP resets matched 40/40. A broken pricing calculation failed all eight discount checks. The silent recording includes 20 labeled checkpoints | Synthetic ERP only |
| 2 · Evidence | Typed events, original time ranges, reinspection, per-run cache and citations. On the pilot recording whole-frame OCR matched 17/20 labeled checkpoints. A later extraction with a magnified stock region matched 20/20 | Hosted pilot 20/20. Extended extraction interrupted |
| 3 · Inference | Tested ambiguous, resolved and contradicted rules. Two recorded probes narrowed the offline threshold search. Specification and revision diffs are reviewable | Reviewed pricing revision. No exhaustive rule audit |
| 4 · Generation | Executed synthetic services inside non-root disposable containers. Tested persistence across a fresh interpreter, isolated dependencies, missing sentinel, no network route, repair loop and altered archives | All three generated pilot services froze. Production suitability unverified |
| 5 · Evaluation | Frozen candidate scoring with fresh workers, first divergence, categories, visibility, pairwise deltas and aggregate statistics. A clean offline checkout reproduced the shipped results | Live pilot gate passed |
| 6 · Review | Angular UI, SSE resume, cancellation, cleanup, timeline, rule citations, model view, source, ZIP export and score breakdown. Two Chromium contexts verified stock rejection, reservation and release. The negative control diverged on tax | B and C browser checks passed |
| 7 · Extended | 15 reference views. Roles, approvals, invoices, partial payments, receipts, balances and reporting. Two fresh HTTP resets matched the 150-case seal. The extended browser script checks 43 transitions | Evaluate newly generated extended backends. The 14-step reference rehearsal passed. The matched narrated video is ready for hosted evaluation |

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
- The clean local clone used cached dependencies, the prebuilt image and no key. Both UI builds, reference resets, test suite at that revision, replay verification and export audit passed. The subsequent narration-pair test uses mocked media metadata. The main checkout passed 48 tests including credit handling, review settings and sampled narration controls.
- The installed SDK serialized upload, hosted video input, usage handling and cleanup through an in-memory HTTP transport with a dummy key. Hosted verification is reported separately above.
- A future paired run can use `./bb python -m evaluation.narration SILENT_REPORT NARRATED_REPORT`. Use the same A control for both reports and keep corresponding B and C videos visually identical. Use the same follow-up clips and model settings. This comparison remains unexecuted on real narration.

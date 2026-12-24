# Experiment Zero demo guide

## Runtime

Run from the repository root. `./bb` selects Homebrew Node 24 when available, adds the npm-installed FFmpeg and FFprobe to its subprocess path, and uses the locked uv environment. No global Node changes are required.

| Component | Loopback port |
|---|---:|
| Review app and API | 4300 |
| Meridian UI and API | 4210, 8010 |
| Optional frozen candidate UI and transport | 4400, 8400 |

Follow the [quickstart](../README.md#quickstart) for setup. Run `./bb demo` to open the scored pilot with all three services. Use `./bb demo --fresh` for the reference app and review workspace alone, or `./bb demo --extended` for the larger reference app. Use `./bb live` for new hosted investigations. The demo ignores keys and disables hosted requests. Use `--fresh` to start a separate empty reference ledger without removing existing files. Each candidate has a new temporary database when the demo starts. Never run captures or automated comparisons while the corresponding ports are occupied. The launcher checks ports before starting services and only terminates its own children.

The synthetic actors on the extended version are selectable demo roles. This is a local test harness without production authentication. Use synthetic data only.

## Live study replay

Run `./bb replay --astra` for the live pilot or `./bb replay --extended silent` and `./bb replay --extended narrated` for the two extended trials. All use local containers and frozen artifacts. After replay, launch the printed candidate with `./bb demo --fresh --candidate RUN_ID`. The launcher selects the matching reference protocol.

For a live pilot presentation show R011 and R042 in the rule history. Compare the pricing change at the recorded boundary and inspect a remaining exception in Results. For a longer demonstration replay both extended archives and run the commands below with the demo servers stopped. The first service matches all 15 checks. The second denies the final sales report. Both services passed the earlier finance report check.

```sh
./bb python infrastructure/compare.py fa4d5d3df6124af6a914464a985a5e59 --headed
./bb python infrastructure/compare.py a1eac81dfe13447daf6d0e0ec20fa7f1 --headed
```

## Five-minute OCR baseline presentation

1. Run `./bb replay` once on a fresh checkout. It restores the three archived arms, verifies their checksums and re-executes the 40-case pilot in isolated containers. Existing matching runs keep their recordings.
2. Start `./bb demo --fresh --candidate c9a110ce487c42238bfaf3f105a8214d`. Open [the investigation](http://127.0.0.1:4300/#c9a110ce487c42238bfaf3f105a8214d). Show the timeline and linked Gold tier examples in **Rules**. Open the bulk adjustment and its revision history. Explain that the candidate pricing routine was fitted inside an existing service template.
3. Use **Source** to inspect the implementation. Use **Results** to show which scenarios changed. Expand a failure to compare returned and expected fields. The archived services are intentionally frozen.
4. Open both order desks. In each, save the same Gold customer and a product priced at $240 with 12 units. Order five. Compare subtotal, discount, tax and available units. Cancel and check the restored availability. The order IDs differ by design.
5. Demonstrate a limitation. Reserve a unit, then change the stock on hand using the same product code. Compare how the systems account for the existing reservation.
6. Stop with Ctrl-C. For automated comparison use the command below. Each implementation gets a separate browser context. Comparison stops on the first difference. To see a deliberate tax mismatch use the A export shown below instead of C.

```sh
./bb python infrastructure/compare.py c9a110ce487c42238bfaf3f105a8214d --headed
./bb python infrastructure/compare.py a454c6f5dc4d42fab95fe677e06b3d28
```

## Capture and reconstruct offline

The captures use dedicated synthetic browser contexts. The default walkthrough has 20 manually specified checkpoints. The extended walkthrough has 43. Filming runs in real time. Omit `--record` for a fast functional check. Recording again replaces the corresponding local capture. Run copies and sealed exports remain separate.

```sh
./bb python -m evaluation.seal
./bb python -m evaluation.verify
./bb capture --record
./bb capture --extended --record
```

Open the review workspace, select **Local OCR**, choose B or C and use the included sample or uncheck it to select your own `recordings/pilot.mp4`. Alternatively run the following commands and note the run IDs printed on the first line of each.

```sh
./bb run --arm A --local-ocr
./bb run --arm B --local-ocr --video recordings/pilot.mp4
./bb run --arm C --local-ocr --video recordings/pilot.mp4
```

For C, read the current question under **Rules** or inspect the latest `spec-*.json` under the run directory. If prompted to test a cutoff of $500, film the response with the command below. Reuse the existing clip if present. Repeat for the next requested cutoff. Each recording shows three quotes that differ by one cent. Pass the same C identifier to resume. Substitute the actual IDs for the shell variables.

```sh
./bb python infrastructure/followup.py 500
./bb run --resume "$C" --video recordings/boundary-50000.mp4
./bb python infrastructure/followup.py 1000
./bb run --resume "$C" --video recordings/boundary-100000.mp4
./bb python -m evaluation.evidence_check "$B"
./bb python -m evaluation.score "$A" "$B" "$C"
```

`--finish` ends further questioning with current evidence. C takes up to three extra clips. Only evaluate runs with the same settings and the same initial video in B and C. Checkpoints use the recording-specific timestamps in the private marks file. The local OCR algorithm samples at two-second intervals and expects the Meridian desktop layout. It does not interpret audio or infer arbitrary workflows. Its discount cutoffs, tax rates and discount percentages come from a finite search grid.

To construct a matched video pair with an existing local narration track, run the following. It compares video stream digests after muxing. No audio is synthesized.

```sh
./bb python infrastructure/narrate.py recordings/extended.mp4 recordings/narration.wav recordings/narrated.mp4
```

## Verification and troubleshooting

```sh
./bb test -q
./bb npm run build
./bb python infrastructure/review_smoke.py
uv run --offline ruff check .
```

- The ordinary fixture is a negative control with deliberately incomplete pricing. Do not interpret fixture results as a reconstruction. Its schema also lacks the extended invoice and payment ledgers.
- The Docker image is built from `infrastructure/Dockerfile`. To rebuild it run `docker build -t blackbox-runtime:1 infrastructure`. A candidate receives only its two Python files and individual action payloads over standard input. No repository mount, API key, network or Docker socket is provided.
- Generated services and test results remain untrusted. Inspect exports before reuse and never run candidate files directly on the host. A frozen hash detects changes relative to the local manifest. It is not an independently signed attestation.
- Application state is in the ignored `reconstruction-workspace/`. The review page deletes only the selected local run and export. Shared benchmark reports, original recordings, spending ledger and the packaged replay remain. The UI and CLI are designed for one local operator. Avoid concurrent resumes of the same run.
- Run `./bb doctor` to check tool availability and credential presence. The default mode cannot make model calls. The host reads only `OPENAI_API_KEY` from its environment or the ignored root `.env.local` with environment precedence. Never put a key in a prompt, browser, candidate or Git.
- Hosted inference requires a deliberate host opt-in, an approved budget, an explicit provider selection and approval for selected video uploads. The accounting estimate uses conservative token rates, does not replace provider billing limits and holds uncertain charges after failed requests.

## Live tests within the project allowance

For the dashboard, [configure your local key](../README.md#2-run-a-new-investigation) and use `./bb live`. To use the CLI directly after an offline session, run `unset BLACKBOX_OFFLINE` first. The launcher switches apply only to their own command.

Run `./bb budget` to see how much of the $20 local ceiling remains across all batches, including outstanding reservations. This estimate rounds each request up to cents and ignores cache discounts. It can exceed the provider bill. Keep the same workspace and avoid spending this key elsewhere. A separate checkout cannot see this local ledger.

For a new live experiment set `BLACKBOX_ALLOW_LIVE=1` for that command, use `./bb run --live --budget-cents 2000 --batch application --arm A`, then use B and C with `--video examples/samples/pilot.mp4 --approve-upload`. For follow-ups use `--live --resume RUN_ID --video PATH --approve-upload`. To freeze with current evidence use `--live --resume RUN_ID --finish --approve-upload`. A resume reuses the original budget and settings.

Hosted video reserves $17.34 for each request until usage returns. For tighter budgets select `--sampled` on all three new runs. This mode sends at most 64 time-labeled stills per pass plus any audio, and can miss brief changes. It does not invoke hosted video reads. Never mix the two protocols in one score. Text requests reserve against prompt bytes plus framing and the output limit. A budget rejection can indicate another active request still holds funds. Check the ledger before resuming. Do not reset the ledger to bypass the cap.

For a paired comparison add `--paired-from B_RUN_ID` when starting C with the same recording. This copies only the screen inventory and time-linked observations from B, verifies event IDs and records their digest. C infers its own specification, requests follow-ups and builds its service independently. Follow-ups use timestamped sampling. Scoring checks the source run and event logs. Report B's extraction cost once for the pair. This tests additional evidence with fixed initial observations and cannot measure independent extraction variability.

## Extended browser comparison

Use `./bb python infrastructure/compare.py --reference-only` to rehearse the 15 visible steps against a fresh extended Meridian database. This runs no inference and produces no candidate score. For a frozen extended candidate, replace `--reference-only` with its run ID. The script reads the protocol from the frozen run, opens each desk in a separate browser context, uses each desk's own identifiers and stops at the first mismatch. Add `--headed` to watch.

After the pilot order, cancellation and price checks, a sales user submits four displays for review. Check that four are reserved, sales cannot approve, a manager can approve and finance can issue an invoice. The script pays $300, settles the displayed balance, verifies report values, then submits a second order for rejection and compares released stock. A final sales report check was added after scoring to reproduce the observed permission error. These are demonstration actions, separate from the sealed scenarios.

Before sending either extended recording, verify the exact sampled frames and timestamps locally.

```sh
./bb python -m evaluation.narration --preflight recordings/extended.mp4 recordings/narrated.mp4
```

This checks the full screen inventory pass and every scheduled event clip. It requires a matching video stream and timeline, and checks that only the narrated side contains audio input. It does not measure narration quality or run inference. Optional focused rechecks depend on what the model returns.

## Inspect the candidate inputs

With a candidate running, open [the public action schemas](http://127.0.0.1:8400/contracts). The bridge generates these from Pydantic models for the six pilot operations or eleven extended operations. They describe the public client contract. The frozen services accept JSON dictionaries and implement their own checks. The bridge forwards invalid test cases unchanged so the score includes each service’s actual rejection behavior.

## Explore a reconstructed backend

Open **Model** on a frozen run with Docker running. The first visit starts a disposable, network-disabled copy of the verified service, creates synthetic orders and inspects the resulting SQLite schema. The dashboard caches the structural results in memory by export digest and scenario set. The live demo databases, scored exports and credentials are outside the container.

- **Architecture** groups the route, generated functions and tables reached by the selected sample request. Select a function to see source lines.
- **Database ERD** reads table columns, primary keys and declared foreign keys from SQLite. Select a field for constraints or drag table headers to rearrange relationships. The fixture stores JSON in one records table.
- **Sequence** shows calls and SQL operations from a sample request in execution order. Try submit and cancel, or invoice and pay on an extended service. Select a grouped step to inspect its individual calls. Drag participant headers horizontally to adjust spacing.

Use the zoom controls, drag empty space to pan, or use arrow keys with the canvas focused. **Fit** keeps the current layout. **Reset** restores the original positions. Focus mode makes the diagram taller.

The trace captures up to 120 steps per request and groups adjacent calls. It observes Python functions in service.py and recognizes common SQL statements issued through SQLAlchemy. It can miss dynamic SQL and unexercised branches. SQLite only reports declared constraints. The inferred model remains below the diagrams. Related recording links use matching entity or operation names from that specification and are contextual evidence for the workflow, not a recording of internal calls.

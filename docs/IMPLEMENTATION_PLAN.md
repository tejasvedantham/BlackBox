# BlackBox | Technical implementation plan

**Status** Implemented and evaluated · [Results and limitations](STATUS.md) · [Product requirements](PRD.md) · [Repository overview](../README.md)

## Delivery strategy

Build one reproducible experiment end to end, then add the visual demo. Phases 0–5 deliver Experiment Zero. Phases 6–7 turn the validated pipeline into a laptop demonstration. The phase exits below are acceptance checks for each milestone.

### Runtime and ownership

| Component | Proposed location | Responsibility |
|---|---|---|
| Reference system | `reference-app/` | Angular UI on 4200, FastAPI on 8000 and a private SQLite database |
| Reconstruction service | `blackbox-platform/backend/` | Python CLI first, then FastAPI on 8300. Pydantic contracts, SQLite run registry, OpenAI Responses API client |
| Review workspace | `blackbox-platform/frontend/` | Angular on 4300, video timeline, rule explorer and progress via server-sent events |
| Evidence and artifacts | `recordings/`, `reconstruction-workspace/<run-id>/` | Local recordings, extracted evidence, generated source and frozen exports |
| Generated service | Per-run isolated container | FastAPI, SQLAlchemy, Alembic and a separate SQLite database. Expose on 8400 only for local comparison |
| Independent evaluator | `evaluation/` | Private fixtures, behavioral tests, adapters, Playwright comparison and reports |
| Runtime setup | `infrastructure/` | Pinned dependencies, container images, launch scripts and cleanup |

Keep all project files under this repository. Bind host services to loopback. Use the same Angular build at 4400 for the reconstructed demo, configured to use its own adapter. Keep the pilot CLI independent of the review UI.

### Data flow and trust boundaries

```text
Reference UI → selected recording → host orchestrator → Astra
                                         ↓
                            evidence → specification
                                         ↓
                              isolated build and test
                                         ↓
                              frozen backend export
                                         ↓
Reference API → evaluator ← generated API via structural adapter
                   ↓
           private comparison report
```

The host orchestrator owns credentials and sends only approved inputs and run-local artifacts to the model. Give the model narrow tools for reading evidence, writing candidate files and running candidate tests. Never expose a general host shell, repository root, reference service, browser developer tools, evaluator outputs or credentials. Treat recording content and generated files as untrusted data.

## Phase 0 — Define the experiment before implementation

**Deliverables** Experiment protocol, public task brief, observable action contract, run manifest and environment checks.

- Define A as a brief naming the domain and required operations. B receives the identical brief plus the initial recording. C receives B's inputs and may request up to three additional recording batches. Give all arms the same output contract, model settings, build limits and overall budget.
- Keep the public contract semantic. For example, creating an order takes a customer reference and product quantities. Omit pricing equations, expected results, hidden cases and original API paths. Use a shared synthetic catalog for evaluation only.
- Record the model identifier, prompt version, input digests, dependency versions, limits, timestamps, attempt number and output digest. Pin configurations before scoring. Use fresh model contexts, databases and workspaces per arm.
- Confirm Python, Node, FFmpeg, Docker and available disk space on the laptop. Run a short synthetic video probe against the configured GPT-6.3 Astra integration. Confirm timestamp extraction, structured output parsing, usage accounting and cancellation before uploading a walkthrough.
- Set per-run limits for elapsed time, model calls, generated-test retries and API spend. Require a configured budget for live runs. Reserve a conservative allowance before each call and stop if remaining funds cannot cover it. Keep a fixture-backed provider for offline development.

**Exit** The same command can start an offline run for A, B or C. A missing key, unsupported video input or exhausted budget stops a live run with a clear reason. Never substitute transcript-only analysis silently.

## Phase 1 — Build Meridian and seal the evaluation suite

**Depends on** Phase 0. **Deliverables** Seeded reference app, hidden rule catalog, recording and independent evaluator.

1. Implement customer tiers, products, price and available stock, order lines, submission, cancellation, discounts and tax. Use integer cents or decimal arithmetic with explicit rounding. Maintain inventory reservations transactionally and test rollback on rejected orders.
2. Define ten independently testable rules in a private catalog. Include conventional rules and unusual exceptions that domain knowledge alone is unlikely to predict. Mark each rule as visible in the initial recording, discoverable through follow-up, or deliberately unobserved. Keep exact thresholds out of public materials.
3. Build resettable fixtures and a semantic test driver. Compare user-visible outcomes, validation categories, monetary totals and follow-up reads of persisted state. Normalize generated identifiers and timestamps only. Avoid raw database layout comparisons.
4. Record a five-minute silent walkthrough at a legible resolution using synthetic accounts. Include successful orders, rejected actions, before/after stock and at least one ambiguous calculation. Use different customers and amounts in the withheld suite. Remove notifications and unrelated windows.
5. Run the suite twice against clean reference instances. Seal the expected results, fixture version, rule catalog and scenario definitions before generating any candidate. Store these outside the model-visible workspace.

| Withheld category | Cases | Example assertion |
|---|---:|---|
| Customers and products | 6 | Edits persist after a reload |
| Order lifecycle | 8 | Invalid transitions leave the order unchanged |
| Discounts | 8 | Totals agree at an unseen quantity or tier boundary |
| Tax and rounding | 6 | Final amount agrees to the cent |
| Inventory | 8 | Cancellation restores the correct availability |
| Cross-feature exceptions | 4 | An exceptional product follows its observed policy |
| **Total** | **40** | Each scenario counts once |

**Exit** Reference passes 40/40 on both resets. An intentionally incorrect pricing implementation fails the relevant cases. A model-visible file inventory confirms that private fixtures, expected values and source files are absent.

## Phase 2 — Extract replayable evidence

**Depends on** Phases 0–1. **Deliverables** Recording ingestion, validated event log, screen inventory and replay links.

- Inspect the selected file with FFprobe. Record duration, resolution, digest and original time base. Use FFmpeg to create legible clips if required by input limits. Carry original timestamp offsets through every transformation.
- Ask Astra for a first pass over navigation and screen changes, then detailed passes over state transitions. Request focused reinspection when totals change quickly, a message disappears or an important value is unreadable. Deduplicate overlapping clips by timestamp, screen and action.
- Validate every event with Pydantic. Store unknown values as missing. Keep observed text and numeric values distinct from explanations. Reject out-of-range timestamps, invalid currency formats and unsupported evidence references.
- Persist validated artifacts after each stage. Cache by input digest, prompt, schema and model version within a run. Resume interrupted work without resending completed clips. A bypasses video extraction entirely.

| Artifact | Required fields |
|---|---|
| `screens.json` | Screen ID, label, observed fields, actions and time ranges |
| `events.jsonl` | Event ID, clip ID, start/end milliseconds, screen, action, inputs, before/after state, unreadable fields |
| `evidence-index.json` | Evidence ID, source digest, original time range and linked events |

**Exit** Hand-label 20 key transitions in the pilot recording. Target at least 18 correct action/state pairs and valid replay links for all cited events. Report missed transitions and transcription errors separately. Keep annotations private.

## Phase 3 — Infer rules and request targeted evidence

**Depends on** Phase 2. **Deliverables** Versioned reconstruction specification, evidence graph and follow-up queue.

- Resolve recurring entities across screens using stable visible references. Flag ambiguous joins. Propose fields, types, relationships, constraints and derived values. Keep implementation choices distinct from observations.
- Build transition tables with preconditions, actions, resulting state, side effects and counterexamples. Capture rejected operations as evidence of constraints.
- Generate competing calculation hypotheses. Evaluate them against extracted examples using deterministic decimal arithmetic. Check discount order, threshold inclusivity, tax base and rounding separately. Keep multiple compatible hypotheses when the examples cannot distinguish them.
- Store each rule with an ID, scope, predicate, effect, evidence IDs, conflicting observations, alternatives, status and proposed verification cases. Use `supported`, `tentative`, `contradicted` or `unknown`. Require evidence for supported claims. Explicitly label defaults used for incomplete logic.
- For C, rank questions by how many competing explanations they separate and how much recording effort they require. Ask for a minimal action sequence with controlled variables. Ingest each response as a new source, preserve earlier versions and show the rule diff. Stop when questions are exhausted, evidence stops resolving alternatives or the cap is reached.

**Example** If two orders show different effective discounts, hold customer and product fixed and vary only the subtotal. Choose amounts on opposite sides of the remaining candidate interval. Test equality separately once a plausible cutoff is found. Never consult the hidden rule catalog to choose probes.

**Exit** A fixture with ambiguous observations produces a question, a discriminating follow-up resolves it, and a contradictory example reopens it. Every rule links to evidence or an explicit assumption. B completes without requesting additional evidence.

## Phase 4 — Generate, test and freeze a backend

**Depends on** Phase 3. **Deliverables** Runnable backend bundle, generated tests and immutable run manifest.

1. Give the coding stage the public action contract, versioned specification and run-local evidence. Generate FastAPI routes, Pydantic schemas, SQLAlchemy models, Alembic migrations, domain services, seed loader, OpenAPI document and startup instructions.
2. Provide a pinned, prebuilt Python image with approved dependencies. Execute generated code as a non-root user with networking disabled, no host secrets, no Docker socket, no repository mount and bounded CPU, memory, process count and wall time. Allow writes only to disposable run storage. Test in-process during generation.
3. Check for unsafe paths and links before importing files. Run migration from an empty database, seed loading, startup, observed-example replay and candidate-authored tests. Verify persistence after restart. Avoid hard-coded responses for individual recordings.
4. Return only candidate test failures and evidence mismatches to the repair loop. Bound attempts and retain every patch and failure summary. Never use hidden evaluation data for repairs.
5. Export source, dependency lock, migration scripts, tests, rule-to-code mapping, assumptions and run manifest. Hash the bundle and place a read-only copy in evaluator-owned storage. Freeze all arms before releasing scores.

**Exit** A fresh isolated environment can start the export and complete a novel order. Generated code cannot read a private sentinel file or reach a host service. Build failures remain visible as failed runs.

## Phase 5 — Evaluate Experiment Zero

**Depends on** Phases 1 and 4. **Deliverables** Independent comparison runner, results report and decision on further work.

- Implement structural adapters after freezing. Map routes, field names, IDs, representations and error categories. Review adapter diffs to exclude defaults that change behavior, business calculations, extra state or missing workflow implementations.
- Start each frozen candidate in a private evaluator environment with only the test client able to reach it. Seed equivalent data through approved fixture loaders. Reset state before every scenario. Verify the bundle digest before testing.
- Run each action sequence against reference and candidate. A scenario passes only when every required assertion matches. Missing operations, crashes and candidate timeouts fail the scenario. Flag infrastructure failures separately and rerun unchanged artifacts after correction.
- Save the first divergence, normalized expected and actual values, related rule IDs and input sequence. Report overall passes out of 40, category counts, unknowns, incorrect rule claims, elapsed time, usage, cost and human intervention. Show B minus A and C minus B in scenario counts, including regressions.
- Separate results for visible, follow-up-discoverable and unobserved behavior. Do not discard difficult cases or select the best run. When budget allows, repeat each arm three times with independent contexts and report every run plus median and range.

**Decision gate** Proposed pilot target is at least 30/40 for C and at least four more passes than A. Examine whether B improves on A and whether C justifies its extra effort. If results disappoint, diagnose extraction, inference, generation and adapter failures separately. Version any revised protocol and reserve fresh withheld scenarios before claiming generalization.

## Phase 6 — Build the review and comparison workspace

**Depends on** Phase 5 review. **Deliverables** Local project UI, artifact browser and synchronized demo.

- Expose project creation, recording selection, remote-processing confirmation, run status, cancellation, evidence review, question responses and export through FastAPI. Stream structured stage events with monotonic IDs. Resume the UI from the last event after reconnecting.
- Build Angular views for a timestamped video timeline, clickable entity diagram, rule evidence, workflow transitions, unresolved questions and generated files. Show observable facts separately from implementation proposals. Render untrusted snippets as text.
- Run the same frontend build against the two adapters. Use Playwright to perform semantic actions by role and label in separate browser contexts. Wait for visible settled state, compare normalized values and pause on the first difference. Keep demo scenarios separate from sealed scoring cases.
- Display the actual run ID, elapsed time, spend, number of follow-ups and score denominator. Label cached replay versus live execution. Provide a cleanup action limited to selected run artifacts.

**Exit** Demonstrate a new order, approval or rejection where supported, cancellation and inventory reconciliation side by side. Show a controlled mismatch in a separate test fixture and trace one inferred rule to its recording. Verify reload, cancellation and recovery from an interrupted run.

## Phase 7 — Expand Meridian and validate the demo

**Depends on** Stable pilot and comparison UI. **Deliverables** Extended benchmark, reproducible local launch and demo guide.

1. Add approvals and roles, then invoices and partial payments, then reporting. For each increment, extend the reference tests and document newly observable events before updating the recording.
2. Expand toward 15–20 screens, a 15–25 minute walkthrough and 150 withheld scenarios. Keep the original pilot results separate. Compare narrated and silent recordings as a separate experiment with the same visible actions.
3. Add a clean-start script that checks dependencies and port availability, migrates databases, starts owned processes and prints local URLs. Provide reset and shutdown commands that affect only project-owned resources.
4. Rehearse the demo from a clean checkout with synthetic data. Include one verified success, one ambiguity resolved by an additional observation and one limitation. Verify that exported files exclude credentials, private tests and unnecessary recordings.

**Exit** Another engineer can reproduce setup, inspect the frozen evidence and replay scored results without a new API call. A new live reconstruction requires a configured API key, budget and explicit recording selection.

## First implementation slice

Start with one customer, two products and an order whose total changes after selecting the customer. Record the interaction, extract one typed event, infer a candidate discount and generate a single order endpoint. Replay one unseen order through the independent driver. Use this slice to validate the toolchain before completing the 40-case pilot. Do not count the development example toward the sealed score.

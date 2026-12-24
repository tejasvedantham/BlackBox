# BlackBox

BlackBox investigates how much backend behavior can be recovered from a screen recording. Meridian is a synthetic wholesale order desk. BlackBox records what changed on screen, proposes rules, asks for more examples, then runs a candidate service against withheld transactions.

**The live Astra pilot passed its target.** A brief alone scored 12/40, a five-minute silent recording scored 34/40, and two extra recordings raised that to 37/40. All three backends were generated independently. The video arms shared the initial observations. This is one synthetic pilot. On the extended suite, the silent walkthrough rose from 116/150 to 128/150 with follow-up evidence. The narrated version fell from 128/150 to 37/150. A mistaken report permission disrupted 92 workflows. See [the experiment record](docs/STATUS.md) for controls and limitations.

## Try the frozen experiment

The development laptop uses Python 3.12 via uv, Node 24 with npm and Docker Desktop. The optional local OCR provider also needs macOS and Swift command-line tools. Start Docker before running the commands. Setup downloads locked dependencies, Chromium and the container base image on a fresh machine. Skip setup on this already provisioned checkout.

```sh
./bb setup
./bb doctor
./bb replay --astra
./bb demo --fresh --candidate 8252c8385a4d4ee094d00a689627f1f0
```

Open [BlackBox](http://127.0.0.1:4300/#8252c8385a4d4ee094d00a689627f1f0), [Meridian](http://127.0.0.1:4210) and [the candidate](http://127.0.0.1:4400). Stop with Ctrl-C in the launch terminal. The reference UI uses 4210 to avoid another app on 4200.

The replay verifies the packaged exports and scores each isolated backend again from scratch. A clean checkout displays saved event text and times. The laptop that captured the recordings can also seek through video. No API credential is needed for replay.

Look at rule R011 in the final specification. The system first assumed a discount applied at $1,000. A quote at exactly $1,000 refuted that. At $1,000.01 the discount jumped from $100 to $127. The new rule R042 uses a strict cutoff. Three exception cases remain unresolved.

## Extended demo

```sh
./bb replay --extended silent
./bb demo --fresh --candidate fa4d5d3df6124af6a914464a985a5e59
```

Use `./bb replay --extended narrated` for the second study. With the demo stopped, run `./bb python infrastructure/compare.py a1eac81dfe13447daf6d0e0ec20fa7f1 --headed` to see the reporting discrepancy in the narrated follow-up service. These commands use frozen code and make no model requests.

## Separate OCR baseline

Use `./bb replay` without the flag for the earlier Apple Vision experiment. This combines a fixed order service and a search over candidate pricing formulas.

| Offline pilot input | Matched | What changed |
|---|---:|---|
| A · Fixed order scaffold | 13/40 | No observed pricing rules |
| B · Silent walkthrough | 31/40 | Observed totals constrain candidate formulas |
| C · Two more recordings | 35/40 | Boundary tests distinguish the remaining discount cutoffs |

Inspect **Results** for the first mismatch in each scenario. The remaining failures cover stock edits, an exception for one product category and a quantity limit. The arithmetic search includes the correct rates among its candidates. These scores measure the entire scaffold plus pricing fit on one synthetic application and do not measure general backend recovery.

## Developer links

- [Demo, reproduction and troubleshooting](docs/DEMO.md)
- [Implementation status and verification limits](docs/STATUS.md)
- [Product requirements](docs/PRD.md)
- [Phased implementation plan](docs/IMPLEMENTATION_PLAN.md)

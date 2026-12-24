# BlackBox

BlackBox investigates how much backend behavior can be recovered from a screen recording. Meridian is a synthetic wholesale order desk. BlackBox records what changed on screen, proposes rules, asks for more examples, then runs a candidate service against withheld transactions.

**Current mode is offline.** The included example uses Apple Vision text recognition, a finite search over pricing formulas and a prewritten order service. Its measurements apply to that baseline. Hosted GPT-6.3 Astra inference remains unverified.

## Try the frozen experiment

The development laptop uses Python 3.12 via uv, Node 24 with npm and Docker Desktop. The optional local OCR provider also needs macOS and Swift command-line tools. Start Docker before running the commands. Setup downloads locked dependencies, Chromium and the container base image on a fresh machine. Skip setup on this already provisioned checkout.

```sh
./bb setup
./bb doctor
./bb replay
./bb demo --fresh --candidate c9a110ce487c42238bfaf3f105a8214d
```

Open [BlackBox](http://127.0.0.1:4300/#c9a110ce487c42238bfaf3f105a8214d), [Meridian](http://127.0.0.1:4210) and [the candidate](http://127.0.0.1:4400). Stop with Ctrl-C in the launch terminal. The reference UI uses 4210 to avoid another app on 4200.

The replay verifies the packaged exports and scores each isolated backend again from scratch. A clean checkout displays saved event text and times. The laptop that captured the recordings can also seek through video. No API credential is needed for replay.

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

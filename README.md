# BlackBox

BlackBox investigates how much backend behavior can be recovered from a screen recording. Meridian is a synthetic wholesale order desk. BlackBox records what changed on screen, proposes rules, asks for more examples, then runs a candidate service against withheld transactions.

[![BlackBox launch film — Add one cent. Pay $29.22 less.](docs/media/BlackBox-Cover.jpg)](https://github.com/tejasvedantham/BlackBox/raw/refs/heads/main/docs/media/BlackBox-Launch.mp4)

[Watch the one-minute demo](https://github.com/tejasvedantham/BlackBox/raw/refs/heads/main/docs/media/BlackBox-Launch.mp4) · [Download the project ZIP](https://github.com/tejasvedantham/BlackBox/archive/refs/heads/main.zip) · [Demo guide](docs/DEMO.md)

## Quickstart

| What you want to do | Command after setup | OpenAI key |
|---|---|---|
| Explore the saved investigation and compare two working apps | [`./bb demo`](#1-try-the-free-demo) | None |
| Generate a new Meridian backend from a recording | [`./bb live`](#2-run-a-new-investigation) | Your own key with model access |

BlackBox currently works with Meridian’s predefined actions and shared frontend. The sample videos show synthetic orders. Use synthetic data only.

### Install once

Install [Git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/), [Node.js 24 with npm](https://nodejs.org/) and [Docker Desktop](https://www.docker.com/products/docker-desktop/). Start Docker and wait for it to be ready. Use a Bash-compatible terminal. This setup was tested on macOS with Python 3.12. Only the separate Apple Vision experiment needs Swift.

```sh
git clone https://github.com/tejasvedantham/BlackBox.git
cd BlackBox
./bb setup
```

Using the [ZIP](https://github.com/tejasvedantham/BlackBox/archive/refs/heads/main.zip)? Extract it, open a terminal in `BlackBox-main`, then run `chmod +x bb` and `./bb setup`. Setup downloads the dependencies, Chromium and a Docker image. Run `./bb doctor` if a prerequisite is missing.

### 1. Try the free demo

```sh
./bb demo
```

The first launch restores the saved Astra investigation and scores three backends in Docker. Allow a few minutes. Later launches reuse the scores. No credentials or model requests are involved. Wait for **Open BlackBox** in the terminal, then open these links.

| App | Try this |
|---|---|
| [BlackBox](http://127.0.0.1:4300) | In **Rules**, follow the evidence for R011 and R042. Open **Model** to explore the architecture, database and request flow. |
| [Original Meridian](http://127.0.0.1:4210) | Create a Gold quote at $1,000.00, then add one cent. |
| [Reconstructed Meridian](http://127.0.0.1:4400) | Repeat the quote and compare totals. Check **Results** in BlackBox for the three remaining failures. |

**Reproduce the one-cent surprise** in both Meridian tabs.

1. Under **Customers**, save `OAK` / Oak Trading with the **Gold** tier.
2. Under **Inventory**, save two items, `P1` / One at `1000.00` and `P2` / Two at `1000.01`. Use category `Supply` and stock `10` for both.
3. Click **+ New order**, choose Oak Trading and set One’s quantity to 1. The total is **$974.25**. Set One back to 0 and Two to 1. The total falls to **$945.03** because the extra cent unlocks a larger discount.

Stop with **Ctrl+C** before switching modes. To explicitly recompute the pilot scores, run `./bb replay --astra`.

### 2. Run a new investigation

Live runs can incur OpenAI charges. Create an [OpenAI API key](https://platform.openai.com/api-keys) with access to `gpt-6.3-astra`. From the repository root, create your local file once.

```sh
cp -n .env.example .env.local
```

Open `.env.local` in a text editor, fill in the blank value and save.

```dotenv
OPENAI_API_KEY=replace_with_your_own_key
```

Keep the key in the ignored `.env.local` file. An existing `OPENAI_API_KEY` environment variable takes precedence. The launcher reads only that variable from the file.

```sh
./bb live
```

1. Open [BlackBox](http://127.0.0.1:4300) and select **API settings** in the sidebar. Check the key status and remaining local allowance. **Check model access** makes a model metadata request only when clicked. It cannot confirm billing credit or guarantee that inference will succeed.
2. Choose **New experiment → B · Observation** and select **GPT-6.3 Astra** as the provider. Keep **Pilot**, **Sampled frames and audio** and **Use the included Meridian pilot recording** selected. No file picker is needed.
3. Enter your maximum spend in **US cents**. Review the upload consent, then click **Start run** to send the approved synthetic inputs to OpenAI. The local $20 ceiling covers all runs in this workspace, including pending reservations. It is separate from provider billing. An insufficient allowance can stop a run before a request.
4. When the backend is frozen, explore **Source** and **Model** or download the export. To run it alongside Meridian, copy the full run ID from the URL after `#`, stop the server and run `./bb demo --fresh --candidate RUN_ID` with that ID.

For an interactive investigation choose **C**. If a follow-up question matches, supply the [basket study](examples/samples/basket-study.mp4) or [one-cent boundary test](examples/samples/boundary-100000.mp4). The [initial walkthrough](examples/samples/pilot.mp4) is also included. Fresh runs can ask different questions. You can finish with the available evidence.

See the [demo guide](docs/DEMO.md) for the command-line workflow, matched comparisons, recording your own walkthrough and troubleshooting.

## Pilot results

**The live Astra pilot passed its target.** A brief alone scored 12/40, a five-minute silent recording scored 34/40, and two extra recordings raised that to 37/40. All three backends were generated independently. The video arms shared the initial observations. This is one synthetic pilot. On the extended suite, the silent walkthrough rose from 116/150 to 128/150 with follow-up evidence. The narrated version fell from 128/150 to 37/150. A mistaken report permission disrupted 92 workflows. See [the experiment record](docs/STATUS.md) for controls and limitations.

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

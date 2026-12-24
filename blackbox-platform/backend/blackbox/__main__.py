import argparse
import json
from pathlib import Path

from .pipeline import pipeline, probe, resume
from .protocol import Limits, Run, doctor

p = argparse.ArgumentParser()
p.add_argument("command", choices=["doctor", "init", "run", "probe", "budget"])
p.add_argument("--arm", choices=list("ABC"), default="B")
p.add_argument("--live", action="store_true")
p.add_argument("--local-ocr", action="store_true")
p.add_argument("--approve-upload", action="store_true")
p.add_argument("--budget-cents", type=int, default=0)
p.add_argument("--video", type=Path, action="append", default=[])
p.add_argument("--resume")
p.add_argument(
    "--followup-from",
    help="Use observations from an identical first follow-up clip in another C run",
)
p.add_argument("--batch")
p.add_argument(
    "--silent-control", help="Pair only identical, silent event clips with an extended B control"
)
p.add_argument("--paired-from", help="Hold initial observations fixed using the specified B run")
p.add_argument(
    "--sampled",
    action="store_true",
    help="Use bounded timestamped frames and any audio instead of hosted video reads",
)
p.add_argument("--extended", action="store_true")
p.add_argument("--finish", action="store_true")
args = p.parse_args()
if args.command == "budget":
    from .budget import summary
    from .protocol import WORK

    print(json.dumps(summary(WORK), indent=2))
    exit()
if args.command == "doctor":
    print(json.dumps(doctor(), indent=2))
    exit()
if args.command == "probe" and not args.live:
    p.error("Probe requires --live")
if args.live and args.local_ocr:
    p.error("Choose one provider")
if args.live and (args.video or args.command == "probe") and not args.approve_upload:
    p.error("Confirm remote upload with --approve-upload")
run = (
    resume(args.resume)
    if args.resume
    else Run(args.arm, args.live, Limits(cents=args.budget_cents))
)
if args.followup_from:
    if not (
        args.live
        and args.resume
        and run.meta.get("extended")
        and run.meta["arm"] == "C"
        and run.meta["state"] == "awaiting-evidence"
        and run.meta["revision"] == 0
        and len(args.video) == 1
    ):
        p.error("Pair only the first follow-up of a waiting extended C run")
    run.meta["followup_from"] = args.followup_from
if args.silent_control:
    if not (
        args.live
        and args.extended
        and args.sampled
        and args.arm == "B"
        and args.command == "run"
        and not args.resume
    ):
        p.error("Use a new sampled extended B run for narration")
    run.meta.update(silent_control=args.silent_control)
    run.stage("silent-control-selected")
if args.paired_from:
    if not args.live or args.command != "run" or args.arm != "C" or args.resume:
        p.error("Pair only a new live C run")
    run.meta.update(paired_from=args.paired_from)
    run.stage("pair-selected")
if args.sampled:
    if not args.live or args.command != "run" or args.resume:
        p.error("Select sampled mode on a new live run only")
if args.local_ocr and not args.resume:
    run.meta.update(provider="local", model="Vision + arithmetic grid")
    run.stage("offline")
if args.live != (run.meta["provider"] == "live"):
    p.error("Provider changed")
if not args.resume:
    run.configure_experiment(sampled=args.sampled, extended=args.extended)
if args.batch and not args.resume:
    run.meta["batch"] = args.batch
    run.stage("budget-set")
print(run.id, flush=True)
if args.command == "run":
    import shutil

    from .evidence import media

    sources = sorted(run.path.glob("source-*"))
    for path in args.video:
        info = media(path)
        if info["digest"] in [media(s)["digest"] for s in sources]:
            continue
        dest = run.path / f"source-{len(sources)}{path.suffix.lower()}"
        shutil.copyfile(path, dest)
        sources.append(dest)
    if args.live and sources and not args.approve_upload:
        p.error("Approve existing recordings")
    pipeline(run, sources, args.finish)
if args.command == "probe":
    probe(run)
print(run.meta["state"])

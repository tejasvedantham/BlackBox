"""Reproduce the shipped offline pilot. Never run the exported code on the host."""

import io
import json
import zipfile
from pathlib import Path

from blackbox.protocol import ROOT, WORK, digest, save

from infrastructure.replay import verify

EXPECTED = "3a6665c2271cf947f562cc61c62c58d900019cfca72d095bf6b71c5b533f6c64"


def restore(root=WORK, path=ROOT / "examples/pilot-replay.zip", expected=EXPECTED):
    if digest(path.read_bytes()) != expected:
        raise ValueError("Unexpected example checksum")
    verify(path)
    target = root / "private" / "exports"
    target.mkdir(exist_ok=True, parents=True)
    ids = []
    with zipfile.ZipFile(path) as replay:
        summary = json.loads(replay.read("summary.json"))
        # B and C share the initial recording. The shipped archives store
        # follow-ups in capture order, but the initial clip may sort after them.
        initial = {
            Path(n).stem for n in replay.namelist() if n.startswith("B/") and n.endswith(".jsonl")
        }
        for arm in "ABC":
            info = summary["arms"][arm]
            uid = info["id"]
            ids.append(uid)
            folder = root / uid
            if folder.exists():
                if (
                    json.loads((folder / "manifest.json").read_text()).get("output_digest")
                    != info["digest"]
                ):
                    raise ValueError("Run conflict")
                continue
            folder.mkdir(mode=0o700)
            blob = replay.read(arm + "/backend.zip")
            with zipfile.ZipFile(io.BytesIO(blob)) as backend:
                meta = json.loads(backend.read("manifest.json"))
            stored = target / (uid + ".zip")
            with stored.open("xb") as f:
                f.write(blob)
            stored.chmod(0o400)
            events = []
            source = 0
            for name in sorted(replay.namelist(), key=lambda n: Path(n).stem not in initial):
                if not name.startswith(arm + "/"):
                    continue
                if name.endswith(".jsonl"):
                    clip = Path(name).stem
                    if len(clip) != 64 or any(c not in "0123456789abcdef" for c in clip):
                        raise ValueError("Invalid clip digest")
                    (folder / clip).mkdir()
                    (folder / clip / "events.jsonl").write_bytes(replay.read(name))
                    events.extend(
                        {**json.loads(line), "source": source}
                        for line in replay.read(name).splitlines()
                    )
                    source += 1
                elif name.endswith(".json"):
                    save(folder / Path(name).name, json.loads(replay.read(name)))
            # Only attach recordings that match the archived evidence exactly.
            # The review API reads events directly from the clip folders in this case.
            samples = [
                ROOT / "examples/samples" / name
                for name in ("pilot.mp4", "basket-study.mp4", "boundary-100000.mp4")
            ][:source]
            if (
                expected == ASTRA
                and source
                and all(
                    p.is_file() and (folder / digest(p.read_bytes()) / "events.jsonl").exists()
                    for p in samples
                )
            ):
                for index, sample in enumerate(samples):
                    (folder / f"source-{index}.mp4").write_bytes(sample.read_bytes())
            else:
                save(folder / "fixture-events.json", events)
            meta.update(
                state="frozen",
                title=f"{'Extended' if meta.get('extended') else 'Pilot'} {arm} · replay",
                replay=True,
                output_digest=info["digest"],
            )
            save(folder / "manifest.json", meta)
            import sqlite3

            with sqlite3.connect(root / "registry.sqlite") as db:
                db.execute(
                    "CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY,run TEXT,t REAL,state TEXT,detail TEXT)"
                )
                db.execute(
                    "INSERT INTO events(run,t,state,detail) VALUES (?,?,?,?)",
                    (uid, meta["updated"], "replay", "frozen synthetic example"),
                )
    return ids


ASTRA = "134140b4fc15999927d7548839c6e31d9bcbbf7f5a455af5c5f821c6fd0d1fdc"


EXTENDED = {
    "silent": "bbac9a32a2cd5a97d9d9f317027da247e33c12aa680278fb940edc96cf824a0b",
    "narrated": "e700ea97776278b7b2e74083d86f294039eb5dc1290faccf22bef13b29036e0c",
}


if __name__ == "__main__":
    import argparse

    from evaluation.score import evaluate
    from evaluation.seal import seal

    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--astra", action="store_true")
    group.add_argument("--extended", choices=EXTENDED)
    group.add_argument("--archive", type=Path, help="Synthetic replay archive with a known digest")
    parser.add_argument("--sha256")
    args = parser.parse_args()
    if bool(args.archive) != bool(args.sha256):
        parser.error("Use --archive together with --sha256")
    path = args.archive or ROOT / "examples" / (
        "astra-pilot.zip" if args.astra else "pilot-replay.zip"
    )
    expected = args.sha256 or (ASTRA if args.astra else EXPECTED)
    if args.extended:
        path = ROOT / "examples" / f"astra-{args.extended}.zip"
        expected = EXTENDED[args.extended]
    ids = restore(path=path, expected=expected)
    with zipfile.ZipFile(path) as archive:
        extended = json.loads(archive.read("summary.json"))["total"] == 150
    seal(WORK / "private" / ("extended-v1.json" if extended else "pilot-v1.json"), extended)
    report = evaluate(ids)
    with zipfile.ZipFile(path) as archive:
        counts = json.loads(archive.read("summary.json"))["arms"]
    for k, v in report["arms"].items():
        if v["passed"] != counts[k]["passed"]:
            raise RuntimeError(f"Scoring drift in {k}")
    print("Replay verified. Use ./bb demo --candidate", ids[-1])

"""Mac-only deterministic baseline. Reads pixels, never the reference or walkthrough script."""

import json
import re
import subprocess
import tempfile
from decimal import Decimal
from pathlib import Path

from .build import Bundle, fixture
from .evidence import Event, Events, media, persist
from .inference import Entity, Question, Rule, Spec, Transition, compare
from .protocol import ROOT, save


def parse(items, start, end):
    texts = [i["text"] for i in items]
    screen = next(
        (i["text"] for i in items if 0.15 < i["x"] < 0.39 and 0.12 < i["y"] < 0.18), "Workspace"
    )
    action = "Inspect " + screen
    after = {"visible": " | ".join(texts)}
    inputs = {}
    for label in ("subtotal", "discount", "tax", "total"):
        for item in items:
            if item["text"].lower() != label:
                continue
            amounts = [
                i["text"]
                for i in items
                if i["x"] > item["x"]
                and abs(i["y"] - item["y"]) < 0.016
                and re.fullmatch(r"\$[0-9,]+\.\d\d", i["text"])
            ]
            if len(amounts) == 1:
                after[label] = int(Decimal(amounts[0][1:].replace(",", "")) * 100)
    tier = next(
        (t for t in ("Standard", "Gold", "Silver") if any(x.endswith(t) for x in texts)), None
    )
    if tier and "subtotal" in after:
        inputs["tier"] = tier
        action = "Quote " + tier
        if (
            all(k in after for k in ["discount", "tax", "total"])
            and after["total"] != after["subtotal"] - after["discount"] + after["tax"]
        ):
            raise ValueError("Unbalanced OCR quote")
    for x in texts:
        if x.lower().startswith(
            (
                "saved ",
                "insufficient stock",
                "order confirmed",
                "order cancelled",
                "review requested",
            )
        ):
            action = x
    return Event(
        screen=screen,
        action=action,
        inputs=inputs,
        before={},
        after=after,
        unreadable=[],
        start_ms=start,
        end_ms=end,
    )


def inventory_counts(exe, frame):
    """Magnify the stock columns to recover small single-character quantities."""
    crop = frame.parent / "stock.png"
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(frame),
            "-vf",
            "crop=iw*0.31:ih*0.39:iw*0.65:ih*0.29,scale=iw*4:ih*4",
            str(crop),
        ],
        timeout=20,
        check=True,
    )
    items = json.loads(subprocess.check_output([str(exe), str(crop)], timeout=60))
    header = next((item for item in items if item["text"].lower() == "available"), None)
    if not header:
        return {}
    counts = sorted(
        (item["y"], int(item["text"]))
        for item in items
        if item["y"] > header["y"]
        and abs(item["x"] - header["x"]) < 0.17
        and item["text"].isascii()
        and item["text"].isdigit()
    )
    return {f"available-{i}": n for i, (_, n) in enumerate(counts)}


def observe(run, path):
    info = media(path)
    cache = run.path / (info["digest"] + ".v2.ocr.json")
    if cache.exists():
        return Events.model_validate_json(cache.read_text()).events
    exe = ROOT / ".venv" / "ocr"
    src = ROOT / "infrastructure/ocr.swift"
    if not exe.exists() or exe.stat().st_mtime < src.stat().st_mtime:
        subprocess.run(["swiftc", str(src), "-o", str(exe)], timeout=240, check=True)
    duration = info["duration"]
    with tempfile.TemporaryDirectory(dir=run.path) as tmp:
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-protocol_whitelist",
                "file",
                "-i",
                str(path),
                "-vf",
                "fps=1/2",
                "-frames:v",
                "650",
                tmp + "/%04d.png",
            ],
            timeout=240,
            check=True,
        )
        frames = sorted(Path(tmp).glob("*.png"))
        if duration > 1300000:
            raise ValueError("Select a clip under 21 minutes")
        # Ignore negligible compression variation by comparing only OCR text.
        previous = None
        events = []
        for offset in range(0, len(frames), 24):
            run.check()
            raw = subprocess.check_output(
                [str(exe), *frames[offset : offset + 24]], timeout=180, text=True
            )
            for idx, line in enumerate(raw.splitlines(), offset):
                items = json.loads(line)
                if not items:
                    continue
                start = idx * 2000
                if start >= duration:
                    break
                end = min(duration, start + 2000)
                try:
                    e = parse(items, start, end)
                except ValueError:
                    continue
                fingerprint = re.sub(r"[^a-z0-9]", "", e.after["visible"].lower())
                if e.action == "Inspect Inventory":
                    counts = inventory_counts(exe, frames[idx])
                    e.after.update(counts)
                    if not counts:
                        e.unreadable.append("available")
                    fingerprint += str(counts)
                if fingerprint == previous:
                    events[-1].end_ms = end
                    continue
                if events:
                    e.before = events[-1].after
                events.append(e)
                previous = fingerprint
    save(cache, Events(events=events).model_dump())
    return events


class Local:
    def __init__(self, run):
        self.run = run
        self.rows = []
        self.rates = {}
        self.tax = 0
        self.extra = 0
        self.cutoff = 0
        self.inclusive = False
        self.seq = True
        self.post = True

    def __call__(self, cls, prompt, path=None):
        if cls is Spec:
            return self.specification(self.rows)
        if cls is Bundle:
            return self.bundle()
        raise ValueError("Unknown output")

    def extract(self, path):
        info = media(path)
        key = info["digest"]
        self.run.meta["inputs"][key] = info
        self.run.stage("local-ocr")
        folder = self.run.path / key
        folder.mkdir(exist_ok=True)
        events = observe(self.run, path)
        save(
            folder / "screens.json",
            [
                dict(
                    id=f"S{i}",
                    label=e.screen,
                    fields=list(e.after),
                    actions=[e.action],
                    start_ms=e.start_ms,
                    end_ms=e.end_ms,
                )
                for i, e in enumerate(events)
            ],
        )
        rows = persist(folder, key, [dict(**e.model_dump(), clip_id=key[:12]) for e in events])
        self.rows.extend(rows)
        return rows

    def specification(self, rows):
        checks = compare(rows)
        rules = []
        questions = []
        for tier, check in sorted(checks.items()):
            ids = check["evidence"]
            options = check["possible"]
            if not options:
                rules.append(
                    Rule(
                        id=tier,
                        scope="Quote",
                        predicate=tier,
                        effect="No matching arithmetic",
                        evidence=ids,
                        conflicts=ids,
                        alternatives=[],
                        status="contradicted",
                        assumption="",
                        verify=["Recheck totals"],
                    )
                )
                continue
            # Prefer the simplest rate among candidates that reproduce all observations.
            example = check["examples"][0]
            self.rates[tier] = max(options["tier_bp"])
            self.tax = example["tax_bp"]
            if example["extra_bp"] and len(options["extra_bp"]) == 1:
                self.extra = example["extra_bp"]
                self.cutoff = options["cutoff_cents"][0]
                self.inclusive = options["inclusive"][0]
                self.seq = example["sequential"]
            if len(options["tax_after"]) == 1:
                self.post = example["tax_after"]
            rules.append(
                Rule(
                    id=tier,
                    scope="Quote",
                    predicate=tier,
                    effect=f"Base discount {self.rates[tier] / 100:g}%",
                    evidence=ids,
                    conflicts=[],
                    alternatives=[str(options)],
                    status="supported" if len(options["tier_bp"]) == 1 else "tentative",
                    assumption="Finite basis-point grid",
                    verify=["Compare another subtotal"],
                )
            )
        refs = [i for x in checks.values() for i in x["evidence"]]
        if self.extra:
            relevant = [v for v in checks.values() if v["possible"].get("extra_bp") == [self.extra]]
            ambiguous = any(
                len(v["possible"]["cutoff_cents"]) > 1 or len(v["possible"]["inclusive"]) > 1
                for v in relevant
            )
            rules.append(
                Rule(
                    id="bulk",
                    scope="Quote",
                    predicate=f"Subtotal {'≥' if self.inclusive else '>'} {self.cutoff / 100:.2f}",
                    effect=f"Additional {self.extra / 100:g}%",
                    evidence=[i for v in relevant for i in v["evidence"]],
                    conflicts=[],
                    alternatives=[str(v["possible"]) for v in relevant],
                    status="tentative" if ambiguous else "supported",
                    assumption="Grid search only",
                    verify=["Probe cutoff"],
                )
            )
            if ambiguous:
                questions.append(
                    Question(
                        rule="bulk",
                        instructions=f"Keep the same Gold customer. Quote {(self.cutoff - 1) / 100:.2f}, {self.cutoff / 100:.2f}, {(self.cutoff + 1) / 100:.2f}.",
                        effort=3,
                        separates=3,
                    )
                )
        rules.append(
            Rule(
                id="tax",
                scope="Quote",
                predicate="Sale",
                effect=f"{self.tax / 100:g}% tax",
                evidence=refs,
                conflicts=[],
                alternatives=[],
                status="tentative" if refs else "unknown",
                assumption="Grid fit with half-up rounding or zero when missing",
                verify=["Try another price"],
            )
        )
        return Spec(
            entities=[
                Entity(
                    name=n,
                    fields={"id": "string"},
                    relationships=rel,
                    ambiguous_joins=[],
                    evidence=[],
                )
                for n, rel in [("Customer", ["Order"]), ("Order", ["Product"]), ("Product", [])]
            ],
            rules=rules,
            questions=questions,
            transitions=[
                Transition(
                    entity="Order",
                    action="Cancel",
                    preconditions=["Confirmed"],
                    outcome="Cancelled",
                    effects=["Release reservation (scaffold assumption)"],
                    counterexamples=[],
                    evidence=[],
                )
            ],
        )

    def bundle(self):
        files = fixture()
        code = files["service.py"]
        base = "subtotal-discount" if self.seq else "subtotal"
        taxbase = "subtotal-discount" if self.post else "subtotal"
        policy = f"""rate={self.rates!r}.get(customer['tier'],0)
        discount=(subtotal*rate+5000)//10000
        if subtotal {">=" if self.inclusive else ">"} {self.cutoff}:
            discount+=(({base})*{self.extra}+5000)//10000
        tax=(({taxbase})*{self.tax}+5000)//10000"""
        needle = "discount = 0\n        tax = 0"
        if needle not in code:
            raise ValueError("Fixture template changed")
        return Bundle(
            service=code.replace(needle, policy),
            tests=files["test_service.py"],
            mapping={
                k: "dispatch" for k in [*self.rates, "tax"] + (["bulk"] if self.extra else [])
            },
        )

"""Local integrity checks. Do not output source or credential contents."""

import io
import json
import subprocess
import zipfile

from blackbox.build import frozen
from blackbox.credentials import key
from blackbox.protocol import ROOT, WORK


def inspect_archive(z, secret):
    for path in z.namelist():
        if any(
            item in path.lower()
            for item in (
                "..",
                ".env",
                "private/",
                "evaluation/",
                "reference-app/",
                "pilot-v1.json",
                "extended-v1.json",
                ".mp4",
                ".webm",
                ".mov",
            )
        ):
            raise ValueError("Unexpected export member")
        payload = z.read(path)
        if secret and secret in payload:
            raise ValueError("Unexpected credential in archive")
        if path.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(payload)) as child:
                inspect_archive(child, secret)


def audit():
    secret = key().encode()
    files = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
    for name in filter(bool, files):
        if name == ".env.example":
            if [
                line for line in (ROOT / name).read_text().splitlines() if not line.startswith("#")
            ] != ["OPENAI_API_KEY="]:
                raise RuntimeError("The credential template must be empty")
            continue
        if name.startswith((".env", "recordings/", "reconstruction-workspace/")):
            raise RuntimeError("Private file tracked")
        if secret and secret in (ROOT / name).read_bytes():
            raise RuntimeError("Unexpected credential in source")
    count = 0
    for path in WORK.glob("*/manifest.json"):
        m = json.loads(path.read_text())
        if m["state"] != "frozen":
            continue
        frozen(WORK, m["id"])
        with zipfile.ZipFile(WORK / "private" / "exports" / (m["id"] + ".zip")) as z:
            inspect_archive(z, secret)
        count += 1
    for archive in (ROOT / "examples").glob("*.zip"):
        with zipfile.ZipFile(archive) as z:
            inspect_archive(z, secret)
    print(count, "frozen exports, packaged replay and tracked paths verified")


if __name__ == "__main__":
    audit()

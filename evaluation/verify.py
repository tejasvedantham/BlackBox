"""Check both sealed oracles against fresh HTTP sessions without loading candidate code."""

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from blackbox.protocol import WORK, digest
from fastapi.testclient import TestClient
from meridian import create_app

from .score import EXTENDED_DIGEST, PILOT_DIGEST
from .seal import trace


def verify(extended):
    name = "extended" if extended else "pilot"
    path = WORK / "private" / f"{name}-v1.json"
    if digest(path.read_bytes()) != (EXTENDED_DIGEST if extended else PILOT_DIGEST):
        raise ValueError("Unexpected seal")
    suite = json.loads(path.read_text())
    with tempfile.TemporaryDirectory(dir=WORK) as temp:
        for i in range(2):
            for case in suite["cases"]:
                with patch.dict(
                    os.environ,
                    MERIDIAN_DB=str(Path(temp) / f"{i}-{case['id']}.sqlite"),
                    MERIDIAN_EXTENDED=str(int(extended)),
                ):
                    with TestClient(create_app()) as client:

                        def call(op, client=client, **data):
                            result = client.post("/action/" + op, json=data)
                            result.raise_for_status()
                            return result.json()

                        if trace(call, case["steps"]) != suite["expected"][case["id"]]:
                            raise RuntimeError(f"Reference drift in {case['id']}")
            print(name, "reset", i + 1, "matched", len(suite["cases"]), flush=True)


if __name__ == "__main__":
    verify(False)
    verify(True)

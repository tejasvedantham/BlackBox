"""Runs entirely inside a disposable networkless container. Read one request at a time."""

import json
import os
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

files = json.loads(sys.stdin.readline())
for name, text in files.items():
    Path(name).write_text(text)
if sys.argv[1] == "test":
    subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_service.py"],
        env={**os.environ, "DB_NAME": "test.db"},
        check=True,
    )
    print("TESTS_OK", flush=True)
else:
    from service import app

    with TestClient(app) as client:
        for line in sys.stdin:
            op, data = json.loads(line)
            if op == "__restart":
                script = "from service import app; from fastapi.testclient import TestClient; import json; print(json.dumps(TestClient(app).post('/action/snapshot',json={}).json()))"
                print(
                    subprocess.check_output(
                        [sys.executable, "-Wignore", "-c", script], text=True, timeout=10
                    ).strip(),
                    flush=True,
                )
                continue
            try:
                result = (
                    app.openapi()
                    if op == "__schema"
                    else client.post("/action/" + op, json=data).json()
                )
            except Exception as ex:
                result = {"error": "exception", "type": type(ex).__name__}
            print(json.dumps(result), flush=True)

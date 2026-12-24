"""Read only the selected provider credential, never export it to subprocesses."""

import os
from pathlib import Path

LOCAL = Path(__file__).resolve().parents[3] / ".env.local"


def key(path=None):
    if path is None:
        path = LOCAL
    if os.getenv("BLACKBOX_OFFLINE") == "1":
        return ""
    env = os.getenv("OPENAI_API_KEY", "").strip()
    if env:
        return env
    if not path.is_file() or path.is_symlink():
        return ""
    for line in path.read_text().splitlines():
        name, _, value = line.strip().removeprefix("export ").partition("=")
        if name.strip() == "OPENAI_API_KEY":
            return value.split("#", 1)[0].strip().strip('"').strip("'")
    return ""

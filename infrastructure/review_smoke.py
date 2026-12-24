import os
import socket
import subprocess
import sys
import time

from playwright.sync_api import expect, sync_playwright


def main():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "blackbox.workspace:create_app",
            "--factory",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        env={k: os.environ[k] for k in ("PATH", "PYTHONPATH")},
    )
    try:
        for _ in range(100):
            with socket.socket() as s:
                if not s.connect_ex(("127.0.0.1", port)):
                    break
            time.sleep(0.05)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.on("pageerror", lambda e: print(e))
            page.goto(f"http://127.0.0.1:{port}")

            def click(name):
                page.get_by_role("button", name=name, exact=True).click(timeout=5000)

            click("Start run →")
            expect(page.get_by_text("frozen", exact=True)).to_be_visible(timeout=20000)
            page.reload()
            click("Rules")
            expect(
                page.get_by_text("Zero rate for offline plumbing only", exact=True)
            ).to_be_visible()
            click("Model")
            click("Customer")
            click("Source")
            page.get_by_text("service.py", exact=True).click()
            expect(page.locator("details[open] pre")).to_contain_text("FastAPI")
            page.on("dialog", lambda dialog: dialog.accept())
            click("Delete run")
            expect(page.get_by_text("Reconstruct a backend")).to_be_visible()
            browser.close()
            print("Offline run, reload, rules, entity, source and cleanup verified")
    finally:
        proc.terminate()
        proc.wait(timeout=10)


if __name__ == "__main__":
    main()

"""Run the review UI against an existing scored local pilot on a transient port."""

import argparse
import json
import os
import socket
import subprocess
import sys
import time

from blackbox.protocol import WORK
from playwright.sync_api import expect, sync_playwright


def inspect(uid):
    manifest = json.loads((WORK / uid / "manifest.json").read_text())
    total = 150 if manifest.get("extended") else 40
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
        with sync_playwright() as api:
            browser = api.chromium.launch()
            page = browser.new_page(viewport=dict(width=1440, height=980))
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{port}/#{uid}")
            page.set_default_timeout(5000)

            def click(name):
                page.get_by_role("button", name=name, exact=True).click()

            click("Focus mode")
            expect(page.locator("aside")).to_be_hidden()
            page.keyboard.press("Escape")
            expect(page.locator("aside")).to_be_visible()
            recording = page.get_by_label("Filter by recording")
            if recording.locator("option").count() > 2:
                recording.select_option(index=2)
                expect(page.locator(".event.chosen")).to_contain_text("Follow-up")
            click("Results")
            expect(page.get_by_text(f"Frozen comparison · {total} scenarios")).to_be_visible()
            page.locator("details summary").first.click()
            expect(page.locator(".fact").first).to_contain_text("Expected")
            page.screenshot(path=WORK / "results.png")
            click("Rules")
            search = page.get_by_label("Search rules")
            first_id = page.locator("article h3 code").first.inner_text()
            search.fill(first_id)
            expect(page.locator("article h3 code")).to_have_count(1)
            search.clear()
            expect(page.locator("article h3 code").last).to_be_visible()
            page.locator("article .chip").last.click()
            expect(page.locator(".event.chosen")).to_be_visible()
            if any((WORK / uid).glob("source-*")):
                expect(page.locator("video")).to_be_visible()
                page.wait_for_function("document.querySelector('video').currentTime>0")
            else:
                expect(page.locator("video")).to_have_count(0)
                expect(page.get_by_text("Observation details", exact=True)).to_be_visible()
            page.wait_for_timeout(200)
            page.screenshot(path=WORK / "evidence.png")
            for width in (1440, 390):
                page.set_viewport_size(dict(width=width, height=860))
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.set_viewport_size(dict(width=1440, height=980))
            click("Model")
            canvas = page.locator(".canvas")
            expect(canvas).to_be_visible(timeout=30000)
            expect(canvas).to_contain_text("POST /action/submit")
            click("Zoom in")
            click("Fit")
            click("Database ERD")
            table = page.locator(".object-title").first
            expect(table).to_be_visible()
            table.click()
            expect(page.locator(".inspector")).to_be_visible()
            click("Close details")
            pos = table.bounding_box()
            page.mouse.move(pos["x"] + 20, pos["y"] + 12)
            page.mouse.down()
            page.mouse.move(pos["x"] + 52, pos["y"] + 12, steps=4)
            page.mouse.up()
            page.wait_for_function(
                "x => document.querySelector('.object-title').getBoundingClientRect().x > x",
                arg=pos["x"] + 25,
            )
            click("Reset")
            click("Sequence")
            page.get_by_label("Sample request").select_option(index=0)
            expect(canvas).to_contain_text("POST /action/customer")
            page.locator(".message").nth(1).click()
            expect(page.locator(".inspector pre")).to_contain_text("call")
            page.set_viewport_size(dict(width=390, height=860))
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert not errors, errors
            print("Results, failure inspection, evidence links, diagrams and layout checked")
            browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=8)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("uid")
    inspect(p.parse_args().uid)

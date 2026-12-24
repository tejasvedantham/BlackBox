"""Visible UI comparison with one browser context per implementation."""

import argparse
import tempfile
from pathlib import Path

from blackbox.protocol import WORK, save
from playwright.sync_api import expect, sync_playwright

from infrastructure.launch import launch


def compare(uid, headed=False):
    with (
        tempfile.TemporaryDirectory(dir=WORK) as tmp,
        launch(uid, Path(tmp) / "compare.db"),
        sync_playwright() as api,
    ):
        browser = api.chromium.launch(headless=not headed, slow_mo=250 if headed else 0)
        pages = []
        for port in (4210, 4400):
            page = browser.new_context(viewport={"width": 1200, "height": 870}).new_page()
            page.set_default_timeout(6000)
            page.goto(f"http://127.0.0.1:{port}")
            expect(page.get_by_text("No orders yet.", exact=False)).to_be_visible()
            pages.append(page)

        def step(page, action):
            def click(name):
                page.get_by_role("button", name=name, exact=True).click()

            def fill(label, value):
                page.get_by_label(label, exact=True).fill(value)

            if action == "setup":
                for tab, code, name in [
                    ("Customers", "R", "River Supply"),
                    ("Inventory", "K", "Clip"),
                ]:
                    click(tab)
                    fill("Code", code)
                    fill("Name", name)
                    if tab == "Inventory":
                        fill("Category", "Desk")
                        fill("Price", "0.01")
                        fill("Stock", "20")
                    click("Save")
                    expect(page.get_by_role("status")).to_have_text("Saved " + name)
            if action in ("order", "rejection", "price"):
                click("Orders")
                click("+ New order")
                page.locator("select").select_option("R")
                fill("Clip quantity", {"order": "1", "rejection": "25", "price": "20"}[action])
                if action == "rejection":
                    expect(page.get_by_role("status")).to_be_visible()
                    return page.get_by_role("status").inner_text()
                expect(page.get_by_role("button", name="Submit order")).to_be_enabled()
                if action == "price":
                    return page.locator(".line b").all_inner_texts()
                click("Submit order")
                expect(page.get_by_role("status")).to_contain_text("Order confirmed")
            if action == "cancel":
                click("Orders")
                page.get_by_role("button", name="Cancel", exact=False).first.click()
                expect(page.get_by_role("status")).to_contain_text("Order cancelled")
            click("Inventory")
            expect(page.get_by_role("columnheader", name="Available")).to_be_visible()
            return page.locator("tbody").inner_text()

        results = []
        for action in ["setup", "rejection", "order", "cancel", "price"]:
            a, b = [step(p, action) for p in pages]
            results.append(dict(action=action, reference=a, candidate=b, match=a == b))
            if a != b:
                for page, name in zip(pages, ["reference", "candidate"]):
                    page.screenshot(path=WORK / f"{uid}-{name}.png")
                break
        save(WORK / f"{uid}-comparison.json", results)
        browser.close()
        return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("uid")
    p.add_argument("--headed", action="store_true")
    args = p.parse_args()
    for r in compare(args.uid, args.headed):
        print(r)

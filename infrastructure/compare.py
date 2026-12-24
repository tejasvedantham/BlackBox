"""Visible UI comparison with one browser context per implementation."""

import argparse
import re
import tempfile
from pathlib import Path

from blackbox.build import frozen
from blackbox.protocol import WORK, save
from playwright.sync_api import Error, expect, sync_playwright

from infrastructure.launch import launch

EXTENDED_STEPS = [
    "request review",
    "sales denial",
    "manager approval",
    "finance invoice",
    "partial payment",
    "settlement",
    "reports",
    "second review",
    "manager rejection",
    "sales report",
]


def extended_step(page, action):
    """Use each desk's own order and invoice IDs. Compare observable state."""

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    def role(name):
        page.get_by_label("Role").select_option(name)

    def button(prefix):
        page.get_by_role("button", name=re.compile("^" + prefix + " ")).first.click()

    def status():
        return page.get_by_role("status").inner_text().split(" · ")[0]

    def balance():
        click("Invoices")
        expect(page.get_by_role("heading", name="Invoices", exact=True)).to_be_visible()
        card = page.locator("section article").first
        return [
            card.locator("h2").inner_text().split(" · ")[-1],
            card.locator("p").inner_text().split(" · ")[1:],
        ]

    if action in ("request review", "second review"):
        role("sales")
        if action == "request review":
            click("Inventory")
            for name, value in [
                ("Code", "D"),
                ("Name", "Display"),
                ("Category", "Desk"),
                ("Price", "1620"),
                ("Stock", "15"),
            ]:
                page.get_by_label(name, exact=True).fill(value)
            click("Save")
            expect(page.get_by_role("status")).to_have_text("Saved Display")
        click("+ New order")
        page.locator("section").get_by_role("combobox").select_option("R")
        page.get_by_label("Display quantity").fill("4")
        click("Submit order")
        result = status()
        click("Reservations")
        expect(page.get_by_role("heading", name="Reservations", exact=True)).to_be_visible()
        expect(page.locator("section article").first).to_contain_text("reserved")
        return [result, page.locator("section article").all_inner_texts()]
    if action in ("sales denial", "manager approval", "manager rejection"):
        role("sales" if action == "sales denial" else "manager")
        click("Pending")
        button("Reject" if action == "manager rejection" else "Approve")
        result = status()
        click("Inventory")
        return [result, page.locator("tbody").inner_text()]
    if action == "finance invoice":
        role("finance")
        click("Confirmed")
        button("Invoice")
        result = status()
        return [result, balance()]
    if action in ("partial payment", "settlement"):
        amount = (
            "300"
            if action == "partial payment"
            else balance()[1][-1].split("$")[-1].replace(",", "")
        )
        page.get_by_label(re.compile("^Payment ")).first.fill(amount)
        button("Pay")
        result = status()
        return [result, balance()]
    if action in ("reports", "sales report"):
        if action == "sales report":
            role("sales")
        click("Reports")
        expect(page.get_by_role("heading", name="Reports", exact=True)).to_be_visible()
        page.locator("section .stats article, section [role=alert]").first.wait_for()
        if page.get_by_role("alert").count():
            return {"error": page.get_by_role("alert").inner_text()}
        expect(page.locator("section .stats article")).to_have_count(5)
        return page.locator("section .stats article").all_inner_texts()
    raise ValueError(action)


def compare(uid, headed=False):
    extended = uid is None or bool(frozen(WORK, uid)[1].get("extended"))
    with (
        tempfile.TemporaryDirectory(dir=WORK) as tmp,
        launch(uid, Path(tmp) / "compare.db", extended),
        sync_playwright() as api,
    ):
        browser = api.chromium.launch(headless=not headed, slow_mo=250 if headed else 0)
        pages = []
        for port in (4210, 4400) if uid else (4210,):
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

            if action in EXTENDED_STEPS:
                return extended_step(page, action)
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
                page.locator("section").get_by_role("combobox").select_option("R")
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
                page.locator("section").get_by_role(
                    "button", name="Cancel", exact=False
                ).first.click()
                expect(page.get_by_role("status")).to_contain_text("Order cancelled")
            click("Inventory")
            expect(page.get_by_role("columnheader", name="Available")).to_be_visible()
            return page.locator("tbody").inner_text()

        results = []
        steps = ["setup", "rejection", "order", "cancel", "price"]
        if extended:
            steps.extend(EXTENDED_STEPS)
        for action in steps:
            a = step(pages[0], action)
            if uid is None:
                results.append(dict(action=action, reference=a))
                continue
            try:
                b = step(pages[1], action)
            except (Error, AssertionError) as exc:
                b = {"interaction_failed": type(exc).__name__}
            results.append(dict(action=action, reference=a, candidate=b, match=a == b))
            if a != b:
                for page, name in zip(pages, ["reference", "candidate"]):
                    page.screenshot(path=WORK / f"{uid}-{name}.png")
                break
        if uid:
            save(WORK / f"{uid}-comparison.json", results)
        browser.close()
        return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("uid", nargs="?")
    p.add_argument("--reference-only", action="store_true")
    p.add_argument("--headed", action="store_true")
    args = p.parse_args()
    if bool(args.uid) == args.reference_only:
        p.error("Supply a candidate ID or --reference-only")
    for r in compare(args.uid, args.headed):
        print(r)

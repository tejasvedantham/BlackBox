"""Film controlled quotes in the reference UI without sharing internal state with BlackBox."""

import argparse
import subprocess
import tempfile
from decimal import Decimal
from pathlib import Path

from blackbox.protocol import ROOT
from meridian import Store
from playwright.sync_api import expect, sync_playwright


def record(cutoff, grid=False):
    folder = ROOT / "recordings"
    folder.mkdir(exist_ok=True)
    target = folder / (f"boundary-{cutoff}.mp4" if cutoff is not None else "basket-study.mp4")
    if grid:
        target = folder / "pricing-grid.mp4"
    if target.exists():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=ROOT / ".venv") as raw, sync_playwright() as api:
        tmp = Path(raw)
        store = Store(tmp / "quotes.sqlite")
        store.call("customer", id="OAK", name="Oak Trading", tier="Gold")
        if cutoff is None:
            store.call("customer", id="ASH", name="Ash & Co", tier="Standard")
            store.call("customer", id="ELM", name="Elm Market", tier="Silver")
            for sku, name, price in [] if grid else [("B1", "Bench", 24000), ("L1", "Lamp", 8000)]:
                store.call("product", id=sku, name=name, category="Supply", stock=12, price=price)
        else:
            for i in range(3):
                store.call(
                    "product",
                    id=str(i),
                    name="Sample " + str(i + 1),
                    category="Supply",
                    stock=10,
                    price=cutoff + i - 1,
                )

        def route(req):
            url = req.request.url
            if "/action/" in url:
                req.fulfill(json=store.call(url.rsplit("/", 1)[1], **req.request.post_data_json))
            else:
                filename = url.split("/")[-1] or "index.html"
                if filename not in ("index.html", "main.js", "styles.css"):
                    req.abort()
                    return
                req.fulfill(path=ROOT / "reference-app/ui/dist" / filename)

        browser = api.chromium.launch()
        size = dict(width=1440, height=900)
        page = browser.new_page(viewport=size, record_video_dir=tmp, record_video_size=size)
        page.route("**/*", route)
        page.goto("http://127.0.0.1:8000/")
        page.get_by_role("button", name="+ New order").click()
        page.locator("section select").select_option("OAK")
        if grid:
            for buyer, cents in [
                ("OAK", 50000),
                ("OAK", 50001),
                ("OAK", 99999),
                ("OAK", 100000),
                ("OAK", 100001),
                ("ELM", 110000),
                ("ASH", 110000),
                ("ASH", 200),
            ]:
                result = store.call(
                    "product", id="TEST", name="Sample", category="Supply", stock=1, price=cents
                )
                assert result["price"] == cents
                page.reload()
                page.get_by_role("button", name="+ New order").click()
                page.locator("section select").select_option(buyer)
                page.get_by_label("Sample quantity").fill("1")
                expect(page.get_by_role("button", name="Submit order")).to_be_enabled()
                page.wait_for_timeout(2700)
        elif cutoff is None:
            for buyer, benches, lamps in [
                ("OAK", 3, 6),
                ("OAK", 3, 0),
                ("OAK", 0, 5),
                ("ASH", 5, 0),
                ("ELM", 5, 0),
            ]:
                page.locator("section select").select_option(buyer)
                page.get_by_label("Bench quantity").fill(str(benches))
                page.get_by_label("Lamp quantity").fill(str(lamps))
                expect(page.get_by_role("button", name="Submit order")).to_be_enabled()
                page.wait_for_timeout(4800)
        else:
            for i in range(3):
                field = page.get_by_label(f"Sample {i + 1} quantity")
                field.fill("1")
                expect(page.get_by_role("button", name="Submit order")).to_be_enabled()
                page.wait_for_timeout(5200)
                field.fill("0")
        page.close()
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-n",
                "-i",
                str(page.video.path()),
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                str(target),
            ],
            check=True,
        )
        browser.close()
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "cutoff",
        nargs="?",
        type=Decimal,
        help="Suggested subtotal in dollars. Omit to compare baskets and tiers.",
    )
    parser.add_argument("--grid", action="store_true", help="Record the extended pricing probes")
    args = parser.parse_args()
    if args.grid and args.cutoff is not None:
        parser.error("Choose grid or a cutoff")
    print(record(int(args.cutoff * 100) if args.cutoff is not None else None, grid=args.grid))

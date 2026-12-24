"""Record only the synthetic browser viewport. Keep assertions outside the generator."""

import argparse, subprocess, sys, time, tempfile, os, contextlib, socket
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from blackbox.protocol import ROOT, save, WORK


@contextlib.contextmanager
def services(tmp):
    with contextlib.ExitStack() as stack:
        for port, cmd in [
            (8010, ["uvicorn", "meridian:create_app", "--factory", "--log-level", "warning"]),
            (4210, ["http.server", "--directory", "reference-app/ui/dist", "--bind", "127.0.0.1"]),
        ]:
            with socket.socket() as s:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind(("127.0.0.1", port))
            args = cmd + [str(port)] if port == 4210 else cmd + ["--port", str(port)]
            proc = subprocess.Popen(
                [sys.executable, "-m", *args],
                env={
                    "PATH": os.environ["PATH"],
                    "PYTHONPATH": os.environ["PYTHONPATH"],
                    "MERIDIAN_DB": str(tmp / "demo.db"),
                },
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            stack.callback(proc.wait)
            stack.callback(proc.terminate)
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError(f"Could not start {port}")
                with socket.socket() as s:
                    if s.connect_ex(("127.0.0.1", port)) == 0:
                        break
                time.sleep(0.05)
        yield


def walk(page, duration):
    marks = []
    start = time.monotonic()

    def step(action, visible):
        expect(page.get_by_text(visible, exact=True).first).to_be_visible(timeout=4000)
        marks.append(
            dict(action=action, value=visible, at=round((time.monotonic() - start) * 1000))
        )
        page.wait_for_timeout(
            max(50, duration * 1000 * len(marks) / 20 - (time.monotonic() - start) * 1000)
        )

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    def fill(label, text):
        page.get_by_label(label, exact=True).fill(str(text))

    def add(code, name, tier=None, price=0):
        fill("Code", code)
        fill("Name", name)
        if tier:
            page.get_by_label("Tier").select_option(tier)
        else:
            fill("Category", "Supply")
            fill("Price", price)
            fill("Stock", 12)
        click("Save")
        step("Save " + name, "Saved " + name)

    def customer(key):
        page.locator("select").select_option(key)

    page.goto("http://127.0.0.1:4210")
    step("Open ledger", "$0.00")
    click("Customers")
    add("ASH", "Ash & Co", "Standard")
    add("OAK", "Oak Trading", "Gold")
    add("ELM", "Elm Market", "Silver")
    click("Inventory")
    add("B1", "Bench", price=240)
    add("L1", "Lamp", price=80)
    click("+ New order")
    customer("ASH")
    fill("Bench quantity", 2)
    step("Quote Standard", "$519.60")
    customer("ELM")
    step("Switch to Silver", "$493.62")
    customer("OAK")
    step("Switch to Gold", "$467.64")
    fill("Bench quantity", 13)
    step("Exceed stock", "Insufficient stock")
    fill("Bench quantity", 5)
    step("Quote bulk", "$1,134.03")
    click("Submit order")
    step("Submit order", "Order confirmed · SO-1001")
    click("Inventory")
    step("Inspect reserved stock", "7")
    click("Orders")
    click("Cancel SO-1001")
    step("Cancel order", "Cancelled")
    click("Inventory")
    step("Inspect restored stock", "12")
    click("+ New order")
    customer("OAK")
    fill("Lamp quantity", 3)
    step("Quote lamps", "$233.82")
    fill("Bench quantity", 1)
    step("Add bench", "$467.64")
    click("Submit order")
    step("Submit mixed order", "Order confirmed · SO-1002")
    click("Inventory")
    step("Inspect remaining lamps", "9")
    click("Orders")
    step("Review sales", "$467.64")
    return marks


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--record", action="store_true")
    args = p.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / ".venv") as t:
        tmp = Path(t)
        with services(tmp), sync_playwright() as api:
            browser = api.chromium.launch()
            size = dict(width=1440, height=900)
            page = browser.new_page(
                viewport=size,
                record_video_dir=tmp if args.record else None,
                record_video_size=size if args.record else None,
            )
            page.on("pageerror", lambda err: print(err))
            marks = walk(page, 300 if args.record else 0)
            page.close()
            if args.record:
                folder = ROOT / "recordings"
                folder.mkdir(exist_ok=True)
                subprocess.run(
                    [
                        "ffmpeg",
                        "-loglevel",
                        "error",
                        "-y",
                        "-i",
                        str(page.video.path()),
                        "-c:v",
                        "libx264",
                        "-preset",
                        "veryfast",
                        "-pix_fmt",
                        "yuv420p",
                        "-movflags",
                        "+faststart",
                        str(folder / "pilot.mp4"),
                    ],
                    check=True,
                )
                (WORK / "private").mkdir(exist_ok=True, parents=True)
                save(WORK / "private" / "marks.json", marks)
            browser.close()
            print(len(marks), "transitions verified")


if __name__ == "__main__":
    main()

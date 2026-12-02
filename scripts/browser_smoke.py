"""Headless interaction test; starts its own short-lived server if --base is omitted."""

import argparse
import json
import socket
import threading
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

import uvicorn
from playwright.sync_api import expect, sync_playwright

from civicrelay.api import create_app


@contextmanager
def temporary_server():
    with TemporaryDirectory() as tmp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen(32)
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(create_app(Path(tmp)), log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{port}"
        finally:
            server.should_exit = True
            thread.join(8)


def run(base: str, screenshot: Path | None):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1340, "height": 930}, device_scale_factor=1)
        errors = []
        hosts = set()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: hosts.add(urlsplit(r.url).netloc))
        page.goto(base)
        expect(page.locator("#name")).to_have_text("Lantern Row")
        expect(page.locator("#condition")).to_contain_text("Congested")
        if screenshot:
            page.screenshot(path=str(screenshot), full_page=True)
        page.locator('#map [data-route="C01"]').focus()
        page.keyboard.press("Enter")
        expect(page.locator("#name")).to_have_text("Foundry Loop")
        page.get_by_label("REPLAY SCENARIO").select_option("outage")
        expect(page.locator("#fresh")).to_contain_text("Stale")
        page.locator('#rows [data-route="C06"]').click()
        expect(page.locator("#fresh")).to_contain_text("Unknown")
        expect(page.locator("#speed")).to_have_text("—")
        page.get_by_label("REPLAY SCENARIO").select_option("recovery")
        page.get_by_role("button", name="Feed quality", exact=True).click()
        expect(page.locator("#offsets")).to_contain_text("lag 19")
        page.locator("#scrub").fill("14")
        expect(page.locator("#offsets")).to_contain_text("quality.v1offset 91 · lag 0")
        page.get_by_role("button", name="Play replay").click()
        expect(page.locator("#frameNo")).to_contain_text("15")
        page.get_by_role("button", name="Pause replay").click()
        page.get_by_role("button", name="Design notes").click()
        expect(page.get_by_role("link", name="View the four-actor UML")).to_be_visible()
        page.reload()
        expect(page.get_by_role("heading", name="Inside Civic Relay")).to_be_visible()
        page.get_by_role("button", name="Network overview").click()
        for width in (390, 320):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
                f"overflow at {width}px"
            )
            expect(page.locator('#rows [data-route="C03"]')).to_be_visible()
        assert not errors, errors
        assert hosts == {urlsplit(base).netloc}, hosts
        browser.close()
        print(
            json.dumps(
                {
                    "browser": "Chromium",
                    "keyboard_selection": True,
                    "stale_and_unknown": True,
                    "lag_recovery": True,
                    "play_pause": True,
                    "deep_link_reload": True,
                    "mobile_widths": [320, 390],
                    "unexpected_network_hosts": 0,
                    "page_errors": 0,
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base")
    parser.add_argument("--screenshot", type=Path)
    a = parser.parse_args()
    if a.base:
        run(a.base, a.screenshot)
    else:
        with temporary_server() as base:
            run(base, a.screenshot)

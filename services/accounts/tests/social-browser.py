# SPDX-License-Identifier: GPL-3.0-or-later
# Browser E2E through the actual local account portal; no mocked session.
import re
import time
import urllib.request
import urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path("captures")
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1200, "height": 900})
    email = f"socialbrowser{time.time_ns()}@example.test"
    page.goto("http://127.0.0.1:8787")
    expect(page.get_by_role("heading", name="Sign in / Create account")).to_be_visible()
    page.get_by_label("Email", exact=True).fill(email)
    page.get_by_role("button", name="Send code").click()
    expect(page.get_by_role("status")).to_contain_text("Check your inbox")
    for attempt in range(40):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8026/mail?email=" + email) as res:
                otp = re.search(r"\b\d{8}\b", res.read().decode()).group()
            break
        except urllib.error.HTTPError as exc:
            if exc.code != 404 or attempt == 39:
                raise
            time.sleep(0.25)
    page.get_by_label("Eight-digit code").fill(otp)
    page.get_by_role("button", name="Verify and sign in").click()
    expect(page.get_by_role("heading", name="My account")).to_be_visible()
    page.get_by_label("Username (a-z, 0-9, _)").fill("social_browser")
    page.get_by_label("Display name").fill("Fictional Browser Player")
    page.get_by_role("button", name="Save profile").click()
    expect(page.get_by_role("button", name="Save profile")).to_be_enabled()
    page.get_by_role("button", name="Friends", exact=True).click()
    expect(page.get_by_role("heading", name="Social settings")).to_be_visible()
    page.get_by_label("Enable social features").check()
    page.get_by_role("button", name="Save social settings").click()
    expect(page.get_by_text("Public identifier:")).to_be_visible()
    page.screenshot(path=str(out / "social-settings.png"), full_page=True)
    page.get_by_role("button", name="Friends list").click()
    expect(page.get_by_role("heading", name="Friends", exact=True)).to_be_visible()
    expect(page.get_by_text("Nothing here yet.")).to_be_visible()
    page.screenshot(path=str(out / "friends.png"), full_page=True)
    page.get_by_role("button", name="Français").click()
    expect(page.get_by_role("heading", name="Paramètres sociaux")).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    page.screenshot(path=str(out / "social-fr-mobile.png"), full_page=True)
    browser.close()

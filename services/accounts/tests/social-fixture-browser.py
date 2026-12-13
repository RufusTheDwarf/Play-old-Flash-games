# SPDX-License-Identifier: GPL-3.0-or-later
# Real UI with library-issued fixture sessions. OTP delivery is tested separately.
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

fixtures = json.loads(Path(os.environ["SOCIAL_FIXTURE_FILE"]).read_text())
out = Path("captures")
out.mkdir(exist_ok=True)

def configure(page, name):
    page.goto("http://127.0.0.1:8787")
    expect(page.get_by_role("heading", name="My account")).to_be_visible()
    page.get_by_label("Username (a-z, 0-9, _)").fill(name)
    page.get_by_label("Display name").fill(name.replace("_", " ").title())
    page.get_by_label("Short biography").fill("Fictional Flash Archive test profile")
    page.get_by_label("Public profile permission", exact=False).select_option("public")
    page.get_by_role("button", name="Save profile").click()
    expect(page.get_by_role("button", name="Save profile")).to_be_enabled()
    page.get_by_role("button", name="Friends", exact=True).click()
    expect(page.get_by_label("Enable social features")).to_be_visible()
    page.get_by_label("Enable social features").check()
    page.get_by_label("Allow exact search", exact=False).check()
    page.get_by_label("Biography visibility").select_option("public")
    page.get_by_label("Share presence with friends").check()
    page.get_by_label("Allow explicit activity posts").check()
    page.get_by_role("button", name="Save social settings").click()
    expect(page.get_by_text("Public identifier:")).to_be_visible()

with sync_playwright() as p:
    browser = p.chromium.launch()
    pages = {}
    for name in ["browser_a", "browser_b", "browser_c"]:
        context = browser.new_context(viewport={"width": 1200, "height": 900})
        context.add_cookies(fixtures[name]["cookies"])
        page = context.new_page()
        configure(page, name)
        pages[name] = page
    a, b, c = (pages[name] for name in ["browser_a", "browser_b", "browser_c"])
    a.screenshot(path=str(out / "friends-settings.png"), full_page=True)
    a.get_by_role("button", name="Find friends").click()
    a.get_by_label("Exact username or public identifier").fill("browser_b")
    a.get_by_role("button", name="Search", exact=True).click()
    expect(a.get_by_text("@browser_b")).to_be_visible()
    a.screenshot(path=str(out / "friends-search.png"), full_page=True)
    a.get_by_role("button", name="Send request").click()
    expect(a.get_by_role("button", name="Cancel request")).to_be_visible()
    b.get_by_role("button", name="Friend requests").click()
    expect(b.get_by_text("@browser_a")).to_be_visible()
    b.screenshot(path=str(out / "friends-request.png"), full_page=True)
    b.get_by_role("button", name="Accept").click()
    b.get_by_role("button", name="Friends list").click()
    expect(b.get_by_text("@browser_a")).to_be_visible()
    a.get_by_role("button", name="Friends list").click()
    expect(a.get_by_text("@browser_b")).to_be_visible()
    a.get_by_role("button", name="Recommend", exact=True).click()
    expect(a.get_by_role("status").last).to_contain_text("Sent")
    a.screenshot(path=str(out / "friends-list.png"), full_page=True)
    b.get_by_role("button", name="Notifications", exact=True).click()
    expect(b.get_by_text("Game recommendation", exact=True)).to_be_visible()
    b.screenshot(path=str(out / "friends-notifications.png"), full_page=True)
    c.get_by_role("button", name="Friends list").click()
    expect(c.get_by_text("Nothing here yet.")).to_be_visible()
    b.get_by_role("button", name="Français").click()
    expect(b.get_by_label("Activer les fonctions sociales")).to_be_visible()
    b.set_viewport_size({"width": 390, "height": 844})
    b.get_by_role("button", name="Liste d’amis").click()
    expect(b.get_by_text("@browser_a")).to_be_visible()
    b.screenshot(path=str(out / "friends-fr-mobile.png"), full_page=True)
    browser.close()

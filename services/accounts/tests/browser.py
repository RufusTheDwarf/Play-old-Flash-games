# Real browser captures from the local Worker, never from production.
import os
import re
import time
import urllib.request
import urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path("captures")
out.mkdir(exist_ok=True)
email = f"browser{time.time_ns()}@example.test"
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1200, "height": 850})
    page.goto("http://127.0.0.1:8787")
    expect(page.get_by_role("heading", name="Sign in / Create account")).to_be_visible()
    page.screenshot(path=str(out / "sign-in.png"), full_page=True)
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
    page.get_by_label("Username (a-z, 0-9, _)").fill("browser_test")
    page.get_by_label("Display name").fill("Test Player")
    page.get_by_role("button", name="Save profile").click()
    expect(page.get_by_label("Display name")).to_have_value("Test Player")
    page.get_by_label("Orbit Scout").check()
    page.get_by_role("button", name="Save synchronized library").click()
    expect(page.get_by_label("Orbit Scout")).to_be_checked()
    page.screenshot(path=str(out / "account.png"), full_page=True)
    page.get_by_role("button", name="Français").click()
    expect(page.get_by_role("heading", name="Mon compte")).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    page.screenshot(path=str(out / "account-fr-mobile.png"), full_page=True)
    page.get_by_role("button", name="Déconnexion", exact=True).click()
    expect(page.get_by_role("heading", name="Connexion / Créer un compte")).to_be_visible()
    browser.close()

"""Real browser and Ruffle smoke tests; run against web/serve.py."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
catalog = json.loads((ROOT / "dist/catalog.json").read_text())
available = json.loads((ROOT / "dist/availability.json").read_text())
assert available, "No verified games"
game = next(g for g in catalog["games"] if g["id"] in available)
captures = ROOT / "captures"
captures.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = getattr(p, os.environ.get("BROWSER", "chromium")).launch()
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.goto("http://127.0.0.1:8080/#/library")
    expect(page.get_by_role("link", name=game["title"], exact=True)).to_be_visible()
    page.get_by_role("searchbox").fill("no-such-title")
    expect(page.get_by_text("No games found.")).to_be_visible()
    page.get_by_role("searchbox").fill(game["title"])
    page.get_by_role("button", name="Add favorite").click()
    page.get_by_role("link", name="Favorites", exact=True).click()
    expect(page.get_by_role("link", name=game["title"], exact=True)).to_be_visible()
    page.reload()
    expect(page.get_by_role("link", name=game["title"], exact=True)).to_be_visible()
    page.get_by_role("link", name=game["title"], exact=True).click()
    page.get_by_role("button", name="Play / restart").click()
    expect(page.get_by_text("Player loaded.", exact=False)).to_be_visible(timeout=90000)
    page.screenshot(path=str(captures / "game.png"))
    page.get_by_role("link", name="Recently played").click()
    expect(page.get_by_role("link", name=game["title"], exact=True)).to_be_visible()
    page.get_by_role("link", name="Local player").click()
    page.locator("input[type=file]").set_input_files(ROOT / "dist/assets" / game["id"] / "game.swf")
    page.get_by_role("button", name="Play / restart").click()
    expect(page.get_by_text("Player loaded.", exact=False)).to_be_visible(timeout=90000)
    page.get_by_role("link", name="Settings").click()
    page.get_by_label("Language").select_option("fr")
    expect(page.get_by_role("heading", name="Paramètres")).to_be_visible()
    page.reload()
    expect(page.get_by_role("heading", name="Paramètres")).to_be_visible()
    page.get_by_role("link", name="Bibliothèque").click()
    page.set_viewport_size({"width":390,"height":844})
    expect(page.get_by_role("link",name=game["title"],exact=True)).to_be_visible()
    page.screenshot(path=str(captures / "mobile.png"))
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    browser.close()

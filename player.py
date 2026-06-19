"""
player.py — odtwarzanie nagranego scenariusza E2E.

Czyta plik JSON z recorder.py i wykonuje akcje krok po kroku. Z założenia
proste i przewidywalne: jeśli selektor nie istnieje, krok jest logowany jako
błąd, a scenariusz może być traktowany jako nieudany test.

Użycie:
    python player.py --in recordings/login.json
    python player.py --in recordings/login.json --headless --slowmo 200
"""

import argparse
import asyncio
import json
import logging
from pathlib import Path

from playwright.async_api import async_playwright

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("bot.log"), logging.StreamHandler()],
)
log = logging.getLogger("player")


def _describe(act: dict) -> str:
    """Czytelny opis asercji do logu."""
    mode = act.get("assert")
    sel = act.get("selector", "")
    exp = act.get("expected", "")
    return f"{mode} {sel} {exp}".strip()


async def run_assertion(page, act: dict) -> bool:
    """
    Wykonuje asercję. Obsługiwane tryby (pole "assert"):
      - "visible"   : element (selector) jest widoczny
      - "hidden"    : element nie jest widoczny / nie istnieje
      - "text"      : element zawiera tekst (expected)
      - "value"     : pole formularza ma wartość (expected)
      - "url"       : bieżący URL zawiera (expected)
      - "count"     : liczba elementów == expected (int)
    Zwraca True/False.
    """
    mode = act.get("assert")
    selector = act.get("selector")
    expected = act.get("expected")
    timeout = act.get("timeout", 5000)

    try:
        if mode == "visible":
            await page.locator(selector).first.wait_for(state="visible", timeout=timeout)
            return True
        if mode == "hidden":
            await page.locator(selector).first.wait_for(state="hidden", timeout=timeout)
            return True
        if mode == "text":
            txt = await page.locator(selector).first.inner_text(timeout=timeout)
            return str(expected) in txt
        if mode == "value":
            val = await page.locator(selector).first.input_value(timeout=timeout)
            return val == expected
        if mode == "url":
            return str(expected) in page.url
        if mode == "count":
            return await page.locator(selector).count() == int(expected)
        log.warning("nieznany tryb asercji: %s", mode)
        return False
    except Exception as e:
        log.error("asercja %s nie powiodła się: %s", mode, e)
        return False


async def play(scenario_path: str, headless: bool, slowmo: int) -> bool:
    data = json.loads(Path(scenario_path).read_text(encoding="utf-8"))
    url = data["url"]
    actions = data["actions"]
    ok = True

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless, slow_mo=slowmo)
        page = await (await browser.new_context()).new_page()

        log.info("Otwieram %s", url)
        await page.goto(url)

        for i, act in enumerate(actions, 1):
            atype = act.get("type")
            selector = act.get("selector")
            try:
                if atype == "click":
                    await page.click(selector, timeout=5000)
                    log.info("[%d/%d] click -> %s", i, len(actions), selector)
                elif atype == "fill":
                    await page.fill(selector, act.get("value", ""), timeout=5000)
                    log.info("[%d/%d] fill -> %s", i, len(actions), selector)
                elif atype == "assert":
                    passed = await run_assertion(page, act)
                    if passed:
                        log.info("[%d/%d] assert OK -> %s", i, len(actions), _describe(act))
                    else:
                        ok = False
                        log.error("[%d/%d] assert FAIL -> %s", i, len(actions), _describe(act))
                else:
                    log.warning("[%d/%d] nieznany typ akcji: %s", i, len(actions), atype)
            except Exception as e:
                ok = False
                log.error("[%d/%d] BŁĄD na %s (%s): %s", i, len(actions), selector, atype, e)

        await browser.close()

    log.info("Scenariusz %s: %s", scenario_path, "PASS" if ok else "FAIL")
    return ok


def main():
    ap = argparse.ArgumentParser(description="Odtwarzacz scenariuszy E2E")
    ap.add_argument("--in", dest="infile", required=True, help="Plik scenariusza JSON")
    ap.add_argument("--headless", action="store_true", help="Bez okna przeglądarki")
    ap.add_argument("--slowmo", type=int, default=0, help="Spowolnienie akcji w ms")
    args = ap.parse_args()
    result = asyncio.run(play(args.infile, args.headless, args.slowmo))
    raise SystemExit(0 if result else 1)


if __name__ == "__main__":
    main()

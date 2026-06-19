"""
recorder.py — nagrywanie scenariusza E2E.

Wykorzystuje wbudowany recorder Playwrighta (codegen). Otwiera okno
przeglądarki, w którym klikasz/wpisujesz jak normalny użytkownik, a Playwright
zapisuje akcje. Dodatkowo nasłuchujemy własnych zdarzeń i zapisujemy je do
pliku JSON, który potrafi odtworzyć player.py.

Użycie:
    python recorder.py --url https://twoja-aplikacja.test --out recordings/login.json
"""

import argparse
import asyncio
import json
import logging
import time
from pathlib import Path

from playwright.async_api import async_playwright

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("bot.log"), logging.StreamHandler()],
)
log = logging.getLogger("recorder")


# JS wstrzykiwany do strony — zbiera zdarzenia użytkownika i przekazuje
# je do Pythona przez wystawiony binding `__record`.
RECORD_SCRIPT = """
() => {
  const send = (action) => window.__record({ ...action, t: Date.now() });
  document.addEventListener('click', (e) => {
    const el = e.target;
    send({ type: 'click', selector: cssPath(el) });
  }, true);
  document.addEventListener('input', (e) => {
    const el = e.target;
    send({ type: 'fill', selector: cssPath(el), value: el.value });
  }, true);

  // Minimalny generator selektora CSS dla klikniętego elementu.
  function cssPath(el) {
    if (el.id) return '#' + CSS.escape(el.id);
    const parts = [];
    while (el && el.nodeType === 1 && parts.length < 5) {
      let sel = el.nodeName.toLowerCase();
      if (el.className && typeof el.className === 'string') {
        const cls = el.className.trim().split(/\\s+/).slice(0, 2)
          .map(c => '.' + CSS.escape(c)).join('');
        sel += cls;
      }
      const parent = el.parentNode;
      if (parent) {
        const sib = Array.from(parent.children).filter(c => c.nodeName === el.nodeName);
        if (sib.length > 1) sel += ':nth-of-type(' + (sib.indexOf(el) + 1) + ')';
      }
      parts.unshift(sel);
      el = el.parentNode;
    }
    return parts.join(' > ');
  }
}
"""


async def record(url: str, out_path: str) -> None:
    actions: list[dict] = []
    start = time.time()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        # Binding, przez który JS przekazuje zdarzenia do Pythona.
        async def on_record(source, action):
            action["delay"] = round(time.time() - start, 3)
            actions.append(action)
            log.info("nagrano: %s %s", action.get("type"), action.get("selector"))

        await context.expose_binding("__record", on_record)
        await context.add_init_script(RECORD_SCRIPT)

        await page.goto(url)
        log.info("Nagrywanie rozpoczęte. Wykonuj akcje w oknie przeglądarki.")
        log.info("Zamknij okno przeglądarki, aby zakończyć i zapisać.")

        # Czekamy aż użytkownik zamknie okno.
        await page.wait_for_event("close", timeout=0)
        await browser.close()

    scenario = {"url": url, "recorded_at": time.time(), "actions": actions}
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(scenario, indent=2, ensure_ascii=False))
    log.info("Zapisano %d akcji do %s", len(actions), out_path)


def main():
    ap = argparse.ArgumentParser(description="Nagrywarka scenariuszy E2E")
    ap.add_argument("--url", required=True, help="Adres startowy aplikacji")
    ap.add_argument("--out", default="recordings/scenario.json", help="Plik wyjściowy")
    args = ap.parse_args()
    asyncio.run(record(args.url, args.out))


if __name__ == "__main__":
    main()

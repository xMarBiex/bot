# E2E Recorder & Player

Proste narzędzie do **nagrywania i odtwarzania scenariuszy testów E2E** w przeglądarce, oparte na Playwright (async). Nagrywasz kliknięcia i wpisywanie tekstu na swojej aplikacji, zapisujesz do JSON, a potem odtwarzasz jako test regresji.

Przeznaczone do testowania **własnych aplikacji i stron**.

## Wymagania

- Python 3.10+
- Playwright + Chromium

```bash
pip install playwright
python -m playwright install chromium
```

## Struktura

```
e2e_recorder/
├── recorder.py      # nagrywanie scenariusza do JSON
├── player.py        # odtwarzanie scenariusza
├── recordings/      # zapisane scenariusze
└── bot.log          # log nagrywania i odtwarzania
```

## Użycie

### 1. Nagrywanie

```bash
python recorder.py --url https://twoja-aplikacja.test --out recordings/login.json
```

Otworzy się okno przeglądarki. Wykonuj akcje normalnie (klikaj, wpisuj tekst).
Zamknij okno, aby zapisać scenariusz.

### 2. Odtwarzanie

```bash
python player.py --in recordings/login.json
```

Opcje:
- `--headless` — bez okna przeglądarki (do CI)
- `--slowmo 200` — spowolnienie akcji o 200 ms (podgląd przebiegu)

Player kończy się kodem `0` przy sukcesie i `1` przy błędzie — dzięki temu
łatwo wpiąć go do pipeline'u CI.

## Format scenariusza

```json
{
  "url": "https://twoja-aplikacja.test",
  "actions": [
    { "type": "fill",  "selector": "#login", "value": "user" },
    { "type": "click", "selector": "#submit" }
  ]
}
```

Plik jest czytelny i edytowalny ręcznie — możesz dopisać kroki bez ponownego nagrywania.

## Logowanie

Wszystkie zdarzenia (nagrane akcje, kroki odtwarzania, błędy) trafiają do
`bot.log` oraz na konsolę. Błędny krok (np. brakujący selektor) jest logowany
jako `ERROR` i oznacza scenariusz jako `FAIL`.

## Uwaga

Narzędzie służy do testowania aplikacji, do których masz prawo dostępu.
Używaj go zgodnie z regulaminem testowanych serwisów.

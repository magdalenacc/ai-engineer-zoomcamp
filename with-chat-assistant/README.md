# with-chat-assistant

To samo zadanie co w `../one-shot`: narzędzie do cotygodniowego feedbacku do własnych
projektów. Różnica jest w metodzie budowania, nie w celu.

- **one-shot** — jeden prompt, jedna sesja, pełna specyfikacja z góry. Model dostał
  kontekst środowiska i zbudował całość, łącznie z testami, zanim padło pierwsze pytanie
  o szczegół implementacji.
- **with-chat-assistant** (to repo) — budowa w dialogu: mały krok, uruchomienie, poprawka,
  kolejny krok. Decyzje zapadają w trakcie, nie na starcie.

Sens porównania jest taki, że oba wychodzą od tej samej specyfikacji i tego samego
środowiska. Jeśli różnią się wynikiem, różnica pochodzi z metody.

## Co porównujemy

Wypełniane w trakcie pracy — nie zgadujemy z góry.

| Wymiar | one-shot | with-chat-assistant |
|---|---|---|
| Czas do pierwszego działającego uruchomienia | | |
| Liczba tur rozmowy | | |
| Linie kodu produkcyjnego / testów | | |
| Testy przechodzące na koniec | | |
| Błędy wykryte dopiero przy uruchomieniu | | |
| Decyzje projektowe podjęte przez model bez pytania | | |
| Rzeczy, które trzeba było cofnąć | | |

## Dziennik

Przebieg budowy zapisujemy w [`JOURNAL.md`](JOURNAL.md) — to jest właściwy artefakt
tego repo. Kod pokaże *co* powstało; dziennik pokazuje *dlaczego tak* i gdzie metoda
iteracyjna zadziałała lepiej albo gorzej niż jeden strzał.

## Specyfikacja (wspólna dla obu podejść)

Narzędzie CLI, które raz w tygodniu:

1. czyta skonfigurowaną listę projektów, gdzie projekt = zbiór lokalnych repozytoriów git
   plus katalogów z notatkami markdown, opisany celem w jednym zdaniu,
2. zbiera z nich aktywność za tydzień ISO (poniedziałek–niedziela): commity, zmiany linii,
   ruch w notatkach, sygnały ostrzegawcze typu niezacommitowane pliki,
3. wysyła zebrany materiał do modelu i dostaje ustrukturyzowany feedback: status projektu,
   co ruszyło, ryzyka, 1–3 działania na przyszły tydzień,
4. rozlicza plan zaproponowany tydzień wcześniej,
5. renderuje raport do markdowna i do strony HTML.

Zbieranie danych musi działać bez dostępu do modelu — raport z samych faktów jest
poprawnym wynikiem, nie trybem awaryjnym.

## Uruchomienie

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/python -m pytest
```

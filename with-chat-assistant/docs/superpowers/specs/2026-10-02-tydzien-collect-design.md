# Cotygodniowe rozliczenie celów: kolektor faktów + rytuał w rozmowie

Data: 2026-10-02 · Status: zatwierdzony w rozmowie, czeka na przegląd tego dokumentu

## Cel

Raz w tygodniu rozliczyć się z **celów kwartalnych** (cel główny), ustalić plan na kolejny
tydzień i zauważyć cele, przy których nic się nie dzieje. Ocena powstaje w rozmowie
z asystentem w Claude Code, a nie w wywołaniu API. Kod jedynie zbiera fakty.

## Odejście od wspólnej specyfikacji

Wspólna specyfikacja z `README.md` zakłada, że narzędzie samo wysyła dane do modelu
(punkt 3) i renderuje HTML (punkt 5). Po burzy mózgów oba punkty odpadły:

- ocenę robi asystent w rozmowie, bez API,
- wynikiem jest plik markdown w prywatnym katalogu asystenta, bez raportu HTML.

To wynik metody iteracyjnej, a nie zmiana zadania. Przebieg jest opisany w `JOURNAL.md`, wpis 1.

## Ustalenia

| Obszar | Decyzja |
|---|---|
| Cel narzędzia | rozliczenie z celów (główne), plan tygodnia, sygnał „bez ruchu” |
| Źródła | lokalne repo git + katalogi notatek **oraz** komentarz użytkownika w rozmowie |
| Struktura | obszar → 1–3 cele kwartalne; rozliczenie per cel |
| Zapis celu | zdanie + termin + kryterium „zrobione” |
| Poziom miesięczny | kamienie miesięczne przy celu kwartalnym (data + kryterium); tydzień rozlicza się z najbliższego kamienia |
| Ocena | **bez werdyktu i skali** — opis tego, co się ruszyło względem kryterium i terminu |
| Plan | asystent proponuje, użytkownik poprawia lub zatwierdza, za tydzień rozliczenie |
| Rytuał | komenda `/tydzien` w prywatnym katalogu asystenta (Claude Code) |
| Pamięć | pliki, nie historia czatu |
| Zakres danych | tylko projekty z tego komputera; projekty pracowe nie wchodzą |

## Składniki

### 1. `wfeed-chat collect` (to repozytorium)

Wejście: plik źródeł (`zrodla.yaml`) i tydzień ISO (`current`, `last`, `-N`, `RRRR-Wnn`).
Wyjście: `snapshot.json` zawierający wyłącznie fakty, pogrupowane per cel:

- commity w tygodniu ze wszystkich gałęzi lokalnych i zdalnych: data commitera, repo,
  gałąź, temat, liczba zmienionych plików,
- niezacommitowane pliki, commity niewypchnięte na upstream,
- dni od ostatniego commita w każdym repo,
- notatki `.md` zmienione w tygodniu (ścieżka, tytuł = pierwszy nagłówek albo nazwa pliku),
- liczba otwartych checkboxów `- [ ]` w każdym katalogu notatek,
- `ostrzezenia`: lista problemów ze źródłami (patrz niżej).

Bez diffów. Asystent w Claude Code sam otwiera pliki, gdy rozmowa tego wymaga.
Snapshot jest spisem, a nie treścią.

Kolektor nie zna projektów użytkownika. Wszystko przychodzi z konfiguracji, a w repo
jest tylko `zrodla.example.yaml` z wymyślonymi nazwami.

### 2. `zrodla.yaml` (prywatny katalog asystenta)

Mapuje identyfikator celu na ścieżki. Nie zawiera treści celów.

```yaml
cele:
  prototyp-parsera:
    repos: [~/projekty/parser]
    notes: [~/notatki/parser]
  artykul-metoda:
    notes: [~/notatki/artykul]
```

### 3. `kontekst.md` (prywatny, już istnieje)

Tabela celów kwartalnych dostaje kolumny **id**, **termin** i **kryterium „zrobione”**.
`id` musi się zgadzać z kluczem w `zrodla.yaml`. Ten plik czyta asystent, nie parser.

Pod tabelą, per cel, lista kamieni miesięcznych (opcjonalna, ale zalecana):

```markdown
**prototyp-parsera** — kamienie:
- do 31.10: parser czyta format wejściowy bez błędów na 10 próbkach
- do 30.11: parser przechodzi 50 próbek
```

Cel bez kamieni jest rozliczany względem terminu kwartalnego.

### 4. `.claude/commands/tydzien.md` (prywatny, już istnieje, do rozbudowy)

Przebieg:

1. **Energia** (1–5). Przy 1–2 wersja skrócona: tylko kroki 2 i 6.
2. **Komentarz** użytkownika: co zrobiła, łącznie z tym, czego nie widać w plikach,
   plus najnowszy wpis z `inbox-z-pracy.md`.
3. **Dane**: uruchomienie `wfeed-chat collect`, przeczytanie snapshotu i poprzedniego logu.
4. **Rozliczenie planu** z poprzedniego tygodnia: `[x]` / `[~]` / `[ ]`, bez oceny.
   Powód przy `[ ]` jest opcjonalny.
5. **Cele**: przy każdym celu z ruchem 1–2 zdania o tym, co przesunęło się w stronę
   **najbliższego kamienia miesięcznego** (albo kryterium kwartalnego, gdy kamieni brak),
   i ile zostało do jego daty. Cele bez ruchu idą w jednej linijce, bez komentarza.
6. **Plan**: propozycja 1–3 rzeczy, które użytkownik poprawia lub zatwierdza. Każdy punkt
   ma id celu w nawiasie albo `(inne)`. Niezrobione punkty z poprzedniego planu nie
   przechodzą same: użytkownik decyduje przy każdym, czy go przenieść, zmienić czy porzucić.
7. **Zapis**: diff do `logi/RRRR-Wnn.md` i wiersz do logu w `kontekst.md`, zapisywany
   dopiero po zgodzie.

### 5. `logi/RRRR-Wnn.md` (prywatny)

```markdown
# 2026-W40
Energia: 3

## Komentarz
…

## Plan z W39 — rozliczenie
- [x] …
- [~] … — połowa
- [ ] … — powód: …

## Cele
- prototyp-parsera (kamień do 31.10: 10 próbek bez błędów; kwartał do 15.12): …
- bez ruchu: artykul-metoda

## Plan na W41
- [ ] … (prototyp-parsera)
- [ ] … (inne)
```

Jedyną strukturą czytaną w kolejnym tygodniu są checkboxy w sekcji „Plan na …”.

## Obsługa błędów

| Sytuacja | Zachowanie |
|---|---|
| ścieżka nie istnieje / katalog nie jest repo git | wpis w `ostrzezenia`, reszta zbierana dalej |
| błędny `zrodla.yaml` (nieznany klucz, brak `cele`, zły typ) | błąd z komunikatem wskazującym miejsce, brak snapshotu, kod wyjścia ≠ 0 |
| repo bez upstreamu | brak liczby niewypchniętych commitów, wpis w `ostrzezenia` |
| id w `zrodla.yaml` nieobecne w `kontekst.md` (lub odwrotnie) | wyłapuje asystent w rozmowie; CLI nie czyta `kontekst.md` |
| brak logu z poprzedniego tygodnia | asystent pomija krok 4 i mówi o tym wprost |

## Testy (pytest)

- Prawdziwe repo git w `tmp_path`: commity z ustawioną datą commitera, niezacommitowany
  plik, commit niewypchnięty względem drugiego lokalnego repo pełniącego rolę remote'a.
- Granice tygodnia ISO: commit w niedzielę o 23:59 jest w tygodniu, w poniedziałek o 00:00
  następnego tygodnia już nie.
- Notatki: mtime w tygodniu i poza nim, liczenie checkboxów `- [ ]` (bez `- [x]`).
- `zrodla.yaml`: poprawny, z nieznanym kluczem, z nieistniejącą ścieżką (ostrzeżenie, nie błąd).
- Rytuał w rozmowie nie jest testowany automatycznie. Weryfikacją jest pierwsze prawdziwe
  uruchomienie `/tydzien`.
- W testach i przykładach tylko wymyślone nazwy i ścieżki.

## Zakres wersji pierwszej

W zakresie: `collect`, `zrodla.example.yaml`, rozbudowany `tydzien.md`, kolumny id, termin
i kryterium w tabeli celów, kamienie miesięczne przy celach.

Poza zakresem: diffy w snapshocie, raport HTML, wywołanie API, automatyczne uruchamianie,
trendy między tygodniami, Zotero, przeglądy miesięczne i kwartalne (patrz „Następne kroki”).

Zależność `anthropic` z `pyproject.toml` przestaje być potrzebna i zostanie usunięta.

## Warunek wstępny (poza kodem)

Przed pierwszym `/tydzien`: ustalić cele na bieżący kwartał (id, termin, kryterium, kamienie
na najbliższe miesiące) w `kontekst.md` i wypełnić `zrodla.yaml`. Cele z poprzednich kwartałów
wygasły.

## Kiedy uznamy, że działa

- `/tydzien` przechodzi wszystkie kroki na prawdziwych danych.
- Przy każdym celu z ruchem jest odwołanie do konkretnego commita, notatki albo komentarza.
- Plan z poprzedniego tygodnia jest rozliczony punkt po punkcie.
- Log tygodnia da się przeczytać bez czatu.

## Następne kroki (po pierwszym miesiącu logów)

Decyzja o budowie zapada po ok. 4 prawdziwych przebiegach `/tydzien`, kiedy będzie
widać, czego w praktyce brakuje. Kierunek jest już ustalony:

- **`/miesiac`**: czyta logi tygodniowe z miesiąca i kamienie miesięczne, rozlicza kamienie
  (`[x]` / `[~]` / `[ ]`), proponuje kamienie na kolejny miesiąc do zatwierdzenia i zapisuje
  `logi/RRRR-MM.md` po zgodzie.
- **`/kwartal`**: czyta logi miesięczne, rozlicza cele kwartalne względem kryteriów
  „zrobione” i prowadzi ustalenie celów na kolejny kwartał.
- **`wfeed-chat collect --month RRRR-MM`**: ten sam snapshot dla okresu miesięcznego,
  dodawany razem z `/miesiac`. Kolektor nie zmienia modelu danych, zmienia się tylko okno czasowe.

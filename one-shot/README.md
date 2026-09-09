# wfeed — cotygodniowy feedback do własnych projektów

Raz w tygodniu zbiera ślady Twojej pracy z lokalnych repozytoriów git i katalogów
notatek, wysyła je do Claude i zwraca feedback: co ruszyło, co stoi, co warto zrobić
w przyszłym tygodniu — oraz rozliczenie planu sprzed tygodnia.

Nie jest to podsumowanie `git log`. Model dostaje **cel każdego projektu** i ocenia
tydzień przez jego pryzmat: 40 commitów z literówkami to nie jest tydzień pracy nad celem.

## Jak to działa

```
projects.yaml ──► collect ──► snapshot.json ──► analyze ──► feedback.json ──► report ──► .md + .html
                  (git,                          (Claude,
                   notatki)                       structured output)
```

Trzy warstwy są rozdzielone celowo:

- **collect** nie dotyka modelu — to czysta funkcja od stanu dysku do JSON-a. Da się
  ją testować, odtwarzać i przeglądać bez wydawania złotówki.
- **analyze** to jedyne miejsce, które rozmawia z API. Wynik jest wymuszony schematem
  (`output_format`), więc raport nigdy nie dostanie luźnego tekstu do sparsowania.
- **report** renderuje zapisane dane. Zmiana wyglądu nie wymaga ponownego pytania modelu.

Snapshoty zostają na dysku, więc feedback z tygodnia N+1 może rozliczyć plan z tygodnia N.

## Instalacja

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
```

Konfiguracja projektów (plik z Twoimi ścieżkami nie trafia do repo):

```bash
cp projects.example.yaml projects.yaml
```

Poświadczenia do API:

```bash
ant auth login          # albo: export ANTHROPIC_API_KEY=...
```

## Użycie

```bash
wfeed run                       # zbierz + przeanalizuj + zrenderuj bieżący tydzień
wfeed run --week last           # to samo dla poprzedniego tygodnia
wfeed collect                   # tylko zbieranie danych
wfeed analyze                   # tylko analiza zebranego snapshotu
wfeed report --no-llm           # raport z samych faktów, bez modelu
wfeed report --to ~/Documents/"Obsidian Vault"/Notatki   # kopia notatki do vaulta
wfeed show                      # które tygodnie są już zebrane
```

### Bez kredytów API

`wfeed analyze` woła model przez API i płaci za tokeny. Jeśli nie chcesz płacić,
ta sama droga rozpada się na dwa kroki z asystentem w czacie pośrodku:

```bash
wfeed brief                     # zapisuje brief/<tydzień>.brief.md
# …przekazujesz brief asystentowi, zapisujesz odpowiedź jako
#   brief/<tydzień>.feedback.json
wfeed ingest                    # waliduje schematem i zapisuje jak wynik z API
wfeed report
```

Brief zawiera instrukcję, schemat odpowiedzi z dopuszczalnymi wartościami pól
i komplet danych tygodnia. `ingest` sprawdza odpowiedź **tym samym modelem
pydantica**, którym API wymusza strukturę, więc obie drogi produkują identyczny
obiekt i renderer nie widzi między nimi różnicy. Katalog `brief/` jest w `.gitignore`.

Wybór tygodnia: `--week current` (domyślnie), `last`, `-3` (trzy tygodnie wstecz)
albo `2026-W37`. Tydzień jest tygodniem ISO: poniedziałek–niedziela.

Bez zainstalowanego skryptu: `.venv/bin/python -m wfeed …`.

## Konfiguracja

`projects.yaml` opisuje, co jest projektem i skąd czytać sygnały:

```yaml
projects:
  - name: Projekt badawczy
    goal: >
      Działający pipeline przetwarzania danych od surowego wejścia do wyników
      i artykuł opisujący metodę. Cel na kwartał: pierwsze wyniki na realnym zbiorze.
    repos:
      - path: ~/praca/pipeline
      - path: ~/praca/eksperymenty
    notes:
      - path: ~/praca/notatki-badawcze
```

Narzędzie nie wie nic o tym, na czym pracuje — wszystko przychodzi z `projects.yaml`,
który zostaje na Twoim dysku. W repozytorium jest wyłącznie neutralny przykład.

`goal` jest najważniejszym polem — bez niego model umie tylko podsumować ruch.
Ten sam katalog może być jednocześnie repozytorium i źródłem notatek: commity mówią
o tempie, notatki o kierunku.

Przydatne ustawienia w `settings`:

| klucz | znaczenie |
|---|---|
| `max_diff_bytes` | ile znaków diffa na projekt trafia do modelu (domyślnie 30 000) |
| `max_notes` | ile ruszonych notatek opisać na katalog |
| `effort` | głębokość rozumowania modelu (`low`…`max`) |
| `data_dir` / `out_dir` | gdzie lądują snapshoty i raporty |
| `context` | kto pracuje i w jakich realiach — trafia do promptu jako kontekst |

## Co narzędzie liczy jako sygnał

Poza oczywistymi commitami i churnem zbiera rzeczy, które zwykle umykają:

- **niezacommitowane pliki** — praca, która istnieje tylko na Twoim dysku,
- **commity niewypchnięte na zdalne repo** — praca, która istnieje tylko lokalnie,
- **dni od ostatniego commita** w projektach, w których w tym tygodniu była cisza,
- **otwarte checkboxy w całym katalogu notatek**, nie tylko w plikach ruszonych w tym
  tygodniu — długi ogon niedokończonych spraw rośnie niezależnie od bieżącej pracy,
- **próbkę diffa**, żeby feedback mógł dotyczyć kodu, a nie tylko statystyk.

Filtrowanie po dacie idzie po dacie **commitera**, nie autora — tak samo jak
`git log --since`. Po rebase liczy się moment, w którym praca wylądowała w drzewie.

## Koszt

Jedno uruchomienie `analyze` to około 40 tys. tokenów wejścia (przy `max_diff_bytes: 30000`
i sześciu projektach) i kilka tysięcy wyjścia. Stała instrukcja systemowa jest
cache'owana między tygodniami. Raport podaje zużycie tokenów w stopce, więc widać,
czy budżet nie ucieka.

Zbieranie i renderowanie są darmowe — `wfeed report --no-llm` daje pełne fakty bez API,
a ścieżka `brief` → `ingest` daje pełny feedback bez ani jednego zapytania do API.

## Testy

```bash
.venv/bin/python -m pytest
```

Testy kolektorów budują prawdziwe repozytorium git w `tmp_path`, więc sprawdzają
zachowanie gita, a nie atrapę. Testy analizy podstawiają klienta — nie wywołują API.

## Ograniczenia

- Diff jest obcinany do budżetu, więc model widzi fragment tygodnia i jest o tym
  poinformowany w prompcie. Przy bardzo dużych tygodniach warto podnieść `max_diff_bytes`.
- Aktywność notatek opiera się na czasie modyfikacji pliku. Przeniesienie pliku albo
  `git checkout` odświeży mtime i podniesie fałszywy alarm.
- Narzędzie czyta wyłącznie lokalne katalogi. Praca, której nie ma na dysku
  (komentarze w MR-ach, spotkania, maile), jest dla niego niewidzialna.

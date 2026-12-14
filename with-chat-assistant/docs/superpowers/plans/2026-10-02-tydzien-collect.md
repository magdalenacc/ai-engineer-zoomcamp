# Kolektor faktów `wfeed-chat collect` — plan implementacji

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** CLI `wfeed-chat collect`, które z `zrodla.yaml` i tygodnia ISO buduje `snapshot.json` z samymi faktami per cel, oraz rozbudowana komenda `/tydzien`, która z niego korzysta.

**Architecture:** Cztery niezależne moduły czystych funkcji: tydzień, konfiguracja, fakty z gita, fakty z notatek. Składa je `snapshot.py`, a `cli.py` jest cienką warstwą argparse. Nic nie woła modelu. Ocenę robi asystent w rozmowie, poza tym repo.

**Tech Stack:** Python 3.14, pydantic 2, PyYAML, `git` przez `subprocess`, pytest; środowisko, zależności i uruchamianie przez uv.

**Spec:** `docs/superpowers/specs/2026-10-02-tydzien-collect-design.md`

## Global Constraints

- `requires-python = ">=3.14"`, wersja przypięta w `.python-version` (`uv python pin 3.14`). Zależności runtime: tylko `pydantic>=2.7` i `PyYAML>=6.0` (`anthropic` usunąć).
- Całość przez uv: środowisko `uv sync`, uruchamianie `uv run`, zależności deweloperskie w `[dependency-groups]`, `uv.lock` w repo. Bez `uv pip`, bez `.venv/bin/...` i bez Pythona z Anacondy.
- Kod, przykłady i testy bez prywatnych nazw i ścieżek; tylko wymyślone (`prototyp-parsera`, `~/projekty/parser`).
- Tydzień = tydzień ISO, poniedziałek 00:00 do następnego poniedziałku 00:00, przedział `[od, do)`, w strefie lokalnej.
- Commity filtrowane po **dacie commitera** (`%cI`), nie autora.
- Commity zbierane ze **wszystkich gałęzi lokalnych i zdalnych** (`--branches --remotes`), nie tylko z HEAD. Nie `--all`, bo to wciąga `refs/stash`.
- Ścieżki z gita bez cytowania ósemkowego: `-c core.quotePath=false`, bo nazwy plików bywają polskie.
- Testy gita odizolowane od konfiguracji użytkowniczki: `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`.
- JSON zapisywany w UTF-8 z `ensure_ascii=False`: polskie tematy commitów mają być czytelne.
- Klucze snapshotu po polsku, zgodnie ze specyfikacją: `tydzien`, `od`, `do`, `cele`, `ostrzezenia`.
- Commity: tylko trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`, **bez** `Claude-Session`.
- Po każdym zadaniu: wpis w `JOURNAL.md` w formacie z jego nagłówka (Prompt / Co powstało / Decyzja / Poprawka).
- Wszystkie komendy z katalogu `course/with-chat-assistant`. Testy: `uv run pytest`.

## Review Focus

1. **Repo bez żadnego commita** (świeży `git init`): brak crasha, `dni_od_ostatniego_commita = null`, pusta lista commitów. Testy w zadaniach 3a i 3b.
2. **Commit ze strefą inną niż lokalna** (`+00:00` przy lokalnym `+02:00`) blisko granicy tygodnia: o przynależności decyduje moment w czasie, nie zapis godziny. Test w zadaniu 3a.
3. **Katalog notatek z ukrytymi podkatalogami** (`.git`, `.obsidian`) i plikami innymi niż `.md`: pomijane. Test w zadaniu 4.
4. **Ta sama ścieżka jako repo i jako notatki** jednego celu (spec to dopuszcza): obie sekcje wypełnione, bez ostrzeżeń o ścieżce (ostrzeżenie „brak upstreamu” jest w porządku). Test w zadaniu 5.
5. **Ścieżka w `zrodla.yaml` wskazująca plik zamiast katalogu**: ostrzeżenie, nie wyjątek. Test w zadaniu 5.
6. **Tydzień ze zmianą czasu** (W43 2026, 25.10 w `Europe/Warsaw`): `od` ma `+02:00`, `do` ma `+01:00`. Granic nie wolno liczyć stałym przesunięciem z `datetime.now()`. Test w zadaniu 1.
7. **Praca na gałęzi pobocznej przy innym HEAD**: commit się liczy i ma nazwę gałęzi. Test w zadaniu 3a.

---

### Task 1: Tydzień ISO i sprzątanie szkieletu

**Files:**
- Create: `src/wfeed_chat/week.py`
- Test: `tests/test_week.py`
- Delete: `tests/test_placeholder.py`
- Modify: `pyproject.toml` (usunąć `"anthropic>=1.0"` z `dependencies`; `requires-python = ">=3.14"`; `pytest` przenieść z `[project.optional-dependencies]` do `[dependency-groups] dev`)
- Create: `.python-version`, `uv.lock`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class Week: year: int; number: int; start: datetime; end: datetime` (aware, `end` wyłączny), property `label -> str` (`"2026-W40"`)
  - `parse_week(spec: str, today: date, tz: tzinfo | None = None) -> Week`, gdzie `tz=None` oznacza lokalną strefę systemu
  - `class WeekError(ValueError)`

- [ ] **Step 1: Środowisko**

Run: `uv python pin 3.14 && uv sync`
Expected: `.venv` na Pythonie 3.14 (`uv run python --version`), powstaje `uv.lock`, instalacja bez błędów (po zmianach w `pyproject.toml`).

- [ ] **Step 2: Napisz testy, które nie przechodzą**

```python
TZ = timezone(timedelta(hours=2))
TODAY = date(2026, 10, 2)  # czwartek, 2026-W40

def test_current():
    w = parse_week("current", TODAY, TZ)
    assert w.label == "2026-W40"
    assert w.start == datetime(2026, 9, 28, tzinfo=TZ)
    assert w.end == datetime(2026, 10, 5, tzinfo=TZ)

def test_last_and_relative():
    assert parse_week("last", TODAY, TZ).label == "2026-W39"
    assert parse_week("-3", TODAY, TZ).label == "2026-W37"

def test_explicit():
    assert parse_week("2026-W01", TODAY, TZ).start == datetime(2025, 12, 29, tzinfo=TZ)

def test_year_boundary_relative():
    assert parse_week("last", date(2027, 1, 5), TZ).label == "2026-W53"

def test_dst_change_week():
    waw = ZoneInfo("Europe/Warsaw")
    w = parse_week("2026-W43", TODAY, waw)
    assert w.start.utcoffset() == timedelta(hours=2)
    assert w.end.utcoffset() == timedelta(hours=1)
    assert w.end - w.start == timedelta(days=7, hours=1)   # tydzień ma 169 godzin

@pytest.mark.parametrize("bad", ["", "W40", "2026-W54", "+1", "next"])
def test_invalid(bad):
    with pytest.raises(WeekError):
        parse_week(bad, TODAY, TZ)
```

- [ ] **Step 3: Uruchom i potwierdź porażkę**

Run: `uv run pytest tests/test_week.py -v`
Expected: FAIL, `ModuleNotFoundError: wfeed_chat.week`

- [ ] **Step 4: Zaimplementuj `parse_week` i `Week` w `src/wfeed_chat/week.py`**

Przesunięcia liczone przez `date.fromisocalendar` i `timedelta(weeks=n)`. Walidacja `RRRR-Wnn` przez `fromisocalendar`, który rzuca `ValueError`; zamienić go na `WeekError`.

Granice liczone **osobno dla każdej daty**, a nie jako `start + 7 dni`. Przy `tz` podanym: `datetime.combine(d, time(), tzinfo=tz)` (działa z `ZoneInfo`). Przy `tz=None`: `datetime.combine(d, time()).astimezone()`, co daje przesunięcie obowiązujące w danym dniu.

- [ ] **Step 5: Uruchom testy**

Run: `uv run pytest -v`
Expected: wszystkie PASS.

- [ ] **Step 6: Commit**

```bash
git rm tests/test_placeholder.py
git add pyproject.toml .python-version uv.lock src/wfeed_chat/week.py tests/test_week.py JOURNAL.md
git commit -m "Tydzień ISO jako przedział [od, do) w lokalnej strefie"
```

---

### Task 2: Konfiguracja źródeł (`zrodla.yaml`)

**Files:**
- Create: `src/wfeed_chat/config.py`
- Create: `zrodla.example.yaml`
- Modify: `.gitignore` (dodać `zrodla.yaml`, usunąć nieaktualne `projects.yaml`, `out/`, `data/`)
- Test: `tests/test_config.py`

**Interfaces:**
- Produces:
  - `class GoalSources(BaseModel): repos: list[Path] = []; notes: list[Path] = []` z `extra="forbid"`; ścieżki rozwijane przez `os.path.expandvars` + `expanduser` w walidatorze
  - `class Sources(BaseModel): cele: dict[str, GoalSources]` z `extra="forbid"`, `cele` wymagane i niepuste
  - `load_sources(path: Path) -> Sources`
  - `class ConfigError(Exception)`: komunikat zawiera nazwę pliku i ścieżkę do błędnego pola (np. `cele.prototyp-parsera.repo`)

- [ ] **Step 1: Napisz testy, które nie przechodzą**

```python
def test_loads_and_expands_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    f = write(tmp_path, "cele:\n  prototyp-parsera:\n    repos: [~/projekty/parser]\n")
    s = load_sources(f)
    assert s.cele["prototyp-parsera"].repos == [tmp_path / "projekty/parser"]
    assert s.cele["prototyp-parsera"].notes == []

def test_unknown_key_names_location(tmp_path):
    f = write(tmp_path, "cele:\n  prototyp-parsera:\n    repo: [~/x]\n")
    with pytest.raises(ConfigError, match=r"prototyp-parsera.*repo"):
        load_sources(f)

@pytest.mark.parametrize("text", ["", "projects: []\n", "cele: {}\n", "cele: [1, 2]\n", ":\n- ["])
def test_invalid_files(tmp_path, text):
    with pytest.raises(ConfigError, match="zrodla.yaml"):   # komunikat wskazuje plik
        load_sources(write(tmp_path, text))

def test_missing_config_file(tmp_path):
    with pytest.raises(ConfigError, match="brak.yaml"):
        load_sources(tmp_path / "brak.yaml")

def test_missing_paths_are_not_config_errors(tmp_path):
    f = write(tmp_path, "cele:\n  a:\n    notes: [/nie/istnieje]\n")
    assert load_sources(f).cele["a"].notes == [Path("/nie/istnieje")]

def test_example_file_is_valid():
    load_sources(Path(__file__).parent.parent / "zrodla.example.yaml")
```

(`write(tmp_path, text) -> Path` to lokalny helper zapisujący `zrodla.yaml`.)

- [ ] **Step 2: Uruchom i potwierdź porażkę**

Run: `uv run pytest tests/test_config.py -v`
Expected: FAIL, `ModuleNotFoundError: wfeed_chat.config`

- [ ] **Step 3: Zaimplementuj `config.py` i `zrodla.example.yaml`**

Błąd YAML (`yaml.YAMLError`), `ValidationError` i `OSError` przy czytaniu pliku zamienić na `ConfigError`. Pusty plik (`safe_load` zwraca `None`) też daje `ConfigError`. Dla `ValidationError` lokalizacja pochodzi z `err["loc"]` połączonego kropkami. Przykład: dwa cele z wymyślonymi nazwami jak w specyfikacji (`prototyp-parsera` z repo i notatkami, `artykul-metoda` tylko z notatkami).

- [ ] **Step 4: Uruchom testy**

Run: `uv run pytest -v`
Expected: wszystkie PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wfeed_chat/config.py zrodla.example.yaml .gitignore tests/test_config.py JOURNAL.md
git commit -m "Konfiguracja źródeł: cel → repo i notatki, walidacja z miejscem błędu"
```

---

### Task 3a: Commity tygodnia z repozytorium git

**Files:**
- Create: `src/wfeed_chat/git_facts.py`
- Create: `tests/conftest.py` (fixture'y do budowy repo)
- Test: `tests/test_git_facts.py`

**Interfaces:**
- Consumes: `Week` (Task 1)
- Produces:
  - `class Commit(BaseModel): data: datetime; temat: str; plikow: int; galaz: str`, gdzie `galaz` to ref, przez który commit został osiągnięty (`%S`), bez prefiksu `refs/heads/` (zdalne zostają jako `origin/...`)
  - `class RepoFacts(BaseModel): sciezka: str; commity: list[Commit]` (pola stanu lokalnego dochodzą w Task 3b)
  - `collect_repo(path: Path, week: Week, now: datetime) -> tuple[RepoFacts | None, list[str]]`: drugi element to opisy problemów po polsku; `None` gdy ścieżka nie istnieje albo nie jest repo. `now` jeszcze nieużywane, potrzebne w Task 3b; sygnatura od razu docelowa, żeby Task 3b nie zmieniał wywołań.
- Fixture'y w `conftest.py`, używane też w Task 3b i Task 5:
  - autouse: `monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")` i `GIT_CONFIG_NOSYSTEM=1`, żeby globalny gpgsign czy hooki nie psuły testów
  - `git_repo(tmp_path) -> Path`: `git init -b main` z ustawionym `user.name`/`user.email`
  - `commit(repo: Path, message: str, when: str, files: dict[str, str], author_when: str | None = None) -> None`: `when` w ISO 8601 jako `GIT_COMMITTER_DATE`, `author_when or when` jako `GIT_AUTHOR_DATE`

- [ ] **Step 1: Napisz testy, które nie przechodzą**

`WEEK = parse_week("2026-W40", date(2026, 10, 2), TZ)`, `NOW = datetime(2026, 10, 4, 12, tzinfo=TZ)`, `TZ = +02:00`.

```python
def test_week_boundaries(git_repo):
    commit(git_repo, "poprzedni tydzień", "2026-09-27T23:59:00+02:00", {"a.txt": "1"})
    commit(git_repo, "Zażółć gęślą", "2026-09-28T00:00:00+02:00", {"a.txt": "2", "b.txt": "x"})
    commit(git_repo, "niedziela wieczór", "2026-10-04T23:59:00+02:00", {"a.txt": "3"})
    commit(git_repo, "następny tydzień", "2026-10-05T00:00:00+02:00", {"a.txt": "4"})
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert sorted(c.temat for c in facts.commity) == ["Zażółć gęślą", "niedziela wieczór"]
    assert {c.temat: c.plikow for c in facts.commity}["Zażółć gęślą"] == 2
    assert all(c.galaz == "main" for c in facts.commity)

def test_committer_date_not_author_date(git_repo):
    # napisany w poprzednim tygodniu, przerebase'owany w tym → liczy się
    commit(git_repo, "po rebase", "2026-09-30T10:00:00+02:00", {"a.txt": "1"},
           author_when="2026-09-20T10:00:00+02:00")
    # odwrotnie: autor w tym tygodniu, commiter w następnym → nie liczy się
    commit(git_repo, "commit później", "2026-10-06T10:00:00+02:00", {"a.txt": "2"},
           author_when="2026-09-30T10:00:00+02:00")
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert [c.temat for c in facts.commity] == ["po rebase"]

def test_side_branch_counts(git_repo):
    commit(git_repo, "baza", "2026-09-20T10:00:00+02:00", {"a.txt": "1"})
    run(["git", "-C", git_repo, "switch", "-c", "eksperyment"])
    commit(git_repo, "na boku", "2026-09-30T10:00:00+02:00", {"b.txt": "1"})
    run(["git", "-C", git_repo, "switch", "main"])
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert [(c.temat, c.galaz) for c in facts.commity] == [("na boku", "eksperyment")]

def test_other_timezone_at_boundary(git_repo):
    # 2026-09-27T22:30Z == 2026-09-28T00:30+02:00 → w tygodniu
    commit(git_repo, "z UTC", "2026-09-27T22:30:00+00:00", {"a.txt": "1"})
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert [c.temat for c in facts.commity] == ["z UTC"]

def test_empty_repo(git_repo):
    facts, _ = collect_repo(git_repo, WEEK, NOW)   # bez crasha
    assert facts.commity == []

def test_not_a_repo_and_missing(tmp_path):
    assert collect_repo(tmp_path, WEEK, NOW) == (None, ["to nie jest repozytorium git"])
    assert collect_repo(tmp_path / "brak", WEEK, NOW) == (None, ["ścieżka nie istnieje"])
```

- [ ] **Step 2: Uruchom i potwierdź porażkę**

Run: `uv run pytest tests/test_git_facts.py -v`
Expected: FAIL, `ModuleNotFoundError: wfeed_chat.git_facts`

- [ ] **Step 3: Zaimplementuj `collect_repo` w `src/wfeed_chat/git_facts.py`**

Komendy przez `subprocess.run(["git", "-c", "core.quotePath=false", "-C", path, ...], capture_output=True, text=True)`. Najpierw `git rev-parse --git-dir`: niepowodzenie daje problem „to nie jest repozytorium git”.

Commity: `git log --branches --remotes --source --since=<od - 1 dzień> --format=%x1e%cI%x1f%S%x1f%s --name-only`, a potem filtr w Pythonie `week.start <= data < week.end`. Margines dnia łapie różnice stref, ostateczny filtr jest dokładny. `git log` sam usuwa duplikaty commitów osiągalnych z kilku gałęzi. Z `%S` zdjąć `refs/heads/` i `refs/remotes/`. W pustym repo żaden ref nie pasuje, `git log` wraca do HEAD i kończy się kodem 128. Wtedy pusta lista, bez problemu.

- [ ] **Step 4: Uruchom testy**

Run: `uv run pytest -v`
Expected: wszystkie PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wfeed_chat/git_facts.py tests/conftest.py tests/test_git_facts.py JOURNAL.md
git commit -m "Fakty z gita: commity tygodnia po dacie commitera ze wszystkich gałęzi"
```

---

### Task 3b: Stan lokalny repozytorium git

**Files:**
- Modify: `src/wfeed_chat/git_facts.py`
- Test: `tests/test_git_facts.py` (dopisać testy)

**Interfaces:**
- Consumes: `collect_repo`, `RepoFacts`, fixture'y z `conftest.py` (Task 3a)
- Produces: `RepoFacts` rozszerzone o `niezacommitowane: list[str]; niewypchniete: int | None; dni_od_ostatniego_commita: int | None`; nowy problem „brak upstreamu — nie wiadomo, co jest niewypchnięte”

- [ ] **Step 1: Napisz testy, które nie przechodzą**

Te same `WEEK`, `NOW`, `TZ` co w Task 3a.

```python
def test_no_upstream_is_a_problem(git_repo):
    commit(git_repo, "jedyny", "2026-09-30T10:00:00+02:00", {"a.txt": "1"})
    facts, problems = collect_repo(git_repo, WEEK, NOW)
    assert facts.niewypchniete is None
    assert problems == ["brak upstreamu — nie wiadomo, co jest niewypchnięte"]

def test_days_since_counts_all_branches(git_repo):
    commit(git_repo, "baza", "2026-09-20T10:00:00+02:00", {"a.txt": "1"})
    run(["git", "-C", git_repo, "switch", "-c", "eksperyment"])
    commit(git_repo, "na boku", "2026-09-30T10:00:00+02:00", {"b.txt": "1"})
    run(["git", "-C", git_repo, "switch", "main"])
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert facts.dni_od_ostatniego_commita == 4   # z gałęzi pobocznej, nie z HEAD

def test_uncommitted_and_days_since(git_repo):
    commit(git_repo, "stary", "2026-09-30T10:00:00+02:00", {"a.txt": "1"})
    (git_repo / "zażółć.md").write_text("x")
    run(["git", "-C", git_repo, "mv", "a.txt", "b.txt"])
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert sorted(facts.niezacommitowane) == ["b.txt", "zażółć.md"]   # bez \305\274, nowa nazwa po mv
    assert facts.dni_od_ostatniego_commita == 4

def test_unpushed_against_local_remote(git_repo, tmp_path):
    commit(git_repo, "wypchnięty", "2026-09-29T10:00:00+02:00", {"a.txt": "1"})
    origin = tmp_path / "origin.git"
    run(["git", "init", "--bare", origin]); run(["git", "-C", git_repo, "remote", "add", "origin", origin])
    run(["git", "-C", git_repo, "push", "-u", "origin", "HEAD"])
    commit(git_repo, "lokalny 1", "2026-09-30T10:00:00+02:00", {"a.txt": "2"})
    commit(git_repo, "lokalny 2", "2026-10-01T10:00:00+02:00", {"a.txt": "3"})
    facts, problems = collect_repo(git_repo, WEEK, NOW)
    assert facts.niewypchniete == 2 and problems == []

def test_empty_repo_local_state(git_repo):
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert facts.dni_od_ostatniego_commita is None and facts.niezacommitowane == []
```

- [ ] **Step 2: Uruchom i potwierdź porażkę**

Run: `uv run pytest tests/test_git_facts.py -v`
Expected: FAIL na nowych testach (brak pól w `RepoFacts`); testy z Task 3a nadal PASS.

- [ ] **Step 3: Rozszerz `collect_repo`**

Te same zasady wywołania gita co w Task 3a:
- niezacommitowane: `git status --porcelain=v1 -z`. Rekordy rozdzielone `\0`, ścieżka bez trzyznakowego prefiksu. Przy `R`/`C` następny rekord to stara nazwa i trzeba go pominąć.
- niewypchnięte: `git rev-list --count @{u}..HEAD`. Niezerowy kod wyjścia daje `None` i problem z testu.
- ostatni commit: `git for-each-ref --sort=-committerdate --count=1 --format=%(committerdate:iso-strict) refs/heads refs/remotes`. Pusty wynik (puste repo) daje `None`, bez problemu.
- `dni_od_ostatniego_commita = (now - data).days`.

- [ ] **Step 4: Uruchom testy**

Run: `uv run pytest -v`
Expected: wszystkie PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wfeed_chat/git_facts.py tests/test_git_facts.py JOURNAL.md
git commit -m "Fakty z gita: niezacommitowane, niewypchnięte, dni od ostatniego commita"
```

---

### Task 4: Fakty z katalogu notatek

**Files:**
- Create: `src/wfeed_chat/note_facts.py`
- Test: `tests/test_note_facts.py`

**Interfaces:**
- Consumes: `Week` (Task 1)
- Produces:
  - `class NoteChange(BaseModel): sciezka: str; tytul: str`, gdzie `sciezka` jest względna do katalogu notatek
  - `class NotesFacts(BaseModel): sciezka: str; zmienione: list[NoteChange]; otwarte_checkboxy: int`
  - `collect_notes(path: Path, week: Week) -> tuple[NotesFacts | None, list[str]]`: problemy `"ścieżka nie istnieje"`, `"to nie jest katalog"`

- [ ] **Step 1: Napisz testy, które nie przechodzą**

```python
def test_changed_in_week_with_titles(tmp_path):
    note(tmp_path, "a.md", "# Plan badań\n- [ ] krok\n", mtime="2026-09-30T12:00:00+02:00")
    note(tmp_path, "sub/b.md", "bez nagłówka\n", mtime="2026-09-29T08:00:00+02:00")
    note(tmp_path, "stara.md", "# Stara\n- [ ] x\n- [x] y\n", mtime="2026-09-01T12:00:00+02:00")
    facts, problems = collect_notes(tmp_path, WEEK)
    assert sorted((n.sciezka, n.tytul) for n in facts.zmienione) == [("a.md", "Plan badań"), ("sub/b.md", "b")]
    assert facts.otwarte_checkboxy == 2   # z całego katalogu, nie tylko zmienionych
    assert problems == []

def test_skips_hidden_dirs_and_non_markdown(tmp_path):
    note(tmp_path, ".obsidian/workspace.md", "- [ ] x", mtime="2026-09-30T12:00:00+02:00")
    note(tmp_path, ".git/x.md", "- [ ] x", mtime="2026-09-30T12:00:00+02:00")
    note(tmp_path, "obraz.png", "- [ ] x", mtime="2026-09-30T12:00:00+02:00")
    facts, _ = collect_notes(tmp_path, WEEK)
    assert facts.zmienione == [] and facts.otwarte_checkboxy == 0

def test_indented_checkboxes_count(tmp_path):
    note(tmp_path, "a.md", "  - [ ] wcięty\n* [ ] gwiazdka\n- [X] zrobione\n", mtime="2026-09-01T00:00:00+02:00")
    assert collect_notes(tmp_path, WEEK)[0].otwarte_checkboxy == 2

def test_missing_and_file(tmp_path):
    (tmp_path / "plik.md").write_text("x")
    assert collect_notes(tmp_path / "brak", WEEK) == (None, ["ścieżka nie istnieje"])
    assert collect_notes(tmp_path / "plik.md", WEEK) == (None, ["to nie jest katalog"])
```

(`note(root, rel, text, mtime)` to lokalny helper: tworzy plik i ustawia `os.utime`.)

- [ ] **Step 2: Uruchom i potwierdź porażkę**

Run: `uv run pytest tests/test_note_facts.py -v`
Expected: FAIL, `ModuleNotFoundError: wfeed_chat.note_facts`

- [ ] **Step 3: Zaimplementuj `collect_notes` w `src/wfeed_chat/note_facts.py`**

`os.walk` z usuwaniem z `dirs` nazw zaczynających się od `.`; tylko `*.md`. Checkbox to regex `^\s*[-*] \[ \]` z flagą `re.MULTILINE` (bez niej liczyłby tylko pierwszą linię pliku). Tytuł to pierwsza linia zaczynająca się od `# `, w przeciwnym razie `Path.stem`. Pliki czytane z `errors="replace"`.

- [ ] **Step 4: Uruchom testy**

Run: `uv run pytest -v`
Expected: wszystkie PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wfeed_chat/note_facts.py tests/test_note_facts.py JOURNAL.md
git commit -m "Fakty z notatek: zmienione w tygodniu i otwarte checkboxy"
```

---

### Task 5: Snapshot i CLI `collect`

**Files:**
- Create: `src/wfeed_chat/snapshot.py`, `src/wfeed_chat/cli.py`
- Test: `tests/test_snapshot.py`, `tests/test_cli.py`
- Modify: `README.md`: sekcje „Uruchomienie” i nowa „Użycie”; specyfikację z README zostawić, dopisać pod nią odsyłacz do `docs/superpowers/specs/2026-10-02-tydzien-collect-design.md` z jednym zdaniem, że zakres się zmienił

**Interfaces:**
- Consumes: `Week`, `parse_week`, `WeekError` (1); `Sources`, `load_sources`, `ConfigError` (2); `collect_repo`, `RepoFacts` (3a, 3b); `collect_notes`, `NotesFacts` (4)
- Produces:
  - `class Ostrzezenie(BaseModel): cel: str; sciezka: str; problem: str`
  - `class GoalFacts(BaseModel): repos: list[RepoFacts]; notatki: list[NotesFacts]`
  - `class Snapshot(BaseModel): tydzien: str; od: datetime; do: datetime; wygenerowano: datetime; cele: dict[str, GoalFacts]; ostrzezenia: list[Ostrzezenie]`
  - `build_snapshot(sources: Sources, week: Week, now: datetime) -> Snapshot`
  - `main(argv: list[str] | None = None) -> int`, podkomenda `collect --config PATH --week SPEC [--out PATH]`; `--week` domyślnie `current`; bez `--out` JSON na stdout; z `--out` tworzy katalogi nadrzędne i wypisuje ścieżkę. Kody wyjścia: `0` (także z ostrzeżeniami), `2` dla `ConfigError`/`WeekError` z komunikatem na stderr.

- [ ] **Step 1: Napisz testy, które nie przechodzą**

```python
# test_snapshot.py
def test_groups_by_goal_and_collects_warnings(git_repo, tmp_path):
    commit(git_repo, "praca", "2026-09-30T10:00:00+02:00", {"n.md": "# N\n"})
    plik = tmp_path / "plik.txt"; plik.write_text("x")
    sources = Sources(cele={
        "prototyp-parsera": GoalSources(repos=[git_repo], notes=[git_repo]),   # ta sama ścieżka
        "artykul-metoda": GoalSources(notes=[plik, tmp_path / "brak"]),
    })
    snap = build_snapshot(sources, WEEK, NOW)
    p = snap.cele["prototyp-parsera"]
    assert len(p.repos) == 1 and len(p.notatki) == 1
    assert snap.cele["artykul-metoda"].notatki == []
    assert {(o.cel, o.problem) for o in snap.ostrzezenia} >= {
        ("artykul-metoda", "to nie jest katalog"),
        ("artykul-metoda", "ścieżka nie istnieje"),
    }
    assert not any(o.cel == "prototyp-parsera" and "katalog" in o.problem for o in snap.ostrzezenia)

# test_cli.py
def test_collect_writes_utf8_json(tmp_path, git_repo):
    commit(git_repo, "Zażółć", "<teraz w bieżącym tygodniu>", {"a": "1"})
    cfg = write_cfg(tmp_path, {"cel": {"repos": [str(git_repo)]}})
    out = tmp_path / "logi/snapshots/x.json"
    assert main(["collect", "--config", str(cfg), "--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "Zażółć" in text                     # bez \u escape
    assert json.loads(text)["cele"]["cel"]["repos"][0]["commity"][0]["temat"] == "Zażółć"

def test_bad_config_exit_2(tmp_path, capsys):
    cfg = tmp_path / "z.yaml"; cfg.write_text("cele:\n  a:\n    repo: []\n")
    assert main(["collect", "--config", str(cfg)]) == 2
    assert "repo" in capsys.readouterr().err

def test_bad_week_exit_2(tmp_path):
    cfg = write_cfg(tmp_path, {"a": {}})
    assert main(["collect", "--config", str(cfg), "--week", "next"]) == 2
```

W `test_collect_writes_utf8_json` datę commita brać z `datetime.now().astimezone()`, żeby trafiła w `--week current`.

- [ ] **Step 2: Uruchom i potwierdź porażkę**

Run: `uv run pytest tests/test_snapshot.py tests/test_cli.py -v`
Expected: FAIL, `ModuleNotFoundError`

- [ ] **Step 3: Zaimplementuj `snapshot.py` i `cli.py`**

Serializacja: `json.dumps(snap.model_dump(mode="json"), ensure_ascii=False, indent=2)`. `cli.main` woła `parse_week(spec, date.today())` i `build_snapshot(..., datetime.now().astimezone())`.

- [ ] **Step 4: Uruchom całość i sprawdź ręcznie**

Run: `uv run pytest -v`
Expected: wszystkie PASS.

Run: `uv run wfeed-chat collect --config zrodla.example.yaml --week last`
Expected: kod 0, JSON na stdout, ostrzeżenia `ścieżka nie istnieje` dla wymyślonych ścieżek.

Sprawdzenie na prawdziwym repo (każde tak/nie). Tymczasowa konfiguracja poza repo, np. w katalogu tymczasowym, z jednym celem `kurs` i `repos: [~/kursy/ai-engineer-zoomcamp/course]` (repo publiczne, nic prywatnego):

Run: `uv run wfeed-chat collect --config <tymczasowy>.yaml --week last`
- [ ] lista commitów zgadza się z `git -C ~/kursy/ai-engineer-zoomcamp/course log --branches --remotes --since=... --until=...` za ten sam tydzień (po dacie commitera);
- [ ] `niewypchniete` i `niezacommitowane` zgadzają się z `git status` w tym repo;
- [ ] nazwy gałęzi i polskie znaki w tematach są czytelne, bez `\u` i `\305`.

Rozbieżność to błąd do naprawy w tym zadaniu, zanim powstanie commit. Wynik sprawdzenia trafia do wpisu w `JOURNAL.md`.

- [ ] **Step 5: Commit**

```bash
git add src/wfeed_chat/snapshot.py src/wfeed_chat/cli.py tests/test_snapshot.py tests/test_cli.py README.md JOURNAL.md
git commit -m "wfeed-chat collect: snapshot faktów per cel z ostrzeżeniami"
```

---

### Task 6: `/tydzien` w prywatnym katalogu asystenta

Poza tym repo: pliki w prywatnym katalogu asystenta (dalej `$ASYSTENT`, prawdziwą ścieżkę zna osoba wykonująca), który nie ma remote'a. **Nic stąd nie trafia do repo kursu.**
Zgodnie z `$ASYSTENT/CLAUDE.md` każda zmiana jest pokazywana jako diff i zapisywana dopiero po zgodzie użytkowniczki.

**Files:**
- Modify: `$ASYSTENT/.claude/commands/tydzien.md`
- Create: `$ASYSTENT/zrodla.yaml` (szkielet z id celów, ścieżki wypełnia użytkowniczka)
- Create: `$ASYSTENT/logi/snapshots/` (katalog)

**Interfaces:**
- Consumes: `wfeed-chat collect --config $ASYSTENT/zrodla.yaml --week <spec> --out $ASYSTENT/logi/snapshots/<RRRR-Wnn>.json` (Task 5)

**Kryteria akceptacji** (sprawdzane przy pierwszym prawdziwym `/tydzien`, każde tak/nie):
- [ ] Każdy punkt w sekcji „Plan na …” kończy się id celu w nawiasie, np. `(prototyp-parsera)`, albo `(inne)`, gdy nie dotyczy żadnego celu. Id jest jednym z kluczy `zrodla.yaml`.
- [ ] W kroku 5 przy celu, który miał zrobiony punkt planu (`[x]` lub `[~]`), asystent wymienia ten punkt obok ruchu z danych.
- [ ] Cel bez ruchu w danych, ale ze zrobionym punktem planu, nie trafia do linijki „bez ruchu”.
- [ ] Niezrobione punkty (`[ ]` i `[~]`) nie przechodzą same do kolejnego planu. W kroku 6 asystent wymienia je i przy każdym pyta: przenieść, zmienić czy porzucić.
- [ ] Punkt, który jest niezrobiony trzeci tydzień z rzędu, asystent nazywa wprost („trzeci tydzień w planie”), bez oceny i bez sugerowania powodu.
- [ ] Plan z poprzedniego tygodnia jest rozliczony punkt po punkcie; przy każdym celu z ruchem jest odwołanie do konkretnego commita, notatki albo komentarza.
- [ ] Log tygodnia da się przeczytać bez czatu, a zapis nastąpił dopiero po zgodzie.
- [ ] Na liście zmienionych notatek są tylko te, które naprawdę zmieniałam w tym tygodniu. Zmianę wykrywa data modyfikacji pliku (Task 4), a tę ruszają też synchronizacja, `git pull` i kopiowanie. Jeśli lista zawiera notatki bez mojej pracy, to sygnał do zmiany metody, nie błąd Task 4.

**Poza zakresem:** termin i właściciel przy punkcie planu, priorytety punktów, automatyczne liczenie, ile tygodni punkt wisi (asystent czyta poprzednie logi sam).

- [ ] **Step 1: Zainstaluj CLI tak, żeby było widoczne spoza venv**

Run: `uv tool install --python 3.14 --editable ~/kursy/ai-engineer-zoomcamp/course/with-chat-assistant`
Expected: `wfeed-chat --help` działa z dowolnego katalogu.

- [ ] **Step 2: Przepisz `tydzien.md` według kroków 1–7 ze specyfikacji (sekcja „Składniki”, punkt 4)**

Zachować frontmatter `description` i ton z obecnej wersji (bez oceny, po jednym pytaniu). Do zawarcia:
- dokładna komenda z Interfaces;
- czytanie najnowszego `logi/RRRR-Wnn.md` przed bieżącym tygodniem;
- skrót przy energii 1–2;
- format logu ze specyfikacji, sekcja „logi/RRRR-Wnn.md”;
- sprawdzenie zgodności id celów: `zrodla.yaml` ↔ tabela w `kontekst.md`;
- rozliczanie z najbliższego kamienia miesięcznego;
- id celu w nawiasie przy każdym punkcie planu i decyzja użytkowniczki o każdym niezrobionym punkcie (patrz „Kryteria akceptacji”).

- [ ] **Step 3: Pokaż diff użytkowniczce, zapisz po zgodzie**

- [ ] **Step 4: Próba na sucho**

Run: `wfeed-chat collect --config $ASYSTENT/zrodla.yaml --week last`
Expected: kod 0. Cel bez wypełnionych ścieżek jest poprawny (Task 2: `repos` i `notes` domyślnie puste) i ma puste listy faktów. Kod 2 z czytelnym komunikatem, a nie traceback, tylko przy błędzie w pliku (nieznany klucz, zły typ, zły YAML).

- [ ] **Step 5: Wpis w `JOURNAL.md` (repo kursu), bez prywatnych ścieżek, i commit dziennika**

```bash
git add JOURNAL.md
git commit -m "Dziennik: podpięcie kolektora pod tygodniowy rytuał"
```

---

## Poza tym planem

- **Cele na bieżący kwartał z kamieniami miesięcznymi w `kontekst.md`** i ścieżki w `zrodla.yaml`: osobna rozmowa z użytkowniczką, warunek pierwszego prawdziwego `/tydzien`.
- `/miesiac`, `/kwartal` i `collect --month`: sekcja „Następne kroki” w specyfikacji, po około 4 tygodniach logów.

# ai-engineer-zoomcamp — course

Materiał kursowy z AI Engineer Zoomcamp. Trzy katalogi, każdy samodzielny.

| Katalog | Co to jest |
|---|---|
| [`one-shot/`](one-shot) | Narzędzie do cotygodniowego feedbacku do własnych projektów, zbudowane w jednej sesji z pełną specyfikacją z góry. Działa. |
| [`with-chat-assistant/`](with-chat-assistant) | To samo zadanie budowane iteracyjnie, w dialogu z asystentem. Wraz z dziennikiem decyzji. |
| [`homework/`](homework) | Zadania domowe, moduł po module. |

## Po co porównanie one-shot vs iteracyjnie

Dwa pierwsze katalogi rozwiązują to samo zadanie różnymi metodami. Startują z tej samej
specyfikacji i tego samego środowiska: te same repozytoria git, te same katalogi notatek,
ten sam model. Jeśli wyniki się różnią, różnica pochodzi z metody prowadzenia pracy,
a nie z zadania.

Wnioski z porównania lądują w [`with-chat-assistant/README.md`](with-chat-assistant/README.md),
a przebieg — w [`with-chat-assistant/JOURNAL.md`](with-chat-assistant/JOURNAL.md).

## Projekt zaliczeniowy

Jest w osobnym repozytorium, bo żyje dalej po kursie:
[notes-consistency-checker](https://github.com/magdalenacc/notes-consistency-checker).

## Każdy katalog jest samodzielny

Osobne `pyproject.toml`, osobne środowisko, osobne testy. Nic nie importuje się
między katalogami — dzielą specyfikację, nie kod.

```bash
cd one-shot
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
cp projects.example.yaml projects.yaml
.venv/bin/python -m pytest
```

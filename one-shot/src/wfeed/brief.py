"""Ścieżka bez API: brief do pliku, feedback z powrotem do pliku.

`analyze.py` woła model przez API i płaci za tokeny. Ten moduł robi to samo
rozdzielone na dwa kroki, między które wchodzi człowiek albo asystent w czacie:

    wfeed brief    → brief/<tydzień>.brief.md      (kontekst + schemat odpowiedzi)
    …asystent czyta brief i zapisuje JSON…
    wfeed ingest   → data/<tydzień>.feedback.json  (po walidacji schematem)

Schemat jest ten sam, którym `analyze.py` wymusza odpowiedź przez API, więc obie
drogi produkują dokładnie ten sam obiekt i renderer nie widzi różnicy.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Literal, get_args, get_origin

from pydantic import BaseModel, ValidationError

from wfeed.config import Settings
from wfeed.digest import build as build_digest
from wfeed.feedback import FeedbackRun, ProjectFeedback, WeeklyFeedback
from wfeed.snapshot import WeekSnapshot

MANUAL_MODEL_LABEL = "asystent (bez API)"


class IngestError(RuntimeError):
    pass


def _type_name(annotation) -> str:
    """Czytelna nazwa typu do przewodnika po polach."""
    origin = get_origin(annotation)
    if origin is list:
        return f"lista {_type_name(get_args(annotation)[0])}"
    if origin is Literal:
        # Dopuszczalne wartości muszą być widoczne — inaczej asystent je zgaduje.
        return "jedno z: " + " | ".join(f'"{a}"' for a in get_args(annotation))
    if hasattr(annotation, "__name__"):
        if annotation.__name__ in {"str", "int", "float", "bool"}:
            return {"str": "tekst", "int": "liczba", "float": "liczba", "bool": "prawda/fałsz"}[annotation.__name__]
        return annotation.__name__
    args = get_args(annotation)
    if args:  # Literal — pokaż dopuszczalne wartości
        return " | ".join(f'"{a}"' for a in args)
    return str(annotation)


def _field_guide(model: type[BaseModel], indent: str = "") -> list[str]:
    lines = []
    for name, info in model.model_fields.items():
        annotation = info.annotation
        inner = get_args(annotation)[0] if get_origin(annotation) is list else annotation
        lines.append(
            f"{indent}- `{name}` ({_type_name(annotation)})"
            + (f" — {info.description}" if info.description else "")
        )
        if isinstance(inner, type) and issubclass(inner, BaseModel):
            lines.extend(_field_guide(inner, indent + "  "))
    return lines


def build(snapshot: WeekSnapshot, settings: Settings, previous: FeedbackRun | None = None) -> str:
    """Brief w markdownie: instrukcja, schemat odpowiedzi, dane tygodnia."""
    from wfeed.analyze import SYSTEM_PROMPT

    target = f"{snapshot.week}.feedback.json"
    return "\n".join([
        f"# Brief do feedbacku — tydzień {snapshot.week}",
        "",
        "Ten plik zastępuje wywołanie API. Przeczytaj go w całości, a potem zapisz",
        f"odpowiedź jako **`{target}`** w tym samym katalogu i uruchom `wfeed ingest`.",
        "",
        "Odpowiedź musi być czystym JSON-em zgodnym ze schematem poniżej — `wfeed ingest`",
        "waliduje go tym samym modelem, którym API wymusza odpowiedź, i odrzuci wszystko,",
        "co się nie zgadza. Bez komentarzy, bez bloku ```json, bez tekstu wokół.",
        "",
        "---",
        "",
        "## Instrukcja",
        "",
        SYSTEM_PROMPT.strip(),
        "",
        (f"Kontekst osoby, dla której piszesz:\n{settings.context.strip()}\n"
         if settings.context.strip() else ""),
        "---",
        "",
        "## Schemat odpowiedzi",
        "",
        "Obiekt najwyższego poziomu to `WeeklyFeedback`:",
        "",
        *_field_guide(WeeklyFeedback),
        "",
        f"W `projects` uwzględnij wszystkie {len(snapshot.projects)} projektów, także te,",
        f"w których była cisza. Pole `week` ustaw na `{snapshot.week}`.",
        "",
        "Szkielet:",
        "",
        "```json",
        json.dumps(_skeleton(snapshot), ensure_ascii=False, indent=2),
        "```",
        "",
        "---",
        "",
        "## Dane tygodnia",
        "",
        build_digest(snapshot, settings.max_diff_bytes, previous),
    ])


def _skeleton(snapshot: WeekSnapshot) -> dict:
    project_fields = {
        name: ([] if get_origin(info.annotation) is list else "…")
        for name, info in ProjectFeedback.model_fields.items()
    }
    project_fields["project"] = snapshot.projects[0].name if snapshot.projects else "…"
    return {
        "week": snapshot.week,
        "summary": "…",
        "focus": "…",
        "attention_note": "…",
        "projects": [project_fields],
        "cross_cutting": [],
        "followups": [],
    }


def write(snapshot: WeekSnapshot, settings: Settings, previous: FeedbackRun | None = None) -> Path:
    settings.brief_dir.mkdir(parents=True, exist_ok=True)
    target = settings.brief_dir / f"{snapshot.week}.brief.md"
    target.write_text(build(snapshot, settings, previous), encoding="utf-8")
    return target


def ingest(week: str, settings: Settings, source: Path | None = None, model: str | None = None) -> FeedbackRun:
    """Wczytuje odpowiedź asystenta i waliduje ją tym samym schematem co ścieżka API."""
    path = source or settings.brief_dir / f"{week}.feedback.json"
    if not path.exists():
        raise IngestError(
            f"Nie ma pliku {path}. Uruchom `wfeed brief`, przekaż brief asystentowi "
            f"i zapisz odpowiedź pod tą nazwą."
        )

    raw = path.read_text(encoding="utf-8").strip()
    # Asystenci lubią opakować JSON w blok kodu — to nie powód, żeby odrzucać odpowiedź.
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()

    try:
        feedback = WeeklyFeedback.model_validate_json(raw)
    except ValidationError as exc:
        problems = "\n".join(
            f"  - {'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in exc.errors()[:10]
        )
        raise IngestError(f"Odpowiedź w {path} nie pasuje do schematu:\n{problems}") from exc
    except ValueError as exc:
        raise IngestError(f"{path} nie jest poprawnym JSON-em: {exc}") from exc

    if feedback.week != week:
        raise IngestError(
            f"Odpowiedź dotyczy tygodnia {feedback.week}, a wczytujesz {week}. "
            "Popraw pole `week` albo użyj --week."
        )

    return FeedbackRun(
        week=week,
        generated_at=datetime.now(),
        model=model or MANUAL_MODEL_LABEL,
        feedback=feedback,
    )

"""Interfejs wiersza poleceń: wfeed collect | analyze | report | run | show."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from wfeed import config as config_module
from wfeed import window as window_module
from wfeed.analyze import AnalysisError, analyze
from wfeed.collect import collect_week
from wfeed.feedback import FeedbackRun
from wfeed.render import markdown as md_renderer
from wfeed.snapshot import WeekSnapshot


def _load(args: argparse.Namespace) -> tuple[config_module.Config, window_module.Window]:
    config = config_module.load(Path(args.config) if args.config else None)
    return config, window_module.resolve(args.week)


def _say(message: str) -> None:
    print(message, file=sys.stderr)


def cmd_collect(args: argparse.Namespace) -> int:
    config, window = _load(args)
    _say(f"Zbieram tydzień {window.label} ({window.human})…")

    snapshot = collect_week(config, window)
    path = snapshot.save(config.settings.data_dir)

    for project in snapshot.projects:
        for repo in project.repos:
            if not repo.ok:
                _say(f"  uwaga: {project.name} / {repo.name}: {repo.error}")
        for notes in project.notes:
            if not notes.ok:
                _say(f"  uwaga: {project.name} / {notes.path}: {notes.error}")

    _say(
        f"{snapshot.total_commits} commitów, {snapshot.total_churn} linii, "
        f"{snapshot.total_notes} notatek → {path}"
    )
    return 0


def cmd_analyze(args: argparse.Namespace) -> int:
    config, window = _load(args)
    data_dir = config.settings.data_dir

    snapshot = WeekSnapshot.load(data_dir, window.label)
    if snapshot is None:
        _say(f"Brak snapshotu dla {window.label}. Uruchom najpierw `wfeed collect`.")
        return 1

    previous = None
    if not args.no_history:
        previous = FeedbackRun.load(data_dir, window_module.previous(window).label)
        if previous:
            _say(f"Rozliczam plan z tygodnia {previous.week}.")

    _say(f"Wysyłam brief do {config.settings.model}… (to może potrwać minutę)")
    try:
        run = analyze(snapshot, config.settings, previous)
    except AnalysisError as exc:
        _say(f"Analiza nieudana: {exc}")
        return 2

    path = run.save(data_dir)
    _say(
        f"Feedback gotowy → {path} "
        f"(tokeny: {run.input_tokens} wejście / {run.output_tokens} wyjście, "
        f"{run.cache_read_tokens} z cache)"
    )
    return 0


def cmd_brief(args: argparse.Namespace) -> int:
    from wfeed import brief as brief_module

    config, window = _load(args)
    snapshot = WeekSnapshot.load(config.settings.data_dir, window.label)
    if snapshot is None:
        _say(f"Brak snapshotu dla {window.label}. Uruchom najpierw `wfeed collect`.")
        return 1

    previous = None
    if not args.no_history:
        previous = FeedbackRun.load(config.settings.data_dir, window_module.previous(window).label)

    path = brief_module.write(snapshot, config.settings, previous)
    _say(f"Brief: {path} ({path.stat().st_size} bajtów)")
    _say(f"Przekaż go asystentowi, zapisz odpowiedź jako "
         f"{config.settings.brief_dir / (window.label + '.feedback.json')}, potem `wfeed ingest`.")
    return 0


def cmd_ingest(args: argparse.Namespace) -> int:
    from wfeed import brief as brief_module

    config, window = _load(args)
    try:
        run = brief_module.ingest(
            window.label,
            config.settings,
            source=Path(args.source) if args.source else None,
            model=args.model,
        )
    except brief_module.IngestError as exc:
        _say(f"Wczytanie nieudane: {exc}")
        return 2

    path = run.save(config.settings.data_dir)
    _say(f"Feedback wczytany i zwalidowany → {path}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    from wfeed.render import html as html_renderer

    config, window = _load(args)
    data_dir, out_dir = config.settings.data_dir, config.settings.out_dir

    snapshot = WeekSnapshot.load(data_dir, window.label)
    if snapshot is None:
        _say(f"Brak snapshotu dla {window.label}. Uruchom najpierw `wfeed collect`.")
        return 1

    run = None if args.no_llm else FeedbackRun.load(data_dir, window.label)
    if run is None and not args.no_llm:
        _say(f"Brak analizy dla {window.label} — raport będzie zawierał same fakty. "
             "Uruchom `wfeed analyze`, żeby dostać feedback.")

    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / f"{window.label}.md"
    md_path.write_text(md_renderer.render(snapshot, run), encoding="utf-8")
    html_path = out_dir / f"{window.label}.html"
    html_path.write_text(html_renderer.render(snapshot, run), encoding="utf-8")

    _say(f"Raport: {md_path}")
    _say(f"Strona: {html_path}")

    if args.to:
        target = Path(args.to).expanduser()
        target.mkdir(parents=True, exist_ok=True)
        copy = target / f"Feedback tygodniowy {window.label}.md"
        copy.write_text(md_path.read_text(encoding="utf-8"), encoding="utf-8")
        _say(f"Kopia notatki: {copy}")

    if args.print:
        print(md_path.read_text(encoding="utf-8"))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    code = cmd_collect(args)
    if code:
        return code
    if not args.no_llm:
        code = cmd_analyze(args)
        if code:
            _say("Przechodzę do raportu bez analizy modelu.")
    return cmd_report(args)


def cmd_show(args: argparse.Namespace) -> int:
    config, _ = _load(args)
    data_dir = config.settings.data_dir
    weeks = sorted(p.name.split(".")[0] for p in data_dir.glob("*.snapshot.json"))
    if not weeks:
        _say(f"Brak zebranych tygodni w {data_dir}.")
        return 1

    print(f"{'tydzień':10} {'commity':>8} {'linie':>8} {'notatki':>8}  analiza")
    for week in weeks:
        snapshot = WeekSnapshot.load(data_dir, week)
        if snapshot is None:
            continue
        analysed = "tak" if (data_dir / f"{week}.feedback.json").exists() else "nie"
        print(
            f"{week:10} {snapshot.total_commits:>8} {snapshot.total_churn:>8} "
            f"{snapshot.total_notes:>8}  {analysed}"
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wfeed",
        description="Cotygodniowy feedback do własnych projektów — z gita i notatek.",
    )
    parser.add_argument("--config", help="ścieżka do projects.yaml")
    parser.add_argument(
        "--week", default="current",
        help="current (domyślnie), last, -N albo RRRR-Wnn (np. 2026-W37)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    collect = sub.add_parser("collect", help="zbierz dane tygodnia do snapshotu")
    collect.set_defaults(func=cmd_collect)

    analyse = sub.add_parser("analyze", help="wyślij snapshot do modelu i zapisz feedback")
    analyse.add_argument("--no-history", action="store_true",
                         help="nie rozliczaj planu z poprzedniego tygodnia")
    analyse.set_defaults(func=cmd_analyze)

    report = sub.add_parser("report", help="zrenderuj raport .md i .html")
    report.add_argument("--no-llm", action="store_true", help="raport z samych faktów")
    report.add_argument("--to", help="katalog, do którego skopiować notatkę (np. vault Obsidiana)")
    report.add_argument("--print", action="store_true", help="wypisz raport na stdout")
    report.set_defaults(func=cmd_report)

    full = sub.add_parser("run", help="collect + analyze + report za jednym razem")
    full.add_argument("--no-llm", action="store_true")
    full.add_argument("--no-history", action="store_true")
    full.add_argument("--to")
    full.add_argument("--print", action="store_true")
    full.set_defaults(func=cmd_run)

    brief = sub.add_parser("brief", help="zapisz brief do pliku zamiast wołać API")
    brief.add_argument("--no-history", action="store_true")
    brief.set_defaults(func=cmd_brief)

    ingest = sub.add_parser("ingest", help="wczytaj odpowiedź asystenta i zwaliduj schematem")
    ingest.add_argument("--source", help="plik z odpowiedzią (domyślnie brief/<tydzień>.feedback.json)")
    ingest.add_argument("--model", help="czym powstał feedback — trafia do stopki raportu")
    ingest.set_defaults(func=cmd_ingest)

    show = sub.add_parser("show", help="lista zebranych tygodni")
    show.set_defaults(func=cmd_show)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

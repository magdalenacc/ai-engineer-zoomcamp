"""Wczytywanie i walidacja projects.yaml."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from pydantic import BaseModel, Field, field_validator

DEFAULT_CONFIG_NAME = "projects.yaml"


def _expand(raw: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(raw)))


class NotesSpec(BaseModel):
    """Katalog z notatkami markdown traktowany jako dziennik projektu."""

    path: Path
    glob: str = "**/*.md"
    exclude: list[str] = Field(default_factory=lambda: [".obsidian", ".git", "node_modules"])

    @field_validator("path", mode="before")
    @classmethod
    def _expand_path(cls, value: str | Path) -> Path:
        return _expand(str(value))


class RepoSpec(BaseModel):
    """Repozytorium git będące częścią projektu."""

    path: Path
    name: str | None = None
    branches: str = "current"  # "current" | "all"
    exclude_paths: list[str] = Field(
        default_factory=lambda: [
            ":(exclude)*.lock", ":(exclude)*.ipynb", ":(exclude)*.min.js",
            ":(exclude)package-lock.json", ":(exclude)uv.lock", ":(exclude)poetry.lock",
        ]
    )

    @field_validator("path", mode="before")
    @classmethod
    def _expand_path(cls, value: str | Path) -> Path:
        return _expand(str(value))

    @property
    def label(self) -> str:
        return self.name or self.path.name


class ProjectSpec(BaseModel):
    """Jeden projekt: zbiór repozytoriów + katalogów z notatkami + kontekst dla modelu."""

    name: str
    goal: str = ""
    """Do czego ten projekt zmierza — model używa tego, żeby ocenić czy tydzień przybliżył cel."""
    repos: list[RepoSpec] = Field(default_factory=list)
    notes: list[NotesSpec] = Field(default_factory=list)
    active: bool = True

    def sources_count(self) -> int:
        return len(self.repos) + len(self.notes)


class Settings(BaseModel):
    model: str = "claude-opus-5"
    effort: str = "high"
    max_diff_bytes: int = 60_000
    """Budżet znaków diffa na projekt wysyłanego do modelu."""
    max_commits: int = 200
    max_notes: int = 60
    max_open_tasks: int = 80
    language: str = "pl"
    context: str = ""
    """Kto pracuje i nad czym — trafia do promptu. Zostaje w lokalnym projects.yaml."""
    data_dir: Path = Path("data")
    out_dir: Path = Path("out")
    brief_dir: Path = Path("brief")
    """Ścieżka bez API: tu ląduje brief i stąd czytana jest odpowiedź asystenta."""

    @field_validator("data_dir", "out_dir", "brief_dir", mode="before")
    @classmethod
    def _expand_path(cls, value: str | Path) -> Path:
        return _expand(str(value))


class Config(BaseModel):
    settings: Settings = Field(default_factory=Settings)
    projects: list[ProjectSpec]

    @property
    def active_projects(self) -> list[ProjectSpec]:
        return [p for p in self.projects if p.active]


def find_config(explicit: Path | None = None) -> Path:
    """Szuka projects.yaml: podana ścieżka → katalog roboczy → katalog pakietu."""
    if explicit:
        if not explicit.exists():
            raise FileNotFoundError(f"Nie ma pliku konfiguracji: {explicit}")
        return explicit

    for candidate in (Path.cwd() / DEFAULT_CONFIG_NAME, Path(__file__).resolve().parents[2] / DEFAULT_CONFIG_NAME):
        if candidate.exists():
            return candidate

    raise FileNotFoundError(
        f"Nie znalazłam {DEFAULT_CONFIG_NAME}. Skopiuj przykład: "
        f"`cp projects.example.yaml {DEFAULT_CONFIG_NAME}` i opisz w nim swoje projekty."
    )


def load(path: Path | None = None) -> Config:
    config_path = find_config(path)
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    config = Config.model_validate(raw)

    # Ścieżki względne w settings liczymy względem katalogu konfiguracji, nie cwd.
    base = config_path.parent
    if not config.settings.data_dir.is_absolute():
        config.settings.data_dir = base / config.settings.data_dir
    if not config.settings.out_dir.is_absolute():
        config.settings.out_dir = base / config.settings.out_dir
    if not config.settings.brief_dir.is_absolute():
        config.settings.brief_dir = base / config.settings.brief_dir
    return config

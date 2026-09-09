"""Kształt feedbacku, którego oczekujemy od modelu (structured output)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

Status = Literal["rozpęd", "stabilnie", "zwalnia", "stoi", "uśpiony"]
Verdict = Literal["zrobione", "częściowo", "nietknięte", "nieaktualne"]


class Followup(BaseModel):
    """Rozliczenie z planu, który model zaproponował tydzień wcześniej."""

    item: str
    verdict: Verdict
    evidence: str = Field(description="Na jakiej podstawie taki werdykt — konkretny commit, plik, notatka.")


class ProjectFeedback(BaseModel):
    project: str
    status: Status
    headline: str = Field(description="Jedno zdanie: co ten tydzień znaczył dla projektu.")
    what_moved: list[str] = Field(description="Co faktycznie ruszyło, z dowodem w danych.")
    concerns: list[str] = Field(description="Ryzyka, długi, niepokojące wzorce w kodzie lub w tempie.")
    open_loops: list[str] = Field(description="Rozgrzebane wątki czekające na domknięcie.")
    next_week: list[str] = Field(description="1–3 konkretne, wykonalne działania na najbliższy tydzień.")
    question: str = Field(description="Jedno pytanie, na które warto sobie odpowiedzieć. Pusty string jeśli brak.")


class WeeklyFeedback(BaseModel):
    week: str
    summary: str = Field(description="2–4 zdania o całym tygodniu, bez owijania w bawełnę.")
    focus: str = Field(description="Jedna rzecz, która zasługuje na priorytet w przyszłym tygodniu.")
    attention_note: str = Field(
        description="Gdzie realnie poszedł czas w porównaniu z deklarowanymi celami projektów."
    )
    projects: list[ProjectFeedback]
    cross_cutting: list[str] = Field(description="Wzorce widoczne w kilku projektach naraz.")
    followups: list[Followup] = Field(description="Rozliczenie planu z poprzedniego tygodnia. Pusta lista, jeśli nie było planu.")


class FeedbackRun(BaseModel):
    """Wynik analizy zapisany na dysku — feedback plus metryki wywołania."""

    week: str
    generated_at: datetime
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    feedback: WeeklyFeedback

    def save(self, directory: Path) -> Path:
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / f"{self.week}.feedback.json"
        target.write_text(self.model_dump_json(indent=2), encoding="utf-8")
        return target

    @classmethod
    def load(cls, directory: Path, week: str) -> "FeedbackRun | None":
        source = directory / f"{week}.feedback.json"
        if not source.exists():
            return None
        return cls.model_validate_json(source.read_text(encoding="utf-8"))

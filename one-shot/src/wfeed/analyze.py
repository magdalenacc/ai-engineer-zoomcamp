"""Warstwa modelu: brief tygodnia → ustrukturyzowany feedback."""

from __future__ import annotations

from datetime import datetime

import anthropic

from wfeed.config import Settings
from wfeed.digest import build as build_digest
from wfeed.feedback import FeedbackRun, WeeklyFeedback
from wfeed.snapshot import WeekSnapshot

SYSTEM_PROMPT = """\
Jesteś mentorem technicznym osoby, która prowadzi równolegle kilka projektów.

Raz w tygodniu dostajesz surowe ślady jej pracy: commity, statystyki zmian, próbki
diffów, ruch w notatkach markdown, otwarte zadania. Twoim zadaniem jest napisać
feedback, który realnie pomaga — nie podsumowanie, które ona i tak widzi w `git log`.

Zasady:

1. Każde twierdzenie opieraj na dowodzie z danych. Wskazuj konkretne commity, pliki
   i notatki. Jeśli czegoś nie wiesz z danych — nie zgaduj i napisz, że nie wiesz.
2. Odróżniaj ruch od postępu. 40 commitów poprawiających literówki to nie tydzień
   pracy nad celem projektu. Oceniaj przez pryzmat celu podanego przy projekcie.
3. Nazywaj rzeczy po imieniu. Projekt, który stoi trzeci tydzień, jest projektem,
   który stoi — napisz to wprost. Bez pochwał na zachętę i bez pocieszania.
4. Czytaj sygnały ostrzegawcze: rosnąca liczba niezacommitowanych plików, commity
   niewypchnięte na zdalne repo, rozjazd między notatkami a kodem, gałęzie bez ruchu,
   długi ogon otwartych zadań, gorączkowa aktywność w jednym projekcie kosztem reszty.
5. W próbkach diffów szukaj konkretów: powtórzeń, brakujących testów, funkcji, które
   puchną, decyzji projektowych podjętych po cichu. Jeśli diff jest obcięty — pamiętaj,
   że widzisz fragment, i nie uogólniaj ponad to.
6. `next_week` to 1–3 działania, które da się wykonać w tydzień obok reszty obowiązków.
   Nie "dokończ framework", tylko "zamknij parser segmentów i dopisz test na pusty plik".
7. Cisza w projekcie też jest informacją. Jeśli projekt milczy, powiedz czy to wybór
   (skupienie gdzie indziej), czy dryf — i po czym to poznajesz.
8. Jeśli dostajesz plan sprzed tygodnia, rozlicz każdy jego punkt w `followups`,
   opierając werdykt na danych z tego tygodnia.

Piszesz po polsku, zwięźle, w drugiej osobie. Bez emoji i bez korporacyjnego żargonu.
"""


class AnalysisError(RuntimeError):
    pass


def _system_blocks(settings: Settings) -> list[dict]:
    """Stała instrukcja (cache'owana) plus opcjonalny kontekst z konfiguracji.

    Narzędzie nie wie, czyje projekty analizuje — kto pracuje i nad czym, opisuje
    `settings.context` w lokalnym projects.yaml, który nie trafia do repozytorium.
    """
    blocks = [{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}]
    if settings.context.strip():
        blocks.append({"type": "text", "text": f"Kontekst osoby, dla której piszesz:\n{settings.context.strip()}"})
    return blocks


NO_CREDENTIALS = (
    "Nie mam ważnych poświadczeń do API Claude. Zaloguj się przez `ant auth login` "
    "albo wyeksportuj ANTHROPIC_API_KEY."
)


def _explain_status_error(exc: anthropic.APIStatusError) -> str:
    """Nazywa po imieniu dwa błędy, na które trafi każdy, kto uruchomi to pierwszy raz."""
    message = str(getattr(exc, "message", "") or exc)

    if "credit balance" in message.lower():
        return (
            "Na koncie nie ma środków API. Subskrypcja Claude Code to co innego niż "
            "kredyty API — doładuj je w konsoli (Plans & Billing) albo zejdź z modelu "
            "na tańszy w projects.yaml (`model: claude-sonnet-5`)."
        )
    if exc.status_code == 429:
        return "Przekroczony limit zapytań. Spróbuj za chwilę."
    return f"API odrzuciło zapytanie ({exc.status_code}): {message}"


def _client() -> anthropic.Anthropic:
    try:
        return anthropic.Anthropic()
    except anthropic.AnthropicError as exc:
        raise AnalysisError(f"{NO_CREDENTIALS} ({exc})") from exc


def analyze(
    snapshot: WeekSnapshot,
    settings: Settings,
    previous: FeedbackRun | None = None,
    client: anthropic.Anthropic | None = None,
) -> FeedbackRun:
    """Wysyła brief tygodnia do modelu i zwraca zwalidowany feedback."""
    brief = build_digest(snapshot, settings.max_diff_bytes, previous)
    client = client or _client()

    try:
        response = client.messages.parse(
            model=settings.model,
            max_tokens=16000,
            # Stała instrukcja na początku promptu — cache'uje się między tygodniami.
            system=_system_blocks(settings),
            thinking={"type": "adaptive"},
            output_config={"effort": settings.effort},
            output_format=WeeklyFeedback,
            messages=[{
                "role": "user",
                "content": (
                    f"{brief}\n\n---\n\nNapisz feedback za tydzień {snapshot.week}. "
                    f"Pole `week` ustaw na {snapshot.week}. W `projects` uwzględnij "
                    f"wszystkie {len(snapshot.projects)} projektów, także te, w których była cisza."
                ),
            }],
        )
    except anthropic.APIStatusError as exc:
        raise AnalysisError(_explain_status_error(exc)) from exc
    except anthropic.APIConnectionError as exc:
        raise AnalysisError(f"Nie udało się połączyć z API: {exc}") from exc
    except anthropic.AnthropicError as exc:
        # Wygasły profil OAuth wysypuje się dopiero przy żądaniu, nie przy tworzeniu klienta.
        raise AnalysisError(f"{NO_CREDENTIALS} ({type(exc).__name__}: {exc})") from exc

    if response.stop_reason == "refusal":
        raise AnalysisError("Model odmówił odpowiedzi na to zapytanie.")
    if response.stop_reason == "max_tokens":
        raise AnalysisError("Odpowiedź nie zmieściła się w max_tokens — zwiększ limit albo zawęź dane.")
    if response.parsed_output is None:
        raise AnalysisError("Model nie zwrócił poprawnego JSON-a mimo wymuszonego schematu.")

    usage = response.usage
    return FeedbackRun(
        week=snapshot.week,
        generated_at=datetime.now(),
        model=settings.model,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        cache_read_tokens=getattr(usage, "cache_read_input_tokens", 0) or 0,
        feedback=response.parsed_output,
    )

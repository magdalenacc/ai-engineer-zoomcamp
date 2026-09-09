"""Analiza z podstawionym klientem — testujemy własną logikę, nie API Anthropic."""

from datetime import datetime
from types import SimpleNamespace

import pytest

from wfeed.analyze import AnalysisError, analyze
from wfeed.feedback import FeedbackRun, ProjectFeedback, WeeklyFeedback
from wfeed.snapshot import ProjectSnapshot, WeekSnapshot


def _feedback(week: str = "2026-W37") -> WeeklyFeedback:
    return WeeklyFeedback(
        week=week,
        summary="Tydzień poszedł w porządkowanie korpusu.",
        focus="Zamknąć parser segmentów.",
        attention_note="Cały czas poszedł w jeden projekt.",
        projects=[
            ProjectFeedback(
                project="Projekt badawczy",
                status="rozpęd",
                headline="Specyfikacja dojrzała o cztery wersje.",
                what_moved=["osiem commitów w protokole"],
                concerns=["dziewięć commitów nie poszło na zdalne repo"],
                open_loops=["taxonomy_crosslist bez testu"],
                next_week=["wypchnąć zaległe commity"],
                question="Czy protokół jest już stabilny?",
            )
        ],
        cross_cutting=["kod stoi, dokumentacja rośnie"],
        followups=[],
    )


class FakeMessages:
    def __init__(self, response):
        self._response = response
        self.calls = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        return self._response


class FakeClient:
    def __init__(self, response):
        self.messages = FakeMessages(response)


def _response(parsed, stop_reason="end_turn"):
    return SimpleNamespace(
        stop_reason=stop_reason,
        parsed_output=parsed,
        usage=SimpleNamespace(input_tokens=1200, output_tokens=800, cache_read_input_tokens=900),
    )


@pytest.fixture
def snapshot(window):
    return WeekSnapshot(
        week=window.label,
        since=window.start,
        until=window.end,
        generated_at=datetime.now(),
        projects=[ProjectSnapshot(name="Projekt badawczy", goal="Pipeline end-to-end")],
    )


def test_usage_is_recorded_on_the_run(snapshot, settings):
    client = FakeClient(_response(_feedback(snapshot.week)))

    run = analyze(snapshot, settings, client=client)

    assert run.week == snapshot.week
    assert run.model == settings.model
    assert (run.input_tokens, run.output_tokens, run.cache_read_tokens) == (1200, 800, 900)
    assert run.feedback.projects[0].status == "rozpęd"


def test_request_pins_the_schema_and_caches_the_system_prompt(snapshot, settings):
    client = FakeClient(_response(_feedback(snapshot.week)))

    analyze(snapshot, settings, client=client)
    call = client.messages.calls[0]

    assert call["output_format"] is WeeklyFeedback
    assert call["thinking"] == {"type": "adaptive"}
    assert call["output_config"]["effort"] == settings.effort
    assert call["system"][0]["cache_control"] == {"type": "ephemeral"}


def test_previous_plan_is_carried_into_the_prompt(snapshot, settings):
    previous = FeedbackRun(
        week="2026-W36",
        generated_at=datetime.now(),
        model="claude-opus-5",
        feedback=_feedback("2026-W36"),
    )
    client = FakeClient(_response(_feedback(snapshot.week)))

    analyze(snapshot, settings, previous=previous, client=client)
    prompt = client.messages.calls[0]["messages"][0]["content"]

    assert "wypchnąć zaległe commity" in prompt
    assert "followups" in prompt


def test_refusal_is_reported_not_swallowed(snapshot, settings):
    client = FakeClient(_response(None, stop_reason="refusal"))

    with pytest.raises(AnalysisError, match="odmówił"):
        analyze(snapshot, settings, client=client)


def test_truncated_response_is_reported(snapshot, settings):
    client = FakeClient(_response(None, stop_reason="max_tokens"))

    with pytest.raises(AnalysisError, match="max_tokens"):
        analyze(snapshot, settings, client=client)


def test_missing_parsed_output_is_reported(snapshot, settings):
    client = FakeClient(_response(None))

    with pytest.raises(AnalysisError, match="JSON"):
        analyze(snapshot, settings, client=client)


def test_expired_credentials_surface_as_a_readable_error(snapshot, settings):
    """Wygasły profil OAuth wysypuje się dopiero przy żądaniu — nie może wyjść tracebackiem."""
    import anthropic

    class BrokenMessages:
        def parse(self, **kwargs):
            raise anthropic.AnthropicError("brak refresh_token")

    client = SimpleNamespace(messages=BrokenMessages())

    with pytest.raises(AnalysisError, match="poświadczeń"):
        analyze(snapshot, settings, client=client)


def test_prompt_carries_no_identity_of_its_own(settings):
    """Narzędzie nie wie, czyje projekty analizuje — to przychodzi z konfiguracji."""
    from wfeed.analyze import SYSTEM_PROMPT

    # Prompt mówi o „osobie", nie o konkretnym człowieku i nie o konkretnych projektach.
    assert "osoby, która prowadzi" in SYSTEM_PROMPT
    assert settings.context == ""


def test_context_from_config_is_appended_after_the_cached_prefix(snapshot, settings):
    settings.context = "Pracuję wieczorami, jakieś dziesięć godzin tygodniowo."
    client = FakeClient(_response(_feedback(snapshot.week)))

    analyze(snapshot, settings, client=client)
    blocks = client.messages.calls[0]["system"]

    # Stała instrukcja zostaje pierwsza i cache'owana; kontekst dochodzi po niej,
    # więc zmiana kontekstu nie unieważnia cache'u całego promptu.
    assert len(blocks) == 2
    assert blocks[0]["cache_control"] == {"type": "ephemeral"}
    assert "cache_control" not in blocks[1]
    assert "dziesięć godzin" in blocks[1]["text"]


def test_empty_context_sends_only_the_cached_prefix(snapshot, settings):
    client = FakeClient(_response(_feedback(snapshot.week)))

    analyze(snapshot, settings, client=client)

    assert len(client.messages.calls[0]["system"]) == 1


def test_missing_api_credit_is_explained_not_echoed(snapshot, settings):
    """Zerowe saldo API to najczęstszy pierwszy błąd — komunikat ma mówić co zrobić."""
    import anthropic
    import httpx2

    class BrokenMessages:
        def parse(self, **kwargs):
            raise anthropic.APIStatusError(
                "Your credit balance is too low to access the Anthropic API.",
                response=httpx2.Response(400, request=httpx2.Request("POST", "https://api.anthropic.com")),
                body=None,
            )

    with pytest.raises(AnalysisError, match="Plans & Billing"):
        analyze(snapshot, settings, client=SimpleNamespace(messages=BrokenMessages()))


def test_brief_spells_out_allowed_enum_values(snapshot, settings):
    """Asystent nie może zgadywać wartości pól zamkniętych."""
    from wfeed.brief import build

    text = build(snapshot, settings)

    for status in ("rozpęd", "stabilnie", "zwalnia", "stoi", "uśpiony"):
        assert f'"{status}"' in text
    for verdict in ("zrobione", "częściowo", "nietknięte", "nieaktualne"):
        assert f'"{verdict}"' in text


def test_brief_and_api_share_one_schema(snapshot, settings):
    """Obie drogi muszą produkować ten sam obiekt — inaczej renderer widzi różnicę."""
    from wfeed.brief import build

    text = build(snapshot, settings)

    for name in WeeklyFeedback.model_fields:
        assert f"`{name}`" in text

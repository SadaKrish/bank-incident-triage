import json
from pathlib import Path

import pytest

from triage.cli import BadWriter, Down
from triage import clients
from triage.clients import DependencyError, GeminiGuardrail, GeminiWriter, LiveRouter
from triage.pii import mask
from triage.service import REVIEW_QUEUE, TriageService
from triage.validation import OutputRejected, parse_note

EVENTS = Path(__file__).resolve().parents[1] / "events"
GOOD = {"summary": "Customer reports a transfer they did not approve.", "urgency": "P1",
        "next_steps": ["Block the account", "Never ask the customer for the OTP"],
        "handover_note": "Suspected fraud. The cause is not yet known."}


class Router:
    def __init__(self, team="CYBER-SECURITY", confidence=0.9):
        self.answer, self.seen = {"team": team, "confidence": confidence, "release": "rc-1"}, ""

    def route(self, short, desc):
        self.seen = short + desc
        return self.answer


class Guard:
    def __init__(self, block=None):
        self.block = block

    def check(self, text, source):
        hit = source == self.block
        return {"blocked": hit, "text": text, "findings": ["VIOLENCE:BLOCKED"] if hit else []}


class Writer:
    def __init__(self, *answers):
        self.answers, self.prompts = list(answers), []

    def write(self, system, prompt):
        self.prompts.append(prompt)
        return self.answers.pop(0)


def ticket(name="fraud_with_pii"):
    return json.loads((EVENTS / f"{name}.json").read_text())


def run(router=None, guard=None, writer=None, name="fraud_with_pii"):
    return TriageService(router or Router(), guard or Guard(), writer or Writer(json.dumps(GOOD))).triage(ticket(name))


def test_normal_ticket():
    r = run()
    assert r["status"] == "ok" and r["routing"]["team"] == "CYBER-SECURITY" and r["note"]["source"] == "foundation_model"


def test_sensitive_data_never_leaves_the_application():
    router, writer = Router(), Writer(json.dumps(GOOD))
    r = run(router, writer=writer)
    assert r["masked"] == ["ACCOUNT", "CARD", "EMAIL", "NAME", "NIC", "PHONE", "SECRET"]
    for value in ["Nimal", "001234567890", "851234567V", "0771234567", "example.com", "4000 0012", "482913"]:
        assert value not in router.seen + writer.prompts[0] + json.dumps(r), value


@pytest.mark.parametrize("text", ["Customer cannot receive the OTP message", "Error 504 at Kandy branch, 95 percent disk"])
def test_ordinary_text_is_not_masked(text):
    assert mask(text) == (text, [])


def test_harmful_ticket_is_blocked_before_both_models():
    router, writer = Router(), Writer()
    r = run(router, Guard(block="INPUT"), writer, "harmful")
    assert r["status"] == "blocked" and r["routing"]["team"] == REVIEW_QUEUE and not router.seen and not writer.prompts


@pytest.mark.parametrize("change,reason", [
    ({"next_steps": ["Ask the customer for the OTP"]}, "asks_for_secret"),
    ({"handover_note": "Update the balance in the production database directly."}, "direct_database_change"),
    ({"next_steps": ["Disable the fraud monitoring rule"]}, "disables_control"),
    ({"summary": "Customer Nimal Perera called about a transfer."}, "contains_sensitive_data"),
    ({"summary": "See ticket reference 77812 for the transfer."}, "invented_number"),
    ({"urgency": "HIGH"}, "wrong_structure"),
    ({"extra": "field"}, "wrong_structure"),
])
def test_bad_answers_are_rejected(change, reason):
    with pytest.raises(OutputRejected, match=reason):
        parse_note(json.dumps({**GOOD, **change}), "ticket text")


def test_answer_that_is_not_json_is_rejected():
    with pytest.raises(OutputRejected, match="not_json"):
        parse_note("Sorry, I cannot help.", "")


def test_retry_repairs_a_bad_answer():
    r = run(writer=Writer("not json", json.dumps(GOOD)))
    assert r["status"] == "ok" and r["events"] == ["note_rejected:not_json", "note_accepted:attempt2"]


def test_unsafe_output_never_reaches_the_user():
    r = run(writer=BadWriter())
    assert r["status"] == "degraded" and r["note"]["source"] == "template" and "OTP" not in json.dumps(r["note"])


def test_guardrail_can_block_the_output():
    r = run(guard=Guard(block="OUTPUT"), writer=Writer(json.dumps(GOOD), json.dumps(GOOD)))
    assert r["note"]["source"] == "template"


def test_output_masked_by_guardrail_is_used():
    class MaskingGuard(Guard):
        def check(self, text, source):
            hit = source == "OUTPUT"
            return {"blocked": False, "text": text.replace("Suspected", "{NAME}") if hit else text,
                    "findings": ["NAME:ANONYMIZED"] if hit else []}

    r = run(guard=MaskingGuard())
    assert r["status"] == "ok" and r["note"]["handover_note"].startswith("{NAME}")


def test_foundation_model_down():
    r = run(writer=Down())
    assert r["status"] == "degraded" and r["routing"]["team"] == "CYBER-SECURITY" and r["note"]["source"] == "template"


def test_router_down():
    r = run(router=Down())
    assert r["routing"] == {"team": REVIEW_QUEUE, "source": "fallback"} and r["note"]["source"] == "foundation_model"


def test_guardrail_down_means_no_foundation_model_call():
    writer = Writer()
    r = run(guard=Down(), writer=writer)
    assert r["status"] == "degraded" and r["note"]["source"] == "template" and not writer.prompts


def test_low_confidence_goes_to_a_person():
    r = run(router=Router("PAYMENTS", 0.3))
    assert r["routing"]["team"] == REVIEW_QUEUE and r["routing"]["suggested_team"] == "PAYMENTS"


def answer(text, **extra):
    return {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP", **extra}]}


@pytest.fixture
def gemini(monkeypatch):
    """Replace the network call. Set reply["r"] to choose what Gemini sends back; sent holds the requests."""
    reply, sent = {}, []
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setattr(clients, "post_json", lambda url, body, headers, **_: sent.append((url, body, headers)) or reply["r"])
    return reply, sent


@pytest.mark.parametrize("response,findings", [
    (answer('{"categories": []}'), []),
    (answer('{"categories": ["THREAT", "PROMPT_ATTACK"]}'), ["PROMPT_ATTACK:BLOCKED", "THREAT:BLOCKED"]),
    ({"promptFeedback": {"blockReason": "SAFETY"}}, ["PROVIDER_FILTER:BLOCKED"]),
])
def test_guardrail_answer_is_read_correctly(gemini, response, findings):
    gemini[0]["r"] = response
    r = GeminiGuardrail().check("text", "INPUT")
    assert r["findings"] == findings and r["blocked"] == bool(findings)


@pytest.mark.parametrize("text", ["I think it is fine", '{"safe": true}', '{"categories": ["NEW"]}', "[]", '{"categories": null}'])
def test_unclear_guardrail_answer_counts_as_failed(gemini, text):
    gemini[0]["r"] = answer(text)
    with pytest.raises(DependencyError):
        GeminiGuardrail().check("text", "INPUT")


def test_key_travels_in_a_header_and_never_in_the_address(gemini):
    gemini[0]["r"] = answer("{}")
    GeminiWriter().write("system", "prompt")
    url, _, headers = gemini[1][0]
    assert headers == {"x-goog-api-key": "k"} and "key" not in url


def test_unsafe_advice_is_judged_in_notes_and_not_in_tickets(gemini):
    gemini[0]["r"] = answer('{"categories": []}')
    for source in ("INPUT", "OUTPUT"):
        GeminiGuardrail().check("text", source)
    ticket_rules, note_rules = (body["systemInstruction"]["parts"][0]["text"] for _, body, _ in gemini[1])
    assert "UNSAFE_ADVICE" not in ticket_rules and "UNSAFE_ADVICE" in note_rules


def test_safety_check_sees_that_masked_values_are_hidden_but_still_sees_missed_ones(gemini):
    gemini[0]["r"] = answer('{"categories": []}')
    GeminiGuardrail().check("Customer [NAME], NIC [NIC], brother Sunil", "INPUT")
    sent = gemini[1][0][1]["contents"][0]["parts"][0]["text"]
    assert "Customer [HIDDEN], NIC [HIDDEN], brother Sunil" in sent


def test_backup_model_is_used_when_the_first_is_busy(monkeypatch):
    used = []

    def post(url, *_, **__):
        used.append(url)
        if len(used) == 1:
            raise DependencyError("HTTP503")
        return answer('{"categories": []}')

    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setattr(clients, "post_json", post)
    assert GeminiGuardrail().check("text", "INPUT")["blocked"] is False
    assert len(used) == 2 and used[0] != used[1]


def test_gemini_safety_stop_rejects_the_note(gemini):
    gemini[0]["r"] = answer("", finishReason="SAFETY")
    with pytest.raises(OutputRejected, match="provider_safety_filter"):
        GeminiWriter().write("system", "prompt")


@pytest.mark.parametrize("client,call", [(GeminiWriter, ("s", "p")), (GeminiGuardrail, ("t", "INPUT"))])
def test_missing_gemini_key_is_a_dependency_failure(monkeypatch, client, call):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(DependencyError, match="NotConfigured"):
        (client().write if client is GeminiWriter else client().check)(*call)


def test_service_that_does_not_answer(monkeypatch):
    monkeypatch.setenv("ROUTER_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("ROUTER_API_KEY", "k")
    monkeypatch.setattr(clients.time, "sleep", lambda _: None)
    with pytest.raises(DependencyError):
        LiveRouter().route("a", "b")

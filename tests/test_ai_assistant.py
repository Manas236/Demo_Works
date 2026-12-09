"""
The AI assistant on SF (9 December 2026, CLIENT_CHANGES.md §0 ninety-sixth
block): questions, DRAFTED documents, the Marathi microphone, the cost log.

What this file holds:

  * no test reaches a model provider — `ai.providers._open` refuses, and every
    model turn is the scripted fake;
  * the router tells a request to MAKE a document from a question, in English,
    Hinglish, roman Marathi and Devanagari;
  * a draft is validated against what the app holds (ids, numbers) and goes
    back once to the strong model with the problems;
  * a draft opens as the document's OWN create form, prefilled, and NOTHING
    is saved — no challan, inquiry, PO or charge exists until a person posts;
  * only the asker opens their draft, and only with the document's own create
    permission; `ai.ask` is the Directors', `ai.log` the Owner's alone;
  * the monthly ₹ figure WARNS and never blocks (Manas, 9 Dec 2026);
  * each document's MD brief names every field its draft schema has.
"""

import json
import re

import pytest

import ai.agent as AG
import ai.config as C
import ai.drafts as D
import ai.providers as PV
import ai.router as R
import auth
from store import STORE

from tests.test_challan import BID, boq_tip  # noqa: F401 — the fixture


@pytest.fixture(autouse=True)
def _ai_on(monkeypatch):
    monkeypatch.setenv("AI_ENABLED", "true")
    monkeypatch.setenv("AI_PROVIDER", "fake")
    monkeypatch.setenv("AI_TIER", "paid")

    def _refuse(*_a, **_k):
        raise AssertionError("a test tried to reach a real model provider")
    monkeypatch.setattr(PV, "_open", _refuse)
    STORE.setdefault("ai_calls", {}).clear()
    yield
    PV.FAKE_SCRIPT = None
    STORE["ai_calls"].clear()


def _reply_tool(name, args, n=[0]):
    n[0] += 1
    return PV.Reply("tool", "", {"id": f"t{n[0]}", "name": name, "args": args,
                                 "raw": {"role": "assistant", "content": ""}}, 900, 80, "fake-small")


def _script(*steps):
    """Each step is (tool name, args) or a callable(messages) -> (name, args)."""
    queue = list(steps)

    def run(system, messages, tools, model):
        step = queue.pop(0)
        if callable(step):
            step = step(messages)
        return _reply_tool(*step)
    return run


def _owner():
    return next(u for u in auth.users().values() if "role-owner" in (u.get("role_ids") or []))


def _ask(client, text):
    r = client.post("/ask/", data={"question": text})
    assert r.status_code in (302, 303)
    return sorted(STORE["ai_calls"].values(), key=lambda x: x["at"])[-1]


def _counts():
    return {k: len(STORE.get(k) or {}) for k in
            ("delivery_challans", "purchase_orders", "purchases", "charges")}


# ── the router ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("text,kind", [
    ("Prudent sathi DC banav, 2 ball valve", "dc"),
    ("डीसी बनव जामनगर साठी दोन बॉल व्हॉल्व्ह", "dc"),
    ("make a delivery challan for Iron Mountain", "dc"),
    ("Sanghvi la product inquiry banav 10 pipe", "inquiry"),
    ("PO banav Sanghvi steel la 10 pipe 2000 rate", "po"),
    ("पीओ तयार कर व्हॉल्व्ह हाऊस साठी", "po"),
    ("Bangalore site var 50000 jevan kharcha taak", "expense"),
    ("बेंगलोर साइटवर पन्नास हजार जेवणाचा खर्च टाका", "expense"),
])
def test_a_request_to_make_a_document_is_a_draft(text, kind):
    assert R.draft_kind(text) == kind


@pytest.mark.parametrize("text", [
    "How many DCs went out this month?",
    "Which RA bills are outstanding?",
    "PO spend per vendor",
    "kitna kharcha hua Jamnagar par",
])
def test_a_question_is_not_a_draft(text):
    assert R.draft_kind(text) == ""


def test_a_bill_request_is_told_it_is_not_drafted_yet(client):
    rec = _ask(client, "make a proforma invoice for Prudent")
    assert rec["kind"] == "help" and "not drafted" in rec["answer"]
    assert rec.get("model_calls", 0) == 0


# ── access ──────────────────────────────────────────────────────────────────

def test_the_directors_hold_ai_ask_and_only_the_owner_holds_ai_log():
    assert "ai.ask" in auth.BUILTIN_ROLES["director"][1]
    assert "ai.log" not in auth.BUILTIN_ROLES["director"][1]
    for slug, (_n, perms) in auth.BUILTIN_ROLES.items():
        if slug not in ("owner", "director"):
            assert "ai.ask" not in perms, slug
    assert auth.ROUTE_PERMISSIONS["ask.open_draft"] == "ai.ask"
    assert auth.ROUTE_PERMISSIONS["ask.usage_log"] == "ai.log"


def test_switched_off_the_page_says_so_and_the_rail_has_no_link(client, monkeypatch):
    monkeypatch.setenv("AI_ENABLED", "false")
    page = client.get("/ask/").get_data(as_text=True)
    assert "switched off" in page
    assert 'href="/ask/"' not in client.get("/").get_data(as_text=True)


def test_switched_on_the_page_has_the_box_and_the_microphone(client):
    page = client.get("/ask/").get_data(as_text=True)
    assert 'id="ask-q"' in page and 'id="ask-mic"' in page
    assert '<option value="mr-IN">' in page, "Marathi first"
    assert page.index('value="mr-IN"') < page.index('value="en-IN"')
    assert "webkitSpeechRecognition" in page
    assert 'href="/ask/"' in client.get("/").get_data(as_text=True)


# ── a delivery challan against a BOQ ────────────────────────────────────────

def _dc_steps(qty="3", under=""):
    def submit(messages):
        return ("submit_dc", {"boq_id": BID,
                              "lines": [{"line_id": "bbbbbbbbbbbb", "qty": qty}],
                              "extras": [{"description": "Ball valve 25mm", "qty": "2",
                                          "unit": "Nos", "under_line_id": under}],
                              "dispatch_to": "Jamnagar", "questions": ""})
    return [("find_boq", {"query": "Sify"}),
            ("boq_lines", {"boq_id": BID, "query": "80mm butterfly"}),
            submit]


def test_a_dc_draft_opens_the_challan_form_prefilled_and_saves_nothing(client, boq_tip):
    PV.FAKE_SCRIPT = _script(*_dc_steps(under="bbbbbbbbbbbb"))
    before = _counts()
    rec = _ask(client, "Sify sathi DC banav: 80mm butterfly valve 3 nos, 2 ball valve 25mm tyachya khali")
    assert rec["kind"] == "draft" and rec["draft"]["kind"] == "dc", rec
    assert rec["tools_called"] == ["find_boq", "boq_lines", "submit_dc"]
    page = client.get("/ask/").get_data(as_text=True)
    assert f'href="/ask/draft/{rec["id"]}"' in page

    form = client.get(f"/ask/draft/{rec['id']}").get_data(as_text=True)
    assert 'action="/dc/create?boq=' in form, "the form posts to the challan's own route"
    assert "Drafted by AI" in form and "Nothing is saved yet" in form
    assert 'value="Ball valve 25mm"' in form
    assert 'value="Jamnagar"' in form
    assert re.search(r'id="c_bbbbbbbbbbbb" checked', form), "the drafted line is ticked"
    assert not re.search(r'id="c_cccccccccccc" checked', form), "only the drafted line"
    assert 'id="qn_bbbbbbbbbbbb" value="3"' in form, "at the said quantity, in Nos"
    sel = form[form.index('name="xi_after"'):].split("</select>")[0]
    assert 'value="bbbbbbbbbbbb" selected' in sel, "printed under its line"
    assert _counts() == before, "the AI saved a document"


def test_a_dc_with_no_boq_opens_the_standalone_form(client):
    PV.FAKE_SCRIPT = _script(("submit_dc", {"boq_id": "", "extras": [
        {"description": "Nut bolts M16", "qty": "50", "unit": "Kg"}], "questions": ""}))
    rec = _ask(client, "DC banav 50 kg nut bolts site la")
    form = client.get(f"/ask/draft/{rec['id']}").get_data(as_text=True)
    assert 'action="/dc/create?noboq=1"' in form
    assert 'value="Nut bolts M16"' in form


def test_a_draft_with_an_invented_line_goes_back_once_then_is_refused(client, boq_tip):
    bad = ("submit_dc", {"boq_id": BID, "lines": [{"line_id": "zzzzzzzzzzzz", "qty": "1"}]})
    seen = []

    def watch(messages):
        seen.append(messages[-1])
        return bad
    PV.FAKE_SCRIPT = _script(bad, watch)
    rec = _ask(client, "DC banav Sify")
    assert rec["kind"] == "error" and rec["draft"] is None
    assert "not a priced line" in rec["answer"]
    assert seen[0]["role"] == "tool" and seen[0]["result"]["problems"], \
        "the problems went back to the model"


def test_the_retry_goes_to_the_strong_model(client, boq_tip, monkeypatch):
    models = []
    steps = [("submit_dc", {"boq_id": BID, "lines": [{"line_id": "nope", "qty": "1"}]}),
             ("submit_dc", {"boq_id": BID, "lines": [{"line_id": "bbbbbbbbbbbb", "qty": "1"}]})]

    def run(system, messages, tools, model):
        models.append(model)
        return _reply_tool(*steps.pop(0))
    PV.FAKE_SCRIPT = run
    rec = _ask(client, "DC banav Sify")
    assert rec["kind"] == "draft"
    assert models == ["fake-small", "fake-strong"]


# ── the other three documents ───────────────────────────────────────────────

def _vendor():
    STORE.setdefault("addresses", {})["v-ai"] = {
        "id": "v-ai", "label": "Valve House", "type": "vendor", "company": "Valve House Pvt Ltd",
        "line1": "Plot 4", "city": "Pune", "gstin": "27AAAAA0000A1Z5"}
    return "v-ai"


def test_an_inquiry_draft_opens_the_inquiry_form(client, boq_tip):
    vid = _vendor()
    PV.FAKE_SCRIPT = _script(("submit_inquiry", {
        "boq_id": BID, "lines": [{"line_id": "dddddddddddd", "qty": "2", "make": "SANT"}],
        "vendor_party_id": vid}))
    before = _counts()
    rec = _ask(client, "Valve House la product inquiry banav 150mm butterfly 2 nos SANT")
    form = client.get(f"/ask/draft/{rec['id']}").get_data(as_text=True)
    assert 'action="/po/create?boq=' in form
    assert "Valve House Pvt Ltd" in form
    assert _counts() == before


def test_a_po_draft_opens_the_purchase_order_form(client):
    vid = _vendor()
    PV.FAKE_SCRIPT = _script(("submit_po", {
        "vendor_party_id": vid, "items": [{"description": "GI pipe 50NB", "qty": "10",
                                           "unit": "Mtr", "rate": "450"}]}))
    before = _counts()
    rec = _ask(client, "Valve House la PO banav 10 meter GI pipe 50NB 450 rate")
    form = client.get(f"/ask/draft/{rec['id']}").get_data(as_text=True)
    assert 'action="/purchase/create"' in form
    assert 'value="GI pipe 50NB"' in form and 'value="450"' in form
    assert re.search(r'<option value="v-ai"[^>]*selected', form), "the vendor is chosen"
    assert _counts() == before


def test_a_po_vendor_must_be_a_vendor(client):
    STORE.setdefault("addresses", {})["s-ai"] = {"id": "s-ai", "label": "Site", "type": "site"}
    assert "not a vendor" in " ".join(D.validate("po", {"vendor_party_id": "s-ai",
                                                        "items": [{"description": "x"}]}))


def test_an_expense_draft_opens_the_charge_form_and_the_bill_is_still_compulsory(client):
    STORE.setdefault("projects", {})["p-blr"] = {"id": "p-blr", "name": "Bangalore Sify"}
    PV.FAKE_SCRIPT = _script(("charge_heads", {}), ("submit_expense", {
        "project_id": "p-blr", "head": "Food & Meals", "description": "Site team party",
        "amount": "50000"}))
    before = _counts()
    rec = _ask(client, "Bangalore site var 50000 jevan kharcha taak")
    form = client.get(f"/ask/draft/{rec['id']}").get_data(as_text=True)
    assert 'action="/charge/new"' in form and 'value="50000"' in form
    assert re.search(r'<option value="p-blr" selected', form)
    assert 'name="attachment"' in form, "the bill upload is still on the form"
    assert _counts() == before
    STORE["projects"].pop("p-blr", None)


def test_an_unknown_expense_head_is_a_problem():
    assert D.validate("expense", {"description": "x", "head": "Party"})


# ── who may open a draft ────────────────────────────────────────────────────

def test_another_user_cannot_open_my_draft(client, boq_tip):
    PV.FAKE_SCRIPT = _script(*_dc_steps())
    rec = _ask(client, "DC banav Sify 80mm 3")
    rec["user_id"] = "somebody-else"
    r = client.get(f"/ask/draft/{rec['id']}")
    assert r.status_code == 302 and "/ask/" in r.headers["Location"]


def test_a_draft_needs_the_documents_own_create_permission(client, boq_tip, monkeypatch):
    PV.FAKE_SCRIPT = _script(*_dc_steps())
    rec = _ask(client, "DC banav Sify 80mm 3")
    real = auth.has_perm
    monkeypatch.setattr(auth, "has_perm", lambda p: False if p == "dc.create" else real(p))
    r = client.get(f"/ask/draft/{rec['id']}")
    assert r.status_code == 302


# ── cost: logged, warned, never blocking ────────────────────────────────────

def test_every_request_is_logged_with_tokens_and_cost(client, boq_tip):
    PV.FAKE_SCRIPT = _script(*_dc_steps())
    rec = _ask(client, "DC banav Sify 80mm 3")
    assert rec["model_calls"] == 3 and rec["tokens_in"] == 2700
    assert "est_cost_usd" in rec and rec["priced"] is True


def test_past_the_rupee_warning_it_warns_the_owner_and_keeps_running(client, boq_tip, monkeypatch):
    monkeypatch.setenv("AI_MONTHLY_INR_WARN", "1")
    STORE["ai_calls"]["old"] = {"id": "old", "at": AG._now().strftime("%Y-%m-%d 00:00:01"),
                                "est_cost_usd": 1.0, "model_calls": 1, "user_id": "x"}
    assert AG.over_warning() and AG.cap_refusal() == ""
    page = client.get("/ask/").get_data(as_text=True)
    assert "past the" in page and "keeps running" in page
    PV.FAKE_SCRIPT = _script(*_dc_steps())
    assert _ask(client, "DC banav Sify 80mm 3")["kind"] == "draft"
    log = client.get("/ask/log").get_data(as_text=True)
    assert "PAST IT" in log and "no hard stop" in log


def test_a_hard_stop_still_exists_when_someone_sets_one(monkeypatch):
    monkeypatch.setenv("AI_MONTHLY_USD_CAP", "0.5")
    STORE["ai_calls"]["old"] = {"id": "old", "at": AG._now().strftime("%Y-%m-%d 00:00:01"),
                                "est_cost_usd": 1.0, "model_calls": 1}
    assert "usage limit" in AG.cap_refusal()


def test_default_warning_is_500_rupees_and_no_hard_stop(monkeypatch):
    for v in ("AI_MONTHLY_INR_WARN", "AI_MONTHLY_USD_CAP"):
        monkeypatch.delenv(v, raising=False)
    assert C.monthly_inr_warn() == 500.0 and C.monthly_usd_cap() == 0.0


# ── questions still work, on SF's own functions ─────────────────────────────

@pytest.mark.parametrize("domain", ["projects", "billing", "boq", "purchasing", "attendance"])
def test_every_question_tool_runs_on_sf_data(client, boq_tip, domain):
    import ai.ai_tools as T
    perms = auth.permissions_of(_owner())
    for tool in T.for_domain(domain, perms):
        out = T.run(domain, tool.name, {}, perms)
        assert isinstance(out, dict) and ("headline" in out or "error" in out), tool.name


def test_a_question_goes_through_the_question_path(client, boq_tip):
    rec = _ask(client, "Which RA bills are still outstanding?")
    assert rec["kind"] == "answer" and rec["domain"] == "billing"


# ── the MD briefs stay true to the drafts ───────────────────────────────────

@pytest.mark.parametrize("kind", sorted(D.KINDS))
def test_each_brief_names_every_field_its_draft_has(kind):
    brief = D.doc_brief(kind)
    fields = set(D.KINDS[kind]["schema"]["properties"]) - {"questions"}
    missing = sorted(f for f in fields if f"`{f}`" not in brief)
    assert not missing, f"docs/{kind}.md does not explain {missing}"


@pytest.mark.parametrize("kind", sorted(D.KINDS))
def test_each_brief_names_only_lookups_that_exist(kind):
    for name in re.findall(r"`(find_\w+|boq_lines|charge_heads)`", D.doc_brief(kind)):
        assert name in D.LOOKUPS, f"docs/{kind}.md names a lookup {name!r} that is gone"


def test_no_draft_kind_lacks_a_brief_or_a_prefill():
    for kind in D.KINDS:
        assert D.doc_brief(kind).strip()
        assert D.imported_of(kind, {}, "")["kind"] == kind


def test_anthropic_body_sends_no_temperature():
    """Current Claude models answer HTTP 400 to a temperature (prod, 9 Dec 2026)."""
    from ai import providers as PV
    body = PV._anthropic_body("sys", [{"role": "user", "text": "hi"}], None, "claude-haiku-5-5")
    assert "temperature" not in body
    assert body["model"] == "claude-haiku-5-5" and body["max_tokens"]

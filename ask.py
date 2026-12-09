"""
ask.py — the two pages of the AI assistant (8 December 2026). The logic lives
in the `ai/` package; this module is only the blueprint, named after its file
like every other (tests/test_page_reachability.py).

    /ask             ask.ask_page    ai.ask  Directors. Ask, or ask it to MAKE a document.
    /ask/draft/<id>  ask.open_draft  ai.ask  The drafted document's own create form,
                                             prefilled (GET only, nothing saved); the
                                             document's create permission is checked too.
    /ask/log         ask.usage_log   ai.log  OWNER ONLY. Every call: who, what, tokens,
                                             estimated cost, and the monthly warning.

SF port (9 December 2026, CLIENT_CHANGES.md §0 ninety-sixth block): the Sample
repo's assistant (8 December 2026) plus drafting (`ai/drafts.py`) and a
MICROPHONE: the browser's own speech recognition, Marathi by default, writes
what was said INTO the box, where it can be corrected before anything is sent.
No audio reaches this server or the model provider.

Both are registered in `auth.ROUTE_PERMISSIONS` like every other route.

The conversation is NOT kept in the cookie: the session holds only the ids of
this session's `ai_calls` rows (a cookie is capped at about 4 KB and an answer
can be longer). A row is shown only to the user who asked it.

When `AI_ENABLED` is off, /ask still answers 200 with a page saying the
assistant is switched off — the gate decided the route, and a 404 would make
the gate and the page disagree about whether it exists.
"""

import re

from flask import Blueprint, redirect, request, session, url_for

import ai.agent as AG
import ai.config as C
import ai.drafts as AD
import ai.router as RT
import branding as B
import pipeline as P
from chrome import BASE_STYLES, _nav
from dashboard import REGISTER_STYLES
from store import STORE

ask_bp = Blueprint("ask", __name__, url_prefix="/ask")

SESSION_TURNS = "ai_turns"
KEEP_TURNS = 8
LOG_ROWS = 200

SUGGESTIONS = [
    "Prudent Teqtis sathi Jamnagar BOQ madhun DC banav: 80mm butterfly valve 4 nos",
    "Bangalore site var 50000 jevan kharcha taak",
    "Which RA bills are still outstanding?",
    "Show me the profit and loss of every project.",
    "Total spend per vendor",
]

# The speech-recognition languages offered on the mic (9 Dec 2026). Marathi
# first: it is what the Director speaks. The browser does the recognition.
VOICE_LANGS = (("mr-IN", "मराठी"), ("hi-IN", "हिंदी"), ("en-IN", "English"))

ASK_STYLES = """
<style>
  .ask-wrap { max-width: 880px; }
  .ask-turn { background:#fff; border:1px solid var(--border); border-radius:var(--radius);
              padding:.9rem 1.1rem; margin-bottom:.9rem; }
  .ask-q { font-weight:700; color:var(--navy); margin-bottom:.45rem; }
  .ask-a { font-size:.95rem; line-height:1.55; }
  .ask-a ul { margin:.3rem 0 .3rem 1.2rem; }
  .ask-meta { font-size:.74rem; color:var(--muted); margin-top:.5rem; }
  .ask-warn { border-left:4px solid #d97706; }
  .ask-form textarea { width:100%; min-height:4.2rem; font:inherit; padding:.6rem .7rem;
                       border:1px solid var(--border); border-radius:var(--radius); }
  .ask-row { display:flex; gap:.6rem; margin-top:.6rem; flex-wrap:wrap; align-items:center; }
  .ask-chips { display:flex; gap:.45rem; flex-wrap:wrap; margin:.2rem 0 1rem; }
  .ask-chip { font-size:.8rem; padding:.3rem .7rem; border-radius:999px; border:1px solid var(--border);
              background:var(--surface); cursor:pointer; }
  .ask-note { font-size:.8rem; color:var(--muted); margin-top:1rem; }
  .ask-tiles { display:grid; grid-template-columns:repeat(auto-fill,minmax(190px,1fr)); gap:.8rem;
               margin-bottom:1.1rem; }
  .ask-tile { background:#fff; border:1px solid var(--border); border-radius:var(--radius);
              padding:.8rem 1rem; }
  .ask-tile .lbl { font-size:.72rem; font-weight:700; text-transform:uppercase; color:var(--muted); }
  .ask-tile .val { font-size:1.3rem; font-weight:700; color:var(--navy); }
  .ask-log td { vertical-align:top; font-size:.82rem; }
  .ask-log td.q { min-width:14rem; }
  .ask-log td:first-child { white-space:nowrap; }
  .ask-mic { display:flex; gap:.4rem; align-items:center; }
  .ask-mic select { font:inherit; padding:.35rem .4rem; border:1px solid var(--border);
                    border-radius:var(--radius); }
  #ask-mic.rec { background:#b91c1c; border-color:#b91c1c; color:#fff; }
  .ask-mic-state { font-size:.8rem; color:var(--muted); }
  .ask-open { display:inline-block; margin-top:.5rem; }
  .ask-warnbar { background:#fff7ed; border:1px solid #fed7aa; color:#9a3412;
                 border-radius:var(--radius); padding:.6rem .9rem; margin-bottom:1rem; font-size:.88rem; }
</style>
"""

CHIP_SCRIPT = """
<script>
document.querySelectorAll('.ask-chip').forEach(function (b) {
  b.addEventListener('click', function () {
    var t = document.getElementById('ask-q');
    t.value = b.getAttribute('data-q'); t.focus();
  });
});
</script>
"""

# ⚠ The MICROPHONE (9 Dec 2026). The browser's own SpeechRecognition, so it
#   costs nothing here: the words land IN THE BOX and nothing is sent until
#   the Director presses the button, so a misheard word is fixed first.
#   Chrome, Edge and Safari have it; where it is missing (Firefox) the button
#   is not drawn and the phone keyboard's own mic does the same job. The
#   browser's recogniser is Google's or Apple's service, not this server.
#   Plain text, SINGLE braces: spliced into the page, never an f-string.
MIC_SCRIPT = r"""
<script>
(function () {
  var R = window.SpeechRecognition || window.webkitSpeechRecognition;
  var btn = document.getElementById('ask-mic'), box = document.getElementById('ask-q');
  var lang = document.getElementById('ask-lang'), state = document.getElementById('ask-mic-state');
  if (!R || !btn || !box) { if (btn) btn.parentNode.style.display = 'none'; return; }
  var rec = null, on = false, base = '';
  function stop() { on = false; btn.textContent = '🎤 Speak'; btn.classList.remove('rec');
                    state.textContent = ''; }
  btn.addEventListener('click', function () {
    if (on && rec) { rec.stop(); return; }
    rec = new R(); rec.lang = lang.value; rec.interimResults = true; rec.continuous = true;
    base = box.value ? box.value.replace(/\s*$/, ' ') : '';
    rec.onresult = function (e) {
      var fin = '', mid = '';
      for (var i = 0; i < e.results.length; i++) {
        if (e.results[i].isFinal) fin += e.results[i][0].transcript;
        else mid += e.results[i][0].transcript;
      }
      box.value = base + fin + mid;
    };
    rec.onerror = function (e) {
      state.textContent = e.error === 'not-allowed'
        ? 'Microphone permission was refused in the browser.' : 'Could not hear that (' + e.error + ').';
    };
    rec.onend = stop;
    try { rec.start(); on = true; btn.textContent = '■ Stop'; btn.classList.add('rec');
          state.textContent = 'Listening… speak, then press Stop and check the words.'; }
    catch (err) { state.textContent = 'The microphone could not start.'; }
  });
})();
</script>
"""


def _shell(title: str, body: str) -> str:
    return f'''<!DOCTYPE html><html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{B.page_title(title)}</title>{B.HEAD_ICON}
  {BASE_STYLES}{REGISTER_STYLES}{ASK_STYLES}
</head>
<body>
{_nav()}
<main>
{body}
</main>
</body></html>'''


def _user():
    import auth
    return auth.current_user() or {}


def _perms() -> set:
    import auth
    return set(auth.permissions_of(auth.current_user()))


def _demo_on() -> bool:
    import auth
    return auth.demo_data_on()


# =============================================================================
# RENDERING AN ANSWER — escaped first, then two harmless marks put back
# =============================================================================

_BOLD = re.compile(r"\*\*(.+?)\*\*")


def render_answer(text: str) -> str:
    """Plain text to HTML: everything escaped, then **bold** and '- ' bullets."""
    out, items = [], []

    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
            items.clear()

    for line in str(text or "").splitlines():
        s = _BOLD.sub(r"<b>\1</b>", P.esc(line.strip()))
        if re.match(r"^(-|\*|&bull;|\d+\.)\s+", line.strip()):
            items.append(re.sub(r"^(-|\*|\d+\.)\s+", "", s))
            continue
        flush()
        if s:
            out.append(f"<p>{s}</p>")
    flush()
    return "".join(out)


def _table(rows: list) -> str:
    if not rows:
        return ""
    cols = list(rows[0].keys())
    head = "".join(f"<th>{P.esc(c.replace('_', ' '))}</th>" for c in cols)
    body = "".join("<tr>" + "".join(f"<td>{P.esc('' if r.get(c) is None else r.get(c))}</td>"
                                    for c in cols) + "</tr>" for r in rows)
    return (f'<div class="reg-card" style="overflow-x:auto"><table class="reg-table">'
            f'<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def _turn_html(rec: dict) -> str:
    warn = " ask-warn" if rec.get("grounded") is False or rec.get("kind") == "error" else ""
    dom = str(rec.get("domain") or "")
    area = (RT.LABELS.get(dom, "") if not dom.startswith("draft:")
            else "Draft · " + AD.KINDS.get(dom[6:], {}).get("label", ""))
    meta = P.esc(f"{rec.get('at', '')[11:16]}" + (f" · {area}" if area else ""))
    open_btn = (f'<a class="btn ask-open" href="{url_for("ask.open_draft", id=rec["id"])}">'
                f'Open the draft form &#8594;</a>' if rec.get("draft") else "")
    return (f'<div class="ask-turn{warn}"><div class="ask-q">{P.esc(rec.get("question"))}</div>'
            f'<div class="ask-a">{render_answer(rec.get("answer"))}</div>{open_btn}'
            f'{_table(rec.get("fallback_rows") or [])}'
            f'<div class="ask-meta">{meta}</div></div>')


def _my_turns() -> list:
    uid = _user().get("id")
    log = AG.log()
    return [log[i] for i in session.get(SESSION_TURNS, [])
            if i in log and log[i].get("user_id") == uid]


# =============================================================================
# /ask
# =============================================================================

@ask_bp.route("/", methods=["GET", "POST"])
def ask_page():
    import auth
    if not C.enabled():
        owner_hint = ""
        if auth.has_perm("ai.log"):
            owner_hint = ('<p class="ask-note">To switch it on, set <code>AI_ENABLED=true</code>, '
                          '<code>AI_PROVIDER</code> and its API key in <code>.env</code>, then restart. '
                          'See ABOUT.md §2r.</p>')
        return _shell("Ask", f"""
  <div class="page-top"><h1>Ask <span>AI assistant</span></h1></div>
  <div class="ask-wrap"><div class="ask-turn">The AI assistant is switched off.</div>{owner_hint}</div>""")

    if request.method == "POST":
        if request.form.get("action") == "clear":
            session[SESSION_TURNS] = []
            return redirect(url_for("ask.ask_page"))
        rec = AG.handle(request.form.get("question", ""), _user(), _perms(),
                        history=_my_turns(), demo_data_on=_demo_on())
        session[SESSION_TURNS] = (session.get(SESSION_TURNS, []) + [rec["id"]])[-KEEP_TURNS:]
        return redirect(url_for("ask.ask_page"))

    turns = "".join(_turn_html(r) for r in _my_turns())
    chips = "".join(f'<button type="button" class="ask-chip" data-q="{P.esc(s)}">{P.esc(s)}</button>'
                    for s in SUGGESTIONS)
    log_link = (f' &middot; <a href="{url_for("ask.usage_log")}">Usage and cost</a>'
                if auth.has_perm("ai.log") else "")
    # The monthly WARNING (9 Dec 2026: warn, keep running) — the Owner's alone,
    # because the figure is the vendor's cost.
    warnbar = ""
    if auth.has_perm("ai.log") and AG.over_warning():
        warnbar = (f'<div class="ask-warnbar">AI spend this month is about '
                   f'&#8377;{AG.spend_this_month_inr():,.0f}, past the &#8377;'
                   f'{C.monthly_inr_warn():,.0f} warning. It keeps running; see '
                   f'<a href="{url_for("ask.usage_log")}">Usage and cost</a>.</div>')
    langs = "".join(f'<option value="{c}">{n}</option>' for c, n in VOICE_LANGS)
    return _shell("Ask", f"""
  <div class="page-top"><h1>Ask <span>AI assistant</span></h1></div>
  <div class="ask-wrap">
    {warnbar}{turns}
    <form method="post" class="ask-form">
      <textarea id="ask-q" name="question" maxlength="800" required
        placeholder="Say or type what you need: a challan, product inquiry, PO or expense to make, or a question about projects, bills and dues"></textarea>
      <div class="ask-chips">{chips}</div>
      <div class="ask-row">
        <button class="btn" type="submit">Send</button>
        <span class="ask-mic"><button class="btn btn-ghost" type="button" id="ask-mic">&#127908; Speak</button>
          <select id="ask-lang" aria-label="Speech language">{langs}</select></span>
        <button class="btn btn-ghost" type="submit" name="action" value="clear" formnovalidate>Clear</button>
        <span class="ask-mic-state" id="ask-mic-state"></span>
      </div>
    </form>
    <p class="ask-note">Answers are read from this app's records. A document the assistant
      drafts opens as its normal form and is <b>never saved until you press Save</b>.
      Check an important figure on the document it names before you act on it.{log_link}</p>
  </div>
  {CHIP_SCRIPT}{MIC_SCRIPT}""")


# =============================================================================
# /ask/log — Owner only
# =============================================================================

@ask_bp.route("/log")
def usage_log():
    rows = sorted(AG.log().values(), key=lambda r: str(r.get("at", "")), reverse=True)
    month = [r for r in rows if str(r.get("at", "")).startswith(AG._now().strftime("%Y-%m"))]
    m_calls = [r for r in month if r.get("model_calls", 0) > 0]
    avg = (sum(float(r.get("est_cost_usd") or 0) for r in m_calls) / len(m_calls)) if m_calls else 0.0
    avg_in = (sum(int(r.get("tokens_in") or 0) for r in m_calls) / len(m_calls)) if m_calls else 0
    avg_out = (sum(int(r.get("tokens_out") or 0) for r in m_calls) / len(m_calls)) if m_calls else 0
    unpriced = sum(1 for r in month if r.get("priced") is False)
    status = "; ".join(C.problems()) or "ready"
    tiles = f"""
  <div class="ask-tiles">
    <div class="ask-tile"><div class="lbl">Requests today</div>
      <div class="val">{AG.usage_today()} / {C.daily_call_cap()}</div></div>
    <div class="ask-tile"><div class="lbl">Est. spend this month</div>
      <div class="val">&#8377;{AG.spend_this_month_inr():,.2f}</div>
      <div class="ask-note">${AG.spend_this_month():.4f} &middot; warning at &#8377;{C.monthly_inr_warn():,.0f}
        {"&middot; <b>PAST IT</b>" if AG.over_warning() else ""}
        {f"&middot; hard stop ${C.monthly_usd_cap():.2f}" if C.monthly_usd_cap() else "&middot; no hard stop"}</div></div>
    <div class="ask-tile"><div class="lbl">Avg per question (month)</div>
      <div class="val">${avg:.5f}</div><div class="ask-note">{int(avg_in)} tokens in, {int(avg_out)} out</div></div>
    <div class="ask-tile"><div class="lbl">Setup</div>
      <div class="val" style="font-size:.95rem">{P.esc(C.provider() or '-')} · {P.esc(C.model_small())} · {P.esc(C.tier())}</div>
      <div class="ask-note">{'on' if C.enabled() else 'OFF'} · {P.esc(status)}</div></div>
  </div>"""
    note = (f'<p class="ask-note">{unpriced} call(s) this month used a model missing from '
            f'ai/pricing.py and were costed at the high fallback rate.</p>' if unpriced else "")
    body_rows = "".join(
        f'<tr><td>{P.esc(r.get("at"))}</td><td>{P.esc(r.get("user_name"))}</td>'
        f'<td>{P.esc(r.get("kind"))}</td><td>{P.esc(r.get("domain"))}</td>'
        f'<td>{P.esc(", ".join(r.get("tools_called") or []))}</td>'
        f'<td>{"" if r.get("grounded") is None else ("yes" if r.get("grounded") else "NO")}</td>'
        f'<td class="num">{int(r.get("tokens_in") or 0)} / {int(r.get("tokens_out") or 0)}</td>'
        f'<td class="num">${float(r.get("est_cost_usd") or 0):.5f}</td>'
        f'<td class="num">{int(r.get("latency_ms") or 0)} ms</td>'
        f'<td class="q">{P.esc(r.get("question"))}<div class="ask-note">'
        f'{P.esc(str(r.get("answer") or "")[:300])}</div>'
        f'{"<div class=ask-note>" + P.esc(r.get("error")) + "</div>" if r.get("error") else ""}</td></tr>'
        for r in rows[:LOG_ROWS])
    return _shell("Ask: usage", f"""
  <div class="page-top"><h1>Ask <span>Usage and cost</span></h1></div>
  {tiles}{note}
  <div class="reg-card" style="overflow-x:auto"><table class="reg-table ask-log">
    <thead><tr><th>When</th><th>User</th><th>Kind</th><th>Area</th><th>Tools</th><th>Grounded</th>
      <th>Tokens in / out</th><th>Est. cost</th><th>Time</th><th>Question and answer</th></tr></thead>
    <tbody>{body_rows or '<tr><td colspan="10">No questions yet.</td></tr>'}</tbody></table></div>
  <p class="ask-note">Costs are ESTIMATES from ai/pricing.py. The provider's own bill is the truth.</p>""")


# =============================================================================
# GET /ask/draft/<id> — the drafted document's own form (9 December 2026)
# =============================================================================

@ask_bp.route("/draft/<id>")
def open_draft(id: str):
    """
    Render the drafted document's create form through its `imported=` seam.
    A GET, and nothing is saved: the form posts to the document's own create
    route, where every rule runs on the person's Save.

    ⚠ Two checks besides `ai.ask` (the registry's): the draft is the CALLER'S
      own row, and the caller holds that document's create permission — the
      seam renders a form whose Save would otherwise be refused anyway.
    """
    import auth
    rec = AG.log().get(id) or {}
    imp = rec.get("draft")
    if not imp or rec.get("user_id") != _user().get("id"):
        return redirect(url_for("ask.ask_page"))
    kind = AD.KINDS.get(imp.get("kind")) or {}
    if not kind or not auth.has_perm(kind["perm"]):
        return redirect(url_for("ask.ask_page"))
    return AD.open_form(imp) or redirect(url_for("ask.ask_page"))

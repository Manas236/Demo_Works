"""
itemfind.py — type-to-search on every material / item picker
=============================================================

1 December 2026, CLIENT_CHANGES.md §0 ninety-fourth block (client call, no
charge). On the call: staff raising a PO type "pipe" and expect every pipe to
appear; instead they scroll a long dropdown. Pressing "A" should show the items
whose name starts with A, then "AB" narrows it. They want it on EVERY document
where a material is picked.

What it is — a PROGRESSIVE ENHANCEMENT of the existing <select>
---------------------------------------------------------------
A `<select data-find="item">` keeps its place in the DOM, its `name`, its
options and its value. It is visually hidden but still posts, so **every POST,
every `resolve()`, every validation and every stored record is unchanged** —
the server never learns the box exists. A text box takes the select's place;
focus opens ONE shared floating panel listing the select's options (optgroup
headers kept), and typing filters it live.

* **Matching** — `norm()` lowercases and turns `. - / , ( )` (and the `·` `—`
  `–` the option labels use as separators) and runs of whitespace into single
  spaces, on both sides. The option's `data-s` is matched when present, else
  its text. Every query word must match. A ONE-character word matches only a
  word that STARTS with it ("a" means A-names, not every name with an a in it);
  two or more characters also match anywhere. Ranked: the whole name starts
  with the query, then a word starts with it, then contained anywhere; ties
  keep the select's own order (within its optgroup). The matched part is bold.
* **Picking** sets `select.value` and dispatches bubbling `input` and `change`,
  so every existing handler — rate / HSN / Make prefill, `onSpecPicked()`,
  `fillFromSpec(i, v)`, `{pfx}Pick(this)` — runs exactly as it did.
* **The box follows the select**: on load, after any change, after a
  programmatic `.value =` / `.selectedIndex =` (an own-property hook on each
  enhanced select), when its options are replaced (MutationObserver), and when
  it is disabled / enabled. `itemFind.sync(sel)` is exported for callers that
  want to say so out loud.
* **Rows added later are enhanced automatically** — a MutationObserver and an
  idempotent marker (`data-find-on`), never double-wrapped.

The boqpick FILTER (`itemFind.filterRows`) uses the same matcher, so the
tick-box tables and the dropdowns cannot disagree about what "pipe 50" means.

Rules
-----
* **Opt-in only**: nothing without `data-find="item"` is touched.
* **Never on a print route.** `assets()` is called only by create / edit form
  builders; `tests/test_itemfind.py` asserts no print route carries it.
* **Exactly once per page** — each form arranges that (`tests/test_itemfind.py`
  counts it), and the script guards itself as well.

A LEAF: imports nothing at all (`formdraft.py`'s standard,
`tests/test_import_directions.py`). Plain strings with SINGLE braces: they are
spliced into pages as VALUES, never re-parsed as f-strings or `.format()`
templates — and never through `%` formatting (`width:100%`).
"""

# The opt-in attribute, exactly as it appears on a <select>. Leading space so
# a caller can splice it straight into a tag.
ATTR = ' data-find="item"'
MARKER = 'data-find="item"'

# The first line of the component's script — what "loaded exactly once"
# counts. A comment and not an `id=` on the tag: `tests/test_hardening.py`
# balances bare `<script>` against `</script>` on every form.
SCRIPT_ID = "itemfind-js"
SCRIPT_MARK = "/* itemfind-js */"

CSS = """
select[data-find-on]{position:absolute!important;width:1px!important;height:1px!important;
  padding:0!important;margin:-1px!important;border:0!important;overflow:hidden!important;
  clip:rect(0 0 0 0)!important;opacity:0!important;pointer-events:none!important;}
input.if-box.if-box{box-sizing:border-box;width:100%;min-width:8rem;
  padding-right:1.9rem;text-overflow:ellipsis;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6'%3E%3Cpath d='M0 0l5 6 5-6z' fill='%2364748b'/%3E%3C/svg%3E");
  background-repeat:no-repeat;background-position:right .6rem center;background-size:10px 6px;}
input.if-box.if-box:disabled{opacity:.6;cursor:not-allowed;}
#if-panel{position:fixed;z-index:2147483000;display:none;box-sizing:border-box;
  background:#fff;border:1px solid #cbd5e1;border-radius:8px;
  box-shadow:0 12px 32px rgba(15,23,42,.2);overflow-y:auto;overscroll-behavior:contain;
  -webkit-overflow-scrolling:touch;font-size:.86rem;padding:.25rem 0;text-align:left;}
#if-panel .if-grp{padding:.4rem .75rem .2rem;font-size:.68rem;font-weight:700;
  text-transform:uppercase;letter-spacing:.06em;color:#64748b;}
#if-panel .if-opt{padding:.45rem .75rem;cursor:pointer;line-height:1.3;color:#0f172a;
  white-space:normal;word-break:break-word;}
#if-panel .if-opt.on{background:#e0e7ff;}
#if-panel .if-opt.cur{font-weight:600;}
#if-panel .if-opt b{font-weight:700;color:#1e3a8a;background:#fef3c7;border-radius:2px;}
#if-panel .if-more,#if-panel .if-none{padding:.45rem .75rem;color:#64748b;font-style:italic;}
@media (pointer:coarse){#if-panel .if-opt{padding:.7rem .8rem;}}
.pk-find{display:flex;gap:.5rem;align-items:center;flex-wrap:wrap;margin:.2rem 0 .5rem;}
.pk-find input{flex:1 1 16rem;max-width:28rem;padding:.4rem .6rem;border:1px solid var(--border,#cbd5e1);
  border-radius:6px;font:inherit;}
.pk-find .pk-find-x{padding:.3rem .65rem;border:1px solid var(--border,#cbd5e1);border-radius:6px;
  background:#fff;cursor:pointer;font:inherit;line-height:1;}
.pk-find .pk-shown{font-size:.8rem;color:var(--muted,#64748b);}
"""

JS = r"""
(function () {
  if (window.itemFind) { return; }
  var LIMIT = 60;
  var SEP = /[.\-\/,()\u00b7\u2014\u2013]/g;
  var SEP1 = /[.\-\/,()\u00b7\u2014\u2013]/;

  /* -- THE MATCHER -- one copy, used by the picker and the boqpick filter -- */
  function norm(s) {
    return String(s == null ? '' : s).toLowerCase().replace(SEP, ' ')
      .replace(/\s+/g, ' ').replace(/^ | $/g, '');
  }
  function words(q) { var n = norm(q); return n ? n.split(' ') : []; }
  /* Does normalised `hay` satisfy every query word? */
  function hit(hay, ws) {
    for (var i = 0; i < ws.length; i++) {
      var w = ws[i];
      if (w.length === 1) {
        if (!(hay.charAt(0) === w || hay.indexOf(' ' + w) !== -1)) { return false; }
      } else if (hay.indexOf(w) === -1) { return false; }
    }
    return true;
  }
  /* 0 = the whole name starts with the query, 1 = a word does, 2 = anywhere. */
  function rank(hay, nq) {
    if (hay.indexOf(nq) === 0) { return 0; }
    if (hay.indexOf(' ' + nq) !== -1) { return 1; }
    return 2;
  }
  /* `text` normalised, with a map from each normalised index to the original. */
  function normMap(text) {
    var out = '', map = [], s = String(text || '');
    for (var i = 0; i < s.length; i++) {
      var c = s.charAt(i).toLowerCase();
      if (c.length !== 1) { c = s.charAt(i); }
      if (/\s/.test(c) || SEP1.test(c)) { c = ' '; }
      if (c === ' ' && (out === '' || out.charAt(out.length - 1) === ' ')) { continue; }
      out += c; map.push(i);
    }
    return {n: out, map: map};
  }
  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  /* `text` as HTML with every matched query word in <b>. */
  function mark(text, ws) {
    var s = String(text || '');
    if (!ws.length) { return esc(s); }
    var nm = normMap(s), on = [];
    for (var k = 0; k < s.length; k++) { on.push(false); }
    for (var i = 0; i < ws.length; i++) {
      var w = ws[i], from = 0, at;
      while ((at = nm.n.indexOf(w, from)) !== -1) {
        if (w.length > 1 || at === 0 || nm.n.charAt(at - 1) === ' ') {
          var a = nm.map[at], b = nm.map[at + w.length - 1];
          for (var j = a; j <= b; j++) { on[j] = true; }
        }
        from = at + 1;
      }
    }
    var h = '', open = false;
    for (var m = 0; m < s.length; m++) {
      if (on[m] && !open) { h += '<b>'; open = true; }
      if (!on[m] && open) { h += '</b>'; open = false; }
      h += esc(s.charAt(m));
    }
    return h + (open ? '</b>' : '');
  }

  /* -- THE SELECT, READ LIVE -- variant lists get repopulated -- */
  var HAY = (typeof WeakMap === 'function') ? new WeakMap() : null;
  function hayOf(o) {
    var h = HAY && HAY.get(o);
    if (h === undefined || h === null) {
      h = norm(o.getAttribute('data-s') || o.textContent);
      if (HAY) { HAY.set(o, h); }
    }
    return h;
  }
  /* [{label, opts:[option]}] in document order; ungrouped options get label ''. */
  function groupsOf(sel) {
    var out = [], loose = null, kids = sel.children;
    function take(o, list) {
      if (o.tagName !== 'OPTION' || o.disabled || o.value === '') { return; }
      list.push(o);
    }
    for (var i = 0; i < kids.length; i++) {
      var k = kids[i];
      if (k.tagName === 'OPTGROUP') {
        loose = null;
        var g = {label: k.label || k.getAttribute('label') || '', opts: []};
        for (var j = 0; j < k.children.length; j++) { take(k.children[j], g.opts); }
        if (g.opts.length) { out.push(g); }
      } else if (k.tagName === 'OPTION') {
        if (!loose) { loose = {label: '', opts: []}; out.push(loose); }
        take(k, loose.opts);
      }
    }
    return out.filter(function (g) { return g.opts.length; });
  }
  function blankOpt(sel) {
    var o = sel.options[0];
    return (o && o.value === '') ? o : null;
  }
  function curText(sel) {
    var o = sel.selectedIndex >= 0 ? sel.options[sel.selectedIndex] : null;
    return (o && o.value !== '') ? o.textContent.replace(/\s+/g, ' ').replace(/^ | $/g, '') : '';
  }

  /* -- ONE SHARED PANEL -- */
  var panel = null, cur = null, res = [], act = -1, startText = '';
  function getPanel() {
    if (panel) { return panel; }
    panel = document.createElement('div');
    panel.id = 'if-panel';
    panel.setAttribute('role', 'listbox');
    /* Keep focus in the box: a click on the panel must not blur it. */
    panel.addEventListener('mousedown', function (e) { e.preventDefault(); });
    panel.addEventListener('click', function (e) {
      var t = e.target.closest ? e.target.closest('.if-opt') : null;
      if (t && cur) { pick(res[+t.getAttribute('data-i')]); }
    });
    panel.addEventListener('mousemove', function (e) {
      var t = e.target.closest ? e.target.closest('.if-opt') : null;
      if (t) { setAct(+t.getAttribute('data-i'), false); }
    });
    document.body.appendChild(panel);
    return panel;
  }
  function place() {
    if (!cur || !panel) { return; }
    if (!cur.box.isConnected) { close(false); return; }
    var r = cur.box.getBoundingClientRect();
    var vv = window.visualViewport;
    var vh = vv ? vv.height + vv.offsetTop : window.innerHeight;
    var vw = document.documentElement.clientWidth || window.innerWidth;
    var below = vh - r.bottom - 8, above = r.top - 8;
    var want = Math.min(340, panel.scrollHeight + 2);
    var up = below < Math.min(want, 200) && above > below;
    var maxH = Math.max(120, Math.min(340, up ? above : below));
    var w = Math.min(Math.max(r.width, 300), vw - 16);
    var left = Math.max(8, Math.min(r.left, vw - w - 8));
    panel.style.maxHeight = maxH + 'px';
    panel.style.width = w + 'px';
    panel.style.left = left + 'px';
    if (up) {
      panel.style.top = '';
      panel.style.bottom = (window.innerHeight - r.top + 2) + 'px';
    } else {
      panel.style.bottom = '';
      panel.style.top = (r.bottom + 2) + 'px';
    }
  }
  function draw() {
    var p = getPanel(), sel = cur.sel, ws = words(cur.box.value), nq = ws.join(' ');
    var groups = groupsOf(sel), h = '', n = 0, total = 0;
    res = [];
    for (var g = 0; g < groups.length; g++) {
      var list = [];
      for (var i = 0; i < groups[g].opts.length; i++) {
        var o = groups[g].opts[i], hy = hayOf(o);
        if (!ws.length || hit(hy, ws)) {
          list.push({o: o, r: ws.length ? rank(hy, nq) : 0, i: i});
        }
      }
      if (ws.length) {
        list.sort(function (a, b) { return (a.r - b.r) || (a.i - b.i); });
      }
      total += list.length;
      if (!list.length || n >= LIMIT) { continue; }
      if (groups[g].label) { h += '<div class="if-grp">' + esc(groups[g].label) + '</div>'; }
      for (var k = 0; k < list.length && n < LIMIT; k++, n++) {
        var op = list[k].o, isCur = op.selected && op.value === sel.value;
        res.push(op);
        h += '<div class="if-opt' + (isCur ? ' cur' : '') + '" role="option" id="if-o-' + n
          + '" data-i="' + n + '"'
          + (op.title ? ' title="' + esc(op.title) + '"' : '') + '>'
          + mark(op.textContent.replace(/\s+/g, ' ').replace(/^ | $/g, ''), ws) + '</div>';
      }
    }
    if (!total) { h = '<div class="if-none">No items match</div>'; }
    else if (total > n) {
      h += '<div class="if-more">' + (total - n) + ' more, keep typing</div>';
    }
    p.innerHTML = h;
    p.style.display = 'block';
    cur.box.setAttribute('aria-expanded', 'true');
    act = -1;
    if (!ws.length) {
      for (var a = 0; a < res.length; a++) { if (res[a].value === sel.value) { act = a; break; } }
    } else if (res.length) { act = 0; }
    place();
    setAct(act, true);
  }
  function setAct(i, scroll) {
    if (!panel) { return; }
    var old = panel.querySelector('.if-opt.on');
    if (old) { old.className = old.className.replace(/ on\b/g, ''); }
    act = i;
    var el = i >= 0 ? document.getElementById('if-o-' + i) : null;
    if (el) {
      el.className += ' on';
      if (cur) { cur.box.setAttribute('aria-activedescendant', el.id); }
      if (scroll && el.scrollIntoView) { el.scrollIntoView({block: 'nearest'}); }
    } else if (cur) { cur.box.removeAttribute('aria-activedescendant'); }
  }
  function open(box) {
    if (box.disabled) { return; }
    if (cur && cur.box !== box) { close(false); }
    cur = {box: box, sel: box._ifSel};
    startText = curText(cur.sel);
    draw();
  }
  function isOpen() { return !!(panel && panel.style.display === 'block' && cur); }
  /* Close the panel. `restore` puts the current pick's text back in the box. */
  function close(restore) {
    if (panel) { panel.style.display = 'none'; panel.innerHTML = ''; }
    if (cur) {
      cur.box.setAttribute('aria-expanded', 'false');
      cur.box.removeAttribute('aria-activedescendant');
      if (restore) { cur.box.value = curText(cur.sel); }
    }
    cur = null; res = []; act = -1;
  }
  function fire(sel) {
    var ev;
    ['input', 'change'].forEach(function (type) {
      try { ev = new Event(type, {bubbles: true}); }
      catch (e) { ev = document.createEvent('Event'); ev.initEvent(type, true, false); }
      sel.dispatchEvent(ev);
    });
  }
  function pick(o) {
    if (!cur || !o) { return; }
    var sel = cur.sel, box = cur.box, before = sel.value;
    close(false);
    sel.value = o.value;
    box.value = curText(sel);
    if (sel.value !== before) { fire(sel); }
  }
  /* Clearing the box and leaving it un-picks, where the select has a blank. */
  function settle(box) {
    var sel = box._ifSel;
    if (!sel || !sel.isConnected) { return; }
    if (!box.value.replace(/\s+/g, '') && blankOpt(sel) && sel.value !== '') {
      sel.value = '';
      fire(sel);
    }
    box.value = curText(sel);
  }

  /* The box's placeholder and name: the select's blank option, as words. */
  function label(box, sel) {
    var bl = blankOpt(sel);
    var hint = bl ? bl.textContent.replace(/^[\s\u2014\u2013\-]+|[\s\u2014\u2013\-]+$/g, '') : '';
    box.placeholder = hint ? hint + ' \u00b7 type to search' : 'Type to search';
    box.setAttribute('aria-label', sel.getAttribute('aria-label') || hint || 'Search items');
  }

  /* -- THE BOX FOLLOWS THE SELECT -- */
  function sync(sel) {
    var box = sel && sel._ifBox;
    if (!box) { return; }
    box.disabled = !!sel.disabled;
    label(box, sel);
    if (cur && cur.sel === sel) {
      if (sel.disabled || !sel.isConnected) { close(false); } else { draw(); return; }
    }
    if (document.activeElement !== box) { box.value = curText(sel); }
  }
  var VAL = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value');
  var IDX = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'selectedIndex');
  /* A programmatic `.value =` / `.selectedIndex =` resyncs the box. */
  function hook(sel) {
    try {
      [['value', VAL], ['selectedIndex', IDX]].forEach(function (p) {
        if (!p[1] || !p[1].set) { return; }
        Object.defineProperty(sel, p[0], {
          configurable: true, enumerable: true,
          get: function () { return p[1].get.call(this); },
          set: function (v) {
            p[1].set.call(this, v);
            var b = this._ifBox;
            if (b && document.activeElement !== b) { b.value = curText(this); }
          }
        });
      });
    } catch (e) { /* the box then follows through change events only */ }
  }

  var seq = 0;
  /* Is the select's parent a ROW of flex items? Then the box grows in it. */
  function rowFlex(sel) {
    try {
      var ps = window.getComputedStyle(sel.parentNode);
      return ps.display.indexOf('flex') !== -1 && ps.flexDirection.indexOf('column') === -1;
    } catch (e) { return false; }
  }
  function enhance(sel, flex) {
    if (!sel || sel.tagName !== 'SELECT' || sel._ifBox) { return; }
    /* A cloned row carries a dead box beside its select: drop it, build anew. */
    var prev = sel.previousElementSibling;
    if (sel.hasAttribute('data-find-on') && prev && prev.classList.contains('if-box')) {
      prev.parentNode.removeChild(prev);
    }
    var box = document.createElement('input');
    box.type = 'text';
    box.className = 'if-box';
    box.id = 'if-box-' + (++seq);
    box.setAttribute('autocomplete', 'off');
    box.setAttribute('autocapitalize', 'off');
    box.setAttribute('spellcheck', 'false');
    box.setAttribute('role', 'combobox');
    box.setAttribute('aria-autocomplete', 'list');
    box.setAttribute('aria-expanded', 'false');
    box.setAttribute('aria-controls', 'if-panel');
    label(box, sel);
    if (sel.title) { box.title = sel.title; }
    if (sel.style.maxWidth) { box.style.maxWidth = sel.style.maxWidth; }
    if (sel.style.fontSize) { box.style.fontSize = sel.style.fontSize; }
    if (flex === undefined) { flex = rowFlex(sel); }
    if (flex) { box.style.flex = '1 1 14rem'; }
    sel.parentNode.insertBefore(box, sel);
    sel.setAttribute('data-find-on', '1');
    sel.tabIndex = -1;
    sel._ifBox = box;
    box._ifSel = sel;
    hook(sel);
    box.value = curText(sel);
    box.disabled = !!sel.disabled;

    sel.addEventListener('change', function () { sync(sel); });
    sel.addEventListener('focus', function () { if (!box.disabled) { box.focus(); } });
    /* Focus selects the box's text so typing REPLACES the current pick's
       name; the mouseup of the click that focused it would undo that, so
       that one mouseup is swallowed. */
    var fresh = false;
    box.addEventListener('focus', function () {
      fresh = true; open(box); if (box.select) { box.select(); }
    });
    box.addEventListener('mouseup', function (e) { if (fresh) { e.preventDefault(); fresh = false; } });
    box.addEventListener('keydown', function () { fresh = false; });
    box.addEventListener('click', function () { if (!isOpen()) { open(box); } });
    box.addEventListener('input', function (e) {
      e.stopPropagation();
      if (!cur || cur.box !== box) { open(box); } else { draw(); }
    });
    box.addEventListener('keydown', function (e) {
      var k = e.key;
      if (k === 'Enter') {
        e.preventDefault();               /* never submits the form */
        if (isOpen() && cur.box === box) {
          if (act >= 0) { pick(res[act]); } else if (res.length && box.value) { pick(res[0]); }
        } else { open(box); }
      } else if (k === 'ArrowDown' || k === 'Down') {
        e.preventDefault();
        if (!isOpen() || cur.box !== box) { open(box); return; }
        setAct(Math.min(act + 1, res.length - 1), true);
      } else if (k === 'ArrowUp' || k === 'Up') {
        e.preventDefault();
        if (!isOpen() || cur.box !== box) { return; }
        setAct(Math.max(act - 1, 0), true);
      } else if (k === 'Escape' || k === 'Esc') {
        if (isOpen() && cur.box === box) {
          e.preventDefault();
          close(false);
          box.value = startText;
        }
      }
      /* Tab needs nothing here: the blur that follows closes and settles. */
    });
    box.addEventListener('blur', function () {
      if (cur && cur.box === box) { close(false); }
      settle(box);
    });
  }

  /* Every marked select under `root`. Each parent's layout is read BEFORE any
     box is inserted, so a redraw of many rows costs one style pass, not one
     per row. */
  function scan(root) {
    if (!root || !root.querySelectorAll) { return; }
    var l = [];
    if (root.matches && root.matches('select[data-find="item"]')) { l.push(root); }
    var q = root.querySelectorAll('select[data-find="item"]');
    for (var i = 0; i < q.length; i++) { if (!q[i]._ifBox) { l.push(q[i]); } }
    var flex = l.map(rowFlex);
    for (var j = 0; j < l.length; j++) { enhance(l[j], flex[j]); }
  }
  function ownerSelect(n) {
    while (n && n.nodeType === 1) {
      if (n.tagName === 'SELECT') { return n._ifBox ? n : null; }
      if (n.tagName !== 'OPTGROUP' && n.tagName !== 'OPTION') { return null; }
      n = n.parentNode;
    }
    return null;
  }
  function watch() {
    if (typeof MutationObserver !== 'function') { return; }
    new MutationObserver(function (recs) {
      var touched = [];
      for (var i = 0; i < recs.length; i++) {
        var r = recs[i];
        if (r.type === 'attributes') {
          if (r.target._ifBox) { touched.push(r.target); }
          continue;
        }
        var s = ownerSelect(r.target);
        if (s) { touched.push(s); }
        for (var j = 0; j < r.addedNodes.length; j++) {
          if (r.addedNodes[j].nodeType === 1) { scan(r.addedNodes[j]); }
        }
        if (cur && !cur.box.isConnected) { close(false); }
      }
      for (var t = 0; t < touched.length; t++) {
        if (HAY && touched[t].options) {
          for (var o = 0; o < touched[t].options.length; o++) { HAY['delete'](touched[t].options[o]); }
        }
        sync(touched[t]);
      }
    }).observe(document.documentElement, {childList: true, subtree: true,
                                          attributes: true, attributeFilter: ['disabled']});
  }
  window.addEventListener('scroll', function () { if (isOpen()) { place(); } }, true);
  window.addEventListener('resize', function () { if (isOpen()) { place(); } });
  if (window.visualViewport) {
    window.visualViewport.addEventListener('resize', function () { if (isOpen()) { place(); } });
  }
  /* A Resume or a refused save redraws server-side; the back-forward cache
     restores the page as it was. Either way the boxes re-read their selects. */
  window.addEventListener('pageshow', function () {
    var l = document.querySelectorAll('select[data-find-on]');
    for (var i = 0; i < l.length; i++) { sync(l[i]); }
  });

  /* -- THE BOQPICK FILTER -- hides rows only; a hidden row keeps its tick,
     its quantity and its place in the payload. `rows` is [{el, hay}]. */
  function filterRows(rows, q) {
    var ws = words(q), shown = 0;
    for (var i = 0; i < rows.length; i++) {
      var ok = !ws.length || hit(rows[i].hay, ws);
      rows[i].pass = ok;
      if (ok) { shown++; }
    }
    return {active: ws.length > 0, shown: shown};
  }

  window.itemFind = {norm: norm, words: words, hit: hit, rank: rank, mark: mark,
                     enhance: enhance, sync: sync, scan: scan, filterRows: filterRows};
  scan(document);
  watch();
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { scan(document); });
  }
})();
"""


def assets() -> str:
    """The component's stylesheet and script: ONE copy per page."""
    return (f'<style id="itemfind-css">{CSS}</style>'
            f'<script>{SCRIPT_MARK}{JS}</script>')

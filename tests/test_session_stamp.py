"""
The session stamp and "Keep me signed in" (8 December 2026,
CLIENT_CHANGES.md §0 block of 8 Dec 2026).

The client's three office staff left on 7 December 2026. Their role logins are
being RESET for the people who replace them, not deactivated - and before this
block a reset left every cookie minted with the old password working until its
12 hours ran out. These tests drive the real routes: a real /login, a real
reset at /users/edit, a real change at /account.

Every refusal is paired with a control that must still succeed, so a session
layer that simply refused everything could not pass.
"""

import datetime

import pytest

import auth
from store import STORE


def _user(name: str, role_ids: list, password: str = None) -> dict:
    # Every user this file minted goes, renamed ones included: a rename leaves
    # the old name reserved in its history (ABOUT.md §3 *User*).
    for uid in [u for u, rec in STORE["users"].items()
                if rec.get("created_by") == "stamp-test"
                and (rec.get("username") == name
                     or any(name in (e.get("from"), e.get("to"))
                            for e in rec.get(auth.USERNAME_HISTORY) or []))]:
        del STORE["users"][uid]
    return auth.create_user(name, name, password or f"pw-{name}-12345",
                            role_ids, created_by="stamp-test")


def _login(client, user, password=None, remember=False):
    data = {"username": user["username"],
            "password": password or f"pw-{user['username']}-12345"}
    if remember:
        data["remember"] = "1"
    resp = client.post("/login", data=data)
    assert resp.status_code in (302, 303)
    assert "/login" not in resp.headers.get("Location", "")
    return resp


def _signed_in(client) -> bool:
    return client.get("/account").status_code == 200


@pytest.fixture()
def owner(client):
    auth.ensure_builtin_roles()
    return _user("stamp-owner", ["role-owner"])


@pytest.fixture()
def staff(client):
    auth.ensure_builtin_roles()
    return _user("stamp-sales", ["role-sales-manager"])


@pytest.fixture()
def second(client):
    """A second browser - the departed employee's phone."""
    import app as app_module
    return app_module.app.test_client()


# ── A reset by an administrator ─────────────────────────────────────────────

def test_an_admin_password_reset_signs_out_the_old_device(owner, staff, client, second):
    _login(second, staff)
    assert _signed_in(second)

    _login(client, owner)
    resp = client.post(f"/users/edit/{staff['id']}", data={
        "display_name": staff["display_name"],
        "role_ids": staff["role_ids"],
        "password": "a-brand-new-password",
    })
    assert resp.status_code in (302, 303)

    assert not _signed_in(second), "the old phone is still signed in after a reset"
    # Control: the NEW password works, and the owner who did it is untouched.
    assert _signed_in(client)
    fresh = second.__class__(second.application)
    _login(fresh, staff, password="a-brand-new-password")
    assert _signed_in(fresh)


def test_saving_without_a_password_signs_nobody_out(owner, staff, client, second):
    _login(second, staff)
    _login(client, owner)
    client.post(f"/users/edit/{staff['id']}", data={
        "display_name": "Renamed display", "role_ids": staff["role_ids"],
        "password": "",
    })
    assert _signed_in(second)


def test_sign_out_everywhere_keeps_the_password(owner, staff, client, second):
    _login(second, staff)
    _login(client, owner)
    page = client.get(f"/users/edit/{staff['id']}").get_data(as_text=True)
    assert 'value="signout_all"' in page

    client.post(f"/users/edit/{staff['id']}", data={"action": "signout_all"})
    assert not _signed_in(second)
    # Control: same password still signs in.
    fresh = second.__class__(second.application)
    _login(fresh, staff)
    assert _signed_in(fresh)


def test_sign_out_everywhere_on_your_own_login_keeps_this_session(owner, client, second):
    _login(client, owner)
    _login(second, owner)
    client.post(f"/users/edit/{owner['id']}", data={"action": "signout_all"})
    assert _signed_in(client)
    assert not _signed_in(second)


# ── A change by the person themselves ───────────────────────────────────────

def test_changing_your_own_password_signs_out_your_other_devices(staff, client, second):
    _login(client, staff)
    _login(second, staff)
    resp = client.post("/account", data={
        "current_password": "pw-stamp-sales-12345",
        "new_password": "another-new-one-1", "confirm_password": "another-new-one-1",
    })
    assert "has been changed" in resp.get_data(as_text=True)
    assert _signed_in(client), "the device that changed the password was signed out"
    assert not _signed_in(second)


# ── What deliberately does NOT sign anybody out ─────────────────────────────

def test_a_username_rename_keeps_existing_sessions(owner, staff, client, second):
    """The rename contract (ABOUT.md §3 *User*) is unchanged by this block."""
    _login(second, staff)
    _login(client, owner)
    client.post(f"/users/edit/{staff['id']}", data={
        "username": "sales-new@samruddhifire.in",
        "display_name": staff["display_name"], "role_ids": staff["role_ids"],
    })
    assert auth.users()[staff["id"]]["username"] == "sales-new@samruddhifire.in"
    assert _signed_in(second)


def test_a_record_and_cookie_from_before_this_block_still_match(staff, client):
    """Absent on both sides is a match - the deploy signs nobody out."""
    staff.pop(auth.SESSION_STAMP_FIELD, None)
    with client.session_transaction() as s:
        s[auth.SESSION_KEY] = staff["id"]          # no "sv", no "t"
    assert _signed_in(client)


# ── Keep me signed in ───────────────────────────────────────────────────────

def _cookie_expiry(resp):
    header = next(h for h in resp.headers.getlist("Set-Cookie")
                  if h.startswith("session="))
    part = next(p for p in header.split(";") if p.strip().lower().startswith("expires="))
    from email.utils import parsedate_to_datetime
    return parsedate_to_datetime(part.split("=", 1)[1].strip())


def test_the_box_is_on_the_login_page_and_unticked(anon_client, staff):
    page = anon_client.get("/login").get_data(as_text=True)
    assert 'name="remember"' in page
    tag = page[page.index('id="remember"'):].split(">", 1)[0]
    assert "checked" not in tag


def test_unticked_cookie_lasts_the_working_day(staff, client):
    resp = _login(client, staff)
    left = _cookie_expiry(resp) - datetime.datetime.now(datetime.timezone.utc)
    assert datetime.timedelta(hours=11) < left <= datetime.timedelta(hours=12, minutes=1)


def test_ticked_cookie_lasts_thirty_days(staff, client):
    resp = _login(client, staff, remember=True)
    left = _cookie_expiry(resp) - datetime.datetime.now(datetime.timezone.utc)
    assert datetime.timedelta(days=29) < left <= datetime.timedelta(days=30, minutes=1)


def test_an_unticked_session_idle_past_12_hours_is_refused_server_side(staff, client):
    """The browser's Expires is not the guard - a copied cookie ignores it."""
    _login(client, staff)
    stale = auth._epoch() - (auth.SESSION_HOURS * 3600 + 60)
    with client.session_transaction() as s:
        s[auth.SESSION_SEEN_KEY] = stale
    assert not _signed_in(client)


def test_a_ticked_session_idle_past_12_hours_is_still_good(staff, client):
    _login(client, staff, remember=True)
    stale = auth._epoch() - (auth.SESSION_HOURS * 3600 + 60)
    with client.session_transaction() as s:
        s[auth.SESSION_SEEN_KEY] = stale
    assert _signed_in(client)


def test_a_ticked_session_idle_past_30_days_is_refused(staff, client):
    _login(client, staff, remember=True)
    with client.session_transaction() as s:
        s[auth.SESSION_SEEN_KEY] = auth._epoch() - (auth.REMEMBER_DAYS * 86400 + 60)
    assert not _signed_in(client)


def test_a_ticked_session_still_dies_on_a_password_reset(owner, staff, client, second):
    _login(second, staff, remember=True)
    _login(client, owner)
    client.post(f"/users/edit/{staff['id']}", data={
        "display_name": staff["display_name"], "role_ids": staff["role_ids"],
        "password": "reset-after-leaving-1",
    })
    assert not _signed_in(second)


# ── The second login domain ─────────────────────────────────────────────────

@pytest.mark.parametrize("name", ["yogesh@samruddhifire.in",
                                  "yogesh@samruddhifirepvtltd.in"])
def test_both_company_domains_are_accepted(name):
    assert auth.username_format_error(name) == ""


@pytest.mark.parametrize("name", ["yogesh@samruddhifire.com", "yogesh@gmail.com",
                                  "@samruddhifire.in", "a@b@samruddhifire.in"])
def test_other_addresses_are_still_refused(name):
    assert auth.username_format_error(name) != ""

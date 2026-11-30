"""Guest UX polish (item 18): dish proof by displayed name, no native dialogs, limits, H1s, wording, markup checks."""
import re
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.db_service import db_service

STATIC = Path(__file__).resolve().parent.parent / 'app' / 'static'
JS = STATIC / 'js'


def _claim(client, signer):
    uid = uuid.uuid4().hex[:6]
    item_id = db_service.add_food_item(f"Proof Dish {uid}", db_service.add_food_group(f"Proof Group {uid}"))
    res = client.post("/api/signup/food", json={"signer_name": signer, "signer_phone": "6105551234", "item_id": item_id})
    assert res.status_code == 200, res.text
    return res.json()["signup_id"]


def test_dish_proof_accepts_name_as_displayed():
    client = TestClient(app)
    base = f"ZZPolish Duet {uuid.uuid4().hex[:5]}"
    signup_id = _claim(client, base)
    displayed = f"  {base.upper()}   (Parent) "     # case, spacing and the junior "(Parent)" decoration
    res = client.request("DELETE", f"/api/signup/food/{signup_id}", json={"signer_name": displayed, "signer_phone": "(610) 555-1234"})
    assert res.status_code == 200, res.text


def test_dish_proof_still_rejects_wrong_name_or_phone():
    client = TestClient(app)
    base = f"ZZPolish Solo {uuid.uuid4().hex[:5]}"
    signup_id = _claim(client, base)
    wrong_name = client.request("DELETE", f"/api/signup/food/{signup_id}", json={"signer_name": "Someone Else (Parent)", "signer_phone": "6105551234"})
    wrong_phone = client.request("DELETE", f"/api/signup/food/{signup_id}", json={"signer_name": base, "signer_phone": "6105559999"})
    empty_name = client.request("DELETE", f"/api/signup/food/{signup_id}", json={"signer_name": "(Parent)", "signer_phone": "6105551234"})
    assert wrong_name.status_code == wrong_phone.status_code == empty_name.status_code == 403
    ok = client.request("DELETE", f"/api/signup/food/{signup_id}", json={"signer_name": base, "signer_phone": "6105551234"})
    assert ok.status_code == 200


@pytest.mark.parametrize('name', ['intake/food.js', 'intake/edit.js', 'intake/add-performance.js', 'intake/events.js',
                                  'signup.js', 'dashboard.js', 'guest-home.js'])
def test_guest_js_has_no_native_dialogs(name):
    files = [JS / name]
    if name == 'signup.js':
        files += sorted((JS / 'signup').glob('*.js'))
    for path in files:
        text = path.read_text(encoding='utf-8')
        assert not re.search(r'(?<![\w.$])(?:window\.)?(?:alert|prompt|confirm)\(', text), path.name


@pytest.mark.parametrize('path', ['/', '/signup', '/my-entry', '/schedule'])
def test_one_h1_on_each_rendered_guest_page(path):
    with TestClient(app) as client:
        html = client.get(path).text
    assert len(re.findall(r'<h1\b', html)) == 1, path


def test_inline_errors_are_not_live_regions():
    html = (STATIC / 'signup.html').read_text(encoding='utf-8')
    for tag in re.findall(r'<p id="err-[^>]*>', html):
        assert 'role="alert"' not in tag and 'aria-live' not in tag, tag
    assert 'id="error-summary" class="su-summary" role="alert"' in html


def test_guest_text_limits_match_server():
    signup = (STATIC / 'signup.html').read_text(encoding='utf-8')
    entry = (STATIC / 'index.html').read_text(encoding='utf-8')
    for html, ids in ((signup, ['song-title', 'movie-name', 'performer-name']),
                      (entry, ['edit-song-title', 'edit-movie-name', 'add-perf-song-title', 'add-perf-movie-name'])):
        for i in ids:
            assert re.search(rf'id="{i}"[^>]*maxlength="150"', html), i
    assert re.search(r'id="partner-name"[^>]*maxlength="100"', signup)
    assert re.search(r'id="edit-stage-notes"[^>]*maxlength="500"', entry)


def test_long_text_wraps_and_sticky_bar_has_clearance():
    assert 'overflow-wrap: anywhere' in (STATIC / 'css' / 'schedule.css').read_text(encoding='utf-8')
    assert 'overflow-wrap: anywhere' in (STATIC / 'css' / 'my-entry.css').read_text(encoding='utf-8')
    signup_css = (STATIC / 'css' / 'signup.css').read_text(encoding='utf-8')
    assert 'scroll-padding-bottom' in signup_css and 'scroll-margin-bottom' in signup_css


def test_age_group_labels_are_display_only():
    text = (JS / 'signup' / 'sections.js').read_text(encoding='utf-8')
    assert 'Junior (under 15)' in text and 'Adult (15 & above)' in text
    assert 'makeRadio("age_group", ag.name, ageGroupLabel(ag.name)' in text   # value stays ag.name

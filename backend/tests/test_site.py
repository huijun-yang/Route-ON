"""시연 서버용 접근 코드 잠금과 프론트엔드 화면 제공."""
import pytest

from app.core.config import settings

CODE = "Ab3+xY/z9="  # Render 자동 생성 값처럼 +, /, = 가 섞인 코드


@pytest.fixture()
def locked(monkeypatch):
    monkeypatch.setattr(settings, "site_access_code", CODE)


@pytest.fixture()
def dist(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log('ok')")
    (tmp_path / "index.html").write_text(
        '<html><head><meta name="kakao-js-key" content="__KAKAO_JS_KEY__"></head><body>ROUTEON</body></html>'
    )
    monkeypatch.setattr(settings, "frontend_dist", str(tmp_path))
    monkeypatch.setattr(settings, "kakao_javascript_key", "js-key-123")
    return tmp_path


def test_without_lock_everything_is_open(client):
    assert client.get("/").json()["service"] == "Route-ON API"
    assert client.get("/api/v1/health").status_code == 200


def test_locked_site_blocks_pages_and_api_without_code(client, locked):
    page = client.get("/")
    assert page.status_code == 403 and "접근 권한이 없습니다" in page.text
    assert page.headers["X-Robots-Tag"] == "noindex, nofollow"
    api = client.get("/api/v1/places/p1")
    assert api.status_code == 403 and api.json()["detail"] == "access code required"
    assert client.get("/api/v1/health").status_code == 200  # Render 상태 확인용은 열어 둠
    assert client.get("/?access=wrong").status_code == 403


def test_correct_code_sets_cookie_and_then_site_opens(client, locked, dist):
    from urllib.parse import quote

    r = client.get(f"/course/view/abc?access={quote(CODE, safe='')}&x=1", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/course/view/abc?x=1"  # 주소에서 코드는 지움
    assert "routeon_access" in r.headers["set-cookie"] and "HttpOnly" in r.headers["set-cookie"]

    page = client.get("/course/view/abc")  # 쿠키가 있으므로 열림
    assert page.status_code == 200 and "ROUTEON" in page.text
    assert client.get("/api/v1/health/db").status_code in (200, 503)
    assert client.post("/api/v1/places", json={
        "kakao_place_id": "z1", "name": "n", "address": "", "lat": 37.5, "lng": 127.0,
    }).status_code == 201


def test_plus_turned_into_space_still_works(client, locked):
    # QR 을 만들 때 인코딩하지 않으면 '+' 가 공백으로 들어옵니다
    r = client.get("/?access=Ab3 xY/z9=", follow_redirects=False)
    assert r.status_code == 303


def test_frontend_is_served_with_kakao_key_and_spa_fallback(client, dist):
    index = client.get("/")
    assert index.status_code == 200 and 'content="js-key-123"' in index.text
    assert "__KAKAO_JS_KEY__" not in index.text
    assert client.get("/assets/app.js").text == "console.log('ok')"
    assert "ROUTEON" in client.get("/course/view/some-share-id").text  # 화면 주소는 index.html
    assert client.get("/api/v1/nope").status_code == 404  # 없는 API 는 화면 대신 404
    assert client.get("/../../etc/passwd").status_code in (200, 404)
    assert "root:" not in client.get("/..%2F..%2Fetc%2Fpasswd").text


def test_robots_txt_disallows_all(client):
    assert "Disallow: /" in client.get("/robots.txt").text

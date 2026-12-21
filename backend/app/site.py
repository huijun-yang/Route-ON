"""시연 서버용: 접근 코드 잠금과 프론트엔드 화면 제공.

- 접근 코드(SITE_ACCESS_CODE)가 설정되어 있으면, 코드를 모르는 사람은 화면도 API 도 쓸 수 없습니다.
  QR 코드의 주소 끝에 ?access=<코드> 를 붙여 두면, 처음 들어올 때 쿠키를 받아 그 뒤로는 그냥 쓸 수 있습니다.
- FRONTEND_DIST 가 설정되어 있으면 React 빌드 결과를 같은 서버에서 제공합니다. (서버 하나로 배포)
"""
from __future__ import annotations

import hmac
from pathlib import Path
from urllib.parse import urlencode

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response

from app.core.config import settings

ACCESS_COOKIE = "routeon_access"
ACCESS_PARAM = "access"
COOKIE_MAX_AGE = 60 * 60 * 24 * 60  # 60일
# Render 의 상태 확인처럼 잠금 없이 열어 둘 경로
OPEN_PATHS = {"/api/v1/health"}
KAKAO_KEY_PLACEHOLDER = "__KAKAO_JS_KEY__"

LOCKED_PAGE = """<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex, nofollow">
<title>Route-ON</title></head>
<body style="font-family:sans-serif;display:flex;align-items:center;justify-content:center;min-height:90vh;margin:0;color:#172C46">
<div style="text-align:center;padding:24px"><h1 style="margin:0 0 8px">Route-ON</h1>
<p>접근 권한이 없습니다.<br>안내받은 QR 코드나 링크로 접속해 주세요.</p></div></body></html>"""


def _same(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def _with_noindex(response: Response) -> Response:
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def access_gate(request: Request, call_next):
        code = settings.site_access_code
        if code and request.url.path not in OPEN_PATHS:
            given = request.query_params.get(ACCESS_PARAM)
            if given is not None:
                given = given.replace(" ", "+")  # 주소에서 '+' 가 공백으로 바뀌어 들어온 경우
                if _same(given, code):
                    rest = [(k, v) for k, v in request.query_params.multi_items() if k != ACCESS_PARAM]
                    target = request.url.path + (f"?{urlencode(rest)}" if rest else "")
                    resp = RedirectResponse(target, status_code=303)
                    resp.set_cookie(
                        ACCESS_COOKIE,
                        code,
                        max_age=COOKIE_MAX_AGE,
                        httponly=True,
                        secure=settings.app_env.lower() == "production",
                        samesite="lax",
                    )
                    return _with_noindex(resp)
            cookie = request.cookies.get(ACCESS_COOKIE)
            if not (cookie and _same(cookie, code)):
                if request.url.path.startswith("/api/"):
                    return _with_noindex(JSONResponse({"detail": "access code required"}, status_code=403))
                return _with_noindex(HTMLResponse(LOCKED_PAGE, status_code=403))
        response = await call_next(request)
        if code:
            _with_noindex(response)
        return response

    @app.get("/robots.txt", include_in_schema=False)
    def robots():
        return Response("User-agent: *\nDisallow: /\n", media_type="text/plain")

    @app.get("/{full_path:path}", include_in_schema=False)
    def frontend(full_path: str):
        """React 화면 제공. 파일이 있으면 그 파일을, 없으면 index.html 을 돌려줘 화면 주소(/course/view/...)가 동작하게 합니다."""
        dist = Path(settings.frontend_dist).resolve() if settings.frontend_dist else None
        if dist is None or not (dist / "index.html").is_file():
            if full_path == "":
                return {"service": "Route-ON API", "status": "running"}
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        if full_path.startswith("api/"):
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        if full_path:
            candidate = (dist / full_path).resolve()
            if candidate.is_file() and candidate.is_relative_to(dist):
                return FileResponse(candidate)
        html = (dist / "index.html").read_text(encoding="utf-8")
        html = html.replace(KAKAO_KEY_PLACEHOLDER, settings.kakao_javascript_key)
        return HTMLResponse(html, headers={"Cache-Control": "no-cache"})

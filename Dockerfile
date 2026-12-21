# 시연 서버용: 프론트엔드(React)를 빌드해 백엔드(FastAPI)가 함께 제공하는 서버 하나로 만듭니다.
# Render 의 render.yaml 이 이 파일을 사용합니다.

# 1) 프론트엔드 빌드
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
# 같은 서버의 API 를 부르고, 로그인 화면에 체험 계정 버튼을 보여 줍니다.
# 카카오 JavaScript 키는 빌드에 넣지 않고 자리표시만 두면, 실행 중인 서버가 KAKAO_JAVASCRIPT_KEY 로 채웁니다.
ENV VITE_API_BASE_URL=/api/v1 \
    VITE_DEMO_LOGIN=true \
    VITE_KAKAO_JAVASCRIPT_KEY=__KAKAO_JS_KEY__
RUN npm run build

# 2) 백엔드 + 빌드한 화면
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=web /web/dist ./static
ENV FRONTEND_DIST=/app/static
# 시작할 때마다 마이그레이션을 먼저 적용합니다. (이미 최신이면 아무 일도 하지 않음)
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

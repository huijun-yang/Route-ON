from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 실행 환경: "development" | "production". production 이면 기본 JWT 키로는 서버가 뜨지 않습니다.
    app_env: str = "development"

    # DB 연결 정보 - 실제 값은 .env 파일에 작성하고 절대 커밋하지 않습니다.
    database_url: str = "postgresql://postgres:postgres@localhost:5432/routeon"

    # 프론트엔드 주소(쉼표로 여러 개). CORS 허용 목록으로 쓰입니다.
    cors_origins: str = "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173"

    # 외부 API 키 - 각자 발급받은 키를 .env에 넣어서 사용합니다.
    kakao_rest_api_key: str = ""
    kakao_app_id: str = ""  # 설정하면 카카오 로그인 때 '우리 앱에서 발급된 토큰'인지 검증합니다.
    tmap_app_key: str = ""  # 비어 있으면 이동시간을 직선거리 기반 추정값으로 계산합니다.
    tmap_daily_call_limit: int = 0  # 최근 24시간 Tmap 신규 조회 상한. 0 이면 제한 없음, 초과분은 추정값 사용
    kma_api_key: str = ""  # 기상청 공공데이터 (단기예보)

    jwt_secret_key: str = "change-me-in-env"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # 기본 7일

    # 시연용 체험 계정 로그인 (POST /auth/demo). 배포한 시연 서버에서만 켜고, 평소에는 꺼 둡니다.
    demo_login_enabled: bool = False

    # 시연 서버 잠금: 값이 있으면 이 접근 코드를 가진 사람(QR 링크의 ?access=코드)만 화면과 API 를 쓸 수 있습니다.
    site_access_code: str = ""
    # 백엔드가 프론트엔드 빌드 결과(dist)를 함께 제공할 때의 폴더 경로. 비어 있으면 API 만 제공합니다.
    frontend_dist: str = ""
    # 프론트엔드를 함께 제공할 때 index.html 에 넣을 카카오 JavaScript 키 (지도·로그인용, 공개 키)
    kakao_javascript_key: str = ""

    class Config:
        env_file = ".env"

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        # 호스팅 DB(Neon, Render 등)가 주는 "postgres://" 주소는 SQLAlchemy 2.0 이 받지 않으므로 바꿔 줍니다.
        if value.startswith("postgres://"):
            return "postgresql://" + value[len("postgres://"):]
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()

DEFAULT_JWT_SECRET = "change-me-in-env"


def check_production_settings(s: Settings = settings) -> None:
    """운영 환경에서 기본 JWT 키를 쓰면 시작 단계에서 막습니다."""
    if s.app_env.lower() == "production" and s.jwt_secret_key == DEFAULT_JWT_SECRET:
        raise RuntimeError("APP_ENV=production 에서는 JWT_SECRET_KEY 를 반드시 바꿔야 합니다")

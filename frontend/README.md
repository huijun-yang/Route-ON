# Frontend

React 19 + Vite 기반 Route-ON 웹 클라이언트입니다.

## 로컬 실행

```bash
cd frontend
npm install
cp .env.example .env     # 복사 후 값 채우기 (Windows: copy .env.example .env)
npm run dev              # http://localhost:5173
```

백엔드(`http://localhost:8000`)가 먼저 실행 중이어야 합니다. 실행 방법은 [backend/README.md](../backend/README.md)를 보세요.

| 명령 | 설명 |
|---|---|
| `npm run dev` | 개발 서버 실행 |
| `npm run build` | 배포용 빌드 (`dist/`) |
| `npm run lint` | oxlint 검사 |
| `npm run preview` | 빌드 결과 미리보기 |

## 환경변수

`frontend/.env` 에 두며 이름은 `VITE_` 로 시작해야 합니다. 실제 키는 커밋하지 않습니다.

| 변수명 | 용도 | 비고 |
|---|---|---|
| `VITE_KAKAO_JAVASCRIPT_KEY` | 카카오 JavaScript 키 (지도, 카카오 로그인) | 비어 있으면 지도가 표시되지 않음 |
| `VITE_API_BASE_URL` | 백엔드 API 주소 (끝에 `/api/v1` 포함) | 비우면 `http://localhost:8000/api/v1` |
| `VITE_DEMO_LOGIN` | 로그인 화면에 '체험 계정으로 둘러보기' 버튼 표시 | 시연 서버에서만 `true` (백엔드 `DEMO_LOGIN_ENABLED` 와 함께) |

카카오 개발자 콘솔의 **플랫폼 → Web** 에 `http://localhost:5173` 을 등록해야 지도와 로그인이 동작합니다.

## 폴더 구조

```text
src/
├─ api/          # 백엔드 호출 (fetchInstance, authApi, placesApi, coursesApi, groupsApi, weatherApi)
├─ components/
│  ├─ common/    # 공통 UI (우선순위 비교, 날씨/피로도, 상태 처리)
│  ├─ courses/   # 코스 생성 단계(steps), 타임라인, 히스토리
│  ├─ groups/    # 그룹 투표
│  ├─ map/       # 카카오 지도 경로
│  └─ places/    # 장소 검색
├─ contexts/     # AuthContext (로그인 상태)
├─ pages/        # 화면 (로그인, 메인, 코스 생성/조회, 그룹, 히스토리, 마이페이지)
├─ routes/       # 라우팅 가드
├─ styles/       # 공통 스타일
└─ utils/        # 시간 변환, 기본값
```

## 화면과 API

| 화면 | 경로 | 주로 쓰는 API |
|---|---|---|
| 로그인 | `/login` | `POST /auth/kakao` |
| 메인 | `/` | - |
| 코스 생성 (장소 → 설정 → 결과) | `/course/create` | `GET /places/search`, `POST /courses` |
| 코스 조회 | `/course/view/:identifier` | `GET /courses/{id}`, `GET /courses/shared/{uuid}`, `POST /courses/{id}/replan` |
| 그룹 코스 | `/groups` | `/groups/*` |
| 히스토리 | `/history` | `GET /courses` |
| 마이페이지 | `/mypage` | `GET/PATCH /auth/me` |

전체 API 목록은 [docs/api_spec.md](../docs/api_spec.md)를 참고하세요.

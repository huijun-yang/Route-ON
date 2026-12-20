# Route-ON API 명세

> 이 문서는 서버가 실제로 노출하는 OpenAPI 정보(`app.openapi()`)에서 자동 생성했습니다. 코드와 항상 같은 내용을 보려면 서버 실행 후 **Swagger UI** (`http://localhost:8000/docs`)를 사용하세요.

## 공통 규칙

- **Base URL**: `http://localhost:8000/api/v1`
- **인증**: 로그인 필요 API는 `Authorization: Bearer <JWT>` 헤더가 필요합니다. JWT는 `POST /auth/kakao` 로 발급받습니다. 표의 🔒는 로그인 필요, 🔓는 불필요입니다.
- **요청/응답 형식**: `application/json`
- **시각 표현**: 코스 결과의 `*_min` 은 *출발일 0시부터 지난 분* 입니다(자정을 넘기면 1440 이상). 사람이 읽는 `*_time`(HH:MM)과 `*_day_offset`(자정 넘김 일수)도 함께 내려갑니다.
- **요일**: `weekday` 는 0=월 ~ 6=일 입니다.
- **에러 응답**: FastAPI 기본 형식을 씁니다.

```json
{ "detail": "course not found" }
```

입력 검증 실패는 `422` 이며 `detail` 에 항목별 오류 목록이 담깁니다.

| 상태 코드 | 의미 |
|---|---|
| 401 | 토큰이 없거나 유효하지 않음 |
| 403 | 권한 없음 (예: 대표가 아닌 사람이 그룹 삭제·코스 확정) |
| 404 | 대상이 없거나 볼 권한이 없음 (존재 여부를 숨기려고 404 로 통일). 코스 생성 시 저장되지 않은 장소가 있을 때도 404 이며 `missing_place_ids` 가 담김 |
| 409 | 충돌 (예: 이미 후보에 있는 장소, 마감된 그룹, 대표가 그룹 나가기, 그룹에 연결된 코스 삭제) |
| 422 | 입력값 검증 실패, 또는 코스를 만들 수 없음 (방문할 장소 없음, 선택한 장소가 모두 휴무 등) |
| 502 | 외부 서비스(카카오, 기상청) 호출 실패 |
| 503 | 외부 API 키가 설정되지 않음 (카카오 검색 `KAKAO_REST_API_KEY`, 날씨 `KMA_API_KEY`) 또는 DB 연결 불가 |

## 엔드포인트 한눈에 보기

| 메서드 | 경로 | 인증 | 설명 |
|---|---|---|---|
| GET | `/health` | 🔓 | 서버 상태 확인 |
| GET | `/health/db` | 🔓 | DB 연결 상태 확인 |
| POST | `/auth/kakao` | 🔓 | 카카오 액세스 토큰으로 로그인하고 서비스 JWT 발급 (최초 로그인이면 가입) |
| GET | `/auth/me` | 🔒 | 내 정보 조회 |
| PATCH | `/auth/me` | 🔒 | 닉네임 수정 |
| POST | `/places` | 🔒 | 장소 저장 (이미 있으면 갱신) |
| GET | `/places/search` | 🔒 | 카카오 로컬 장소 검색 (`lat`,`lng`,`radius` 선택) |
| GET | `/places/{place_id}` | 🔓 | 저장된 장소 조회 |
| POST | `/places/{place_id}/business-hours` | 🔒 | 내 영업시간 저장/수정 (요일 단위, 여러 요일 한 번에) |
| GET | `/places/{place_id}/business-hours` | 🔒 | 내 영업시간 조회 |
| DELETE | `/places/{place_id}/business-hours/{weekday}` | 🔒 | 내 영업시간 삭제 (`weekday` 0=월 ~ 6=일) |
| GET | `/places/{place_id}/recommended-stay` | 🔓 | 장소 유형별 추천 체류시간(분) |
| POST | `/places/{place_id}/business-hours/exceptions` | 🔒 | 특정 날짜 영업시간/임시휴무 저장·수정 |
| GET | `/places/{place_id}/business-hours/exceptions` | 🔒 | 날짜별 예외 조회 (`from_date` 선택) |
| DELETE | `/places/{place_id}/business-hours/exceptions/{day}` | 🔒 | 날짜별 예외 삭제 |
| POST | `/courses` | 🔒 | 장소 목록으로 코스 3개(최단 시간/최소 도보/최저 비용) 생성·저장 |
| GET | `/courses` | 🔒 | 내 코스 목록 (히스토리) |
| GET | `/courses/shared/{share_uuid}` | 🔓 | 공유 링크용 코스 조회 (로그인 불필요, 소유자 정보 없음) |
| GET | `/courses/groups/{group_id}` | 🔒 | 같은 요청에서 만들어진 3개 버전 조회 |
| GET | `/courses/{course_id}` | 🔒 | 코스 상세 (주인 또는 그룹 멤버) |
| PATCH | `/courses/{course_id}` | 🔒 | 코스 이름 수정 |
| DELETE | `/courses/{course_id}` | 🔒 | 코스 삭제 (3개 버전 묶음 전체) |
| POST | `/courses/{course_id}/activate` | 🔒 | 3개 버전 중 이 코스를 선택(활성화) |
| POST | `/courses/{course_id}/replan` | 🔒 | 현재 위치·시각 기준으로 남은 구간 재계획 (예: 30분 더 머무르기) |
| GET | `/groups` | 🔒 | 내 그룹 목록 |
| POST | `/groups` | 🔒 | 그룹 생성 (초대코드 발급, 만든 사람이 대표) |
| POST | `/groups/join` | 🔒 | 초대코드로 그룹 참여 |
| GET | `/groups/{group_id}` | 🔒 | 그룹 상세 (후보 장소·득표 포함) |
| DELETE | `/groups/{group_id}` | 🔒 | 그룹 삭제 (대표만) |
| POST | `/groups/{group_id}/candidates` | 🔒 | 후보 장소 추가 |
| DELETE | `/groups/{group_id}/candidates/{candidate_id}` | 🔒 | 후보 장소 삭제 |
| POST | `/groups/{group_id}/candidates/{candidate_id}/vote` | 🔒 | 후보에 투표 (1인 1표, 중복 불가) |
| DELETE | `/groups/{group_id}/candidates/{candidate_id}/vote` | 🔒 | 투표 취소 |
| POST | `/groups/{group_id}/finalize` | 🔒 | 득표 상위 장소로 코스 확정 (대표만) |
| DELETE | `/groups/{group_id}/members/me` | 🔒 | 그룹 나가기 |
| GET | `/weather` | 🔒 | 기상청 단기예보 (약 3일 이내) |

## 엔드포인트 상세

### 상태 확인

#### `GET /health`

서버 상태 확인 · 🔓 로그인 불필요

서버가 정상적으로 떠 있는지 확인하는 가장 기본적인 엔드포인트.

**응답 `200`** — `object`

#### `GET /health/db`

DB 연결 상태 확인 · 🔓 로그인 불필요

DB 연결까지 정상인지 확인합니다. 연결에 실패하면 503을 반환합니다.

**응답 `200`** — `object`

### 인증

#### `POST /auth/kakao`

카카오 액세스 토큰으로 로그인하고 서비스 JWT 발급 (최초 로그인이면 가입) · 🔓 로그인 불필요

카카오 액세스 토큰을 검증하고, 사용자를 저장(없으면 생성)한 뒤 서비스 JWT 를 발급합니다.

**요청 본문** — `KakaoLoginRequest`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `access_token` | `string` | O |  |

**응답 `200`** — `TokenResponse`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `access_token` | `string` | O |  |
| `token_type` | enum(bearer) |  |  |
| `user` | `UserRead` | O |  |

#### `GET /auth/me`

내 정보 조회 · 🔒 로그인 필요

JWT 로 로그인 상태를 확인합니다. (로그인이 필요한 API 의 예시)

**응답 `200`** — `UserRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `kakao_id` | `string` | O |  |
| `nickname` | `string` | O |  |
| `email` | `string` (선택) |  |  |
| `created_at` | `string` (date-time) | O |  |

#### `PATCH /auth/me`

닉네임 수정 · 🔒 로그인 필요

마이페이지: 닉네임을 수정합니다. (다음 카카오 로그인 때 카카오 닉네임으로 다시 덮어써집니다)

**요청 본문** — `UserUpdate`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `nickname` | `string` | O |  |

**응답 `200`** — `UserRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `kakao_id` | `string` | O |  |
| `nickname` | `string` | O |  |
| `email` | `string` (선택) |  |  |
| `created_at` | `string` (date-time) | O |  |

### 장소 · 영업시간

#### `POST /places`

장소 저장 (이미 있으면 갱신) · 🔒 로그인 필요

장소를 저장합니다. 이미 있는 장소면 덮어쓰지 않고 기존 값을 그대로 돌려줍니다(200).

**요청 본문** — `PlaceCreate`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `kakao_place_id` | `string` | O |  |
| `name` | `string` | O |  |
| `address` | `string` | O |  |
| `lat` | `number` | O |  |
| `lng` | `number` | O |  |
| `category` | `string` (선택) |  |  |

**응답 `201`** — `PlaceRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `kakao_place_id` | `string` | O |  |
| `name` | `string` | O |  |
| `address` | `string` | O |  |
| `lat` | `number` | O |  |
| `lng` | `number` | O |  |
| `category` | `string` (선택) |  |  |

#### `GET /places/search`

카카오 로컬 장소 검색 (`lat`,`lng`,`radius` 선택) · 🔒 로그인 필요

카카오 로컬 API 로 장소를 검색합니다. 결과는 그대로 POST /places 에 보낼 수 있는 형태입니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `query` | query | `string` | O | 검색어 (예: 성수 카페) |
| `lat` | query | `number` (선택) |  | 이 위치 주변을 우선 검색 |
| `lng` | query | `number` (선택) |  |  |
| `radius` | query | `integer` (선택) |  | 반경(m), lat/lng 와 함께 사용 |
| `size` | query | `integer` |  | (default=10, minimum=1, maximum=15) |
| `page` | query | `integer` |  | (default=1, minimum=1, maximum=45) |

**응답 `200`** — `PlaceCreate[]`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `kakao_place_id` | `string` | O |  |
| `name` | `string` | O |  |
| `address` | `string` | O |  |
| `lat` | `number` | O |  |
| `lng` | `number` | O |  |
| `category` | `string` (선택) |  |  |

#### `GET /places/{place_id}`

저장된 장소 조회 · 🔓 로그인 불필요

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `place_id` | path | `string` | O |  |

**응답 `200`** — `PlaceRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `kakao_place_id` | `string` | O |  |
| `name` | `string` | O |  |
| `address` | `string` | O |  |
| `lat` | `number` | O |  |
| `lng` | `number` | O |  |
| `category` | `string` (선택) |  |  |

#### `POST /places/{place_id}/business-hours`

내 영업시간 저장/수정 (요일 단위, 여러 요일 한 번에) · 🔒 로그인 필요

내 영업시간을 저장합니다. 같은 (장소, 요일)이 이미 있으면 수정합니다(200).

영업시간은 사용자 개인 계정에만 저장되고 다른 사용자에게 공유되지 않습니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `place_id` | path | `string` | O |  |

**요청 본문** — `BusinessHoursCreate`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `is_closed` | `boolean` |  |  |
| `open_time` | `string` (time) (선택) |  |  |
| `close_time` | `string` (time) (선택) |  |  |
| `break_start` | `string` (time) (선택) |  |  |
| `break_end` | `string` (time) (선택) |  |  |
| `weekday` | `integer` | O | 0=월 ~ 6=일 |

**응답 `201`** — `BusinessHoursRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `is_closed` | `boolean` |  |  |
| `open_time` | `string` (time) (선택) |  |  |
| `close_time` | `string` (time) (선택) |  |  |
| `break_start` | `string` (time) (선택) |  |  |
| `break_end` | `string` (time) (선택) |  |  |
| `weekday` | `integer` | O | 0=월 ~ 6=일 |
| `place_id` | `string` | O |  |

#### `GET /places/{place_id}/business-hours`

내 영업시간 조회 · 🔒 로그인 필요

이 장소에 대해 내가 저장한 요일별 영업시간을 요일 순으로 돌려줍니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `place_id` | path | `string` | O |  |

**응답 `200`** — `BusinessHoursRead[]`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `is_closed` | `boolean` |  |  |
| `open_time` | `string` (time) (선택) |  |  |
| `close_time` | `string` (time) (선택) |  |  |
| `break_start` | `string` (time) (선택) |  |  |
| `break_end` | `string` (time) (선택) |  |  |
| `weekday` | `integer` | O | 0=월 ~ 6=일 |
| `place_id` | `string` | O |  |

#### `DELETE /places/{place_id}/business-hours/{weekday}`

내 영업시간 삭제 (`weekday` 0=월 ~ 6=일) · 🔒 로그인 필요

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `weekday` | path | `integer` | O | (minimum=0, maximum=6) |
| `place_id` | path | `string` | O |  |

**응답 `204`** — 본문 없음

#### `GET /places/{place_id}/recommended-stay`

장소 유형별 추천 체류시간(분) · 🔓 로그인 불필요

장소 유형(카테고리)에 따른 추천 체류시간(분). 코스 생성 때 stay_min 을 비우면 이 값이 쓰입니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `place_id` | path | `string` | O |  |

**응답 `200`** — `object`

#### `POST /places/{place_id}/business-hours/exceptions`

특정 날짜 영업시간/임시휴무 저장·수정 · 🔒 로그인 필요

특정 날짜 하나에만 적용되는 영업시간(임시휴무: is_closed=true)을 저장합니다. 같은 날짜가 있으면 수정합니다(200).

요일별 영업시간보다 우선하고, 코스 요청에 직접 넣은 `hours` 보다는 후순위입니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `place_id` | path | `string` | O |  |

**요청 본문** — `BusinessHoursExceptionCreate`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `is_closed` | `boolean` |  |  |
| `open_time` | `string` (time) (선택) |  |  |
| `close_time` | `string` (time) (선택) |  |  |
| `break_start` | `string` (time) (선택) |  |  |
| `break_end` | `string` (time) (선택) |  |  |
| `date` | `string` (date) | O |  |

**응답 `201`** — `BusinessHoursExceptionRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `is_closed` | `boolean` |  |  |
| `open_time` | `string` (time) (선택) |  |  |
| `close_time` | `string` (time) (선택) |  |  |
| `break_start` | `string` (time) (선택) |  |  |
| `break_end` | `string` (time) (선택) |  |  |
| `place_id` | `string` | O |  |
| `date` | `string` (date) | O |  |

#### `GET /places/{place_id}/business-hours/exceptions`

날짜별 예외 조회 (`from_date` 선택) · 🔒 로그인 필요

이 장소에 대해 내가 저장한 날짜별 예외를 날짜 순으로 돌려줍니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `place_id` | path | `string` | O |  |
| `from_date` | query | `string` (date) (선택) |  | 이 날짜 이후(포함)만 |

**응답 `200`** — `BusinessHoursExceptionRead[]`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `is_closed` | `boolean` |  |  |
| `open_time` | `string` (time) (선택) |  |  |
| `close_time` | `string` (time) (선택) |  |  |
| `break_start` | `string` (time) (선택) |  |  |
| `break_end` | `string` (time) (선택) |  |  |
| `place_id` | `string` | O |  |
| `date` | `string` (date) | O |  |

#### `DELETE /places/{place_id}/business-hours/exceptions/{day}`

날짜별 예외 삭제 · 🔒 로그인 필요

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `day` | path | `string` (date) | O |  |
| `place_id` | path | `string` | O |  |

**응답 `204`** — 본문 없음

### 코스

#### `POST /courses`

장소 목록으로 코스 3개(최단 시간/최소 도보/최저 비용) 생성·저장 · 🔒 로그인 필요

장소 목록으로 '최단 시간 / 최소 도보 / 최저 비용' 코스 3개를 한 번에 만들어 저장합니다.

- 영업시간은 요청에 직접 넣은 값 > 내가 저장한 값 > (없으면) 24시간 영업 가정 순으로 씁니다.
- 영업시간/이동시간 때문에 못 가는 장소는 코스에서 빠지고 `excluded` 에 사유가 담깁니다.
- 모든 시각은 출발일 0시부터 지난 분(`*_min`)이며, 사람이 읽는 `*_time`(HH:MM)과 `*_day_offset`(자정 넘김)도 함께 제공합니다.

**요청 본문** — `CourseCreateRequest`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `title` | `string` (선택) |  |  |
| `course_date` | `string` (date) | O |  |
| `start` | `StartPoint` | O |  |
| `start_time` | `string` (time) | O | 출발 시각 (예: 10:00) |
| `stops` | `StopInput`[] | O |  |

**응답 `201`** — `CoursePlanResponse`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `group_id` | `string` | O |  |
| `courses` | `CourseRead`[] | O |  |
| `warnings` | `string`[] |  |  |

#### `GET /courses`

내 코스 목록 (히스토리) · 🔒 로그인 필요

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `only_active` | query | `boolean` |  | true 면 3개 버전 중 선택된 것만 (히스토리용) (default=True) |
| `limit` | query | `integer` |  | (default=30, minimum=1, maximum=100) |
| `offset` | query | `integer` |  | (default=0, minimum=0) |

**응답 `200`** — `CourseSummary[]`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `group_id` | `string` | O |  |
| `title` | `string` | O |  |
| `course_date` | `string` (date) | O |  |
| `created_at` | `string` (date-time) | O |  |
| `priority_type` | enum(time \| walk \| cost) | O |  |
| `is_active` | `boolean` | O |  |
| `status` | enum(OK \| PARTIAL \| NO_FEASIBLE) | O |  |
| `total_time` | `integer` | O |  |
| `total_cost` | `integer` | O |  |
| `stop_count` | `integer` | O |  |
| `place_names` | `string`[] | O |  |

#### `GET /courses/shared/{share_uuid}`

공유 링크용 코스 조회 (로그인 불필요, 소유자 정보 없음) · 🔓 로그인 불필요

공유 링크용 조회. 로그인 없이 볼 수 있고, 소유자 정보는 담기지 않습니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `share_uuid` | path | `string` | O |  |

**응답 `200`** — `CourseRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `group_id` | `string` | O |  |
| `priority_type` | enum(time \| walk \| cost) | O |  |
| `is_active` | `boolean` | O |  |
| `title` | `string` | O |  |
| `share_uuid` | `string` | O |  |
| `course_date` | `string` (date) | O |  |
| `created_at` | `string` (date-time) | O |  |
| `status` | enum(OK \| PARTIAL \| NO_FEASIBLE) |  |  |
| `start_lat` | `number` (선택) |  |  |
| `start_lng` | `number` (선택) |  |  |
| `start_min` | `integer` |  |  |
| `end_min` | `integer` |  |  |
| `total_travel_min` | `integer` |  |  |
| `total_walk_min` | `integer` |  |  |
| `total_walk_m` | `integer` |  |  |
| `total_fare` | `integer` |  |  |
| `excluded` | `ExcludedRead`[] (선택) |  |  |
| `stops` | `CourseStopRead`[] |  |  |
| `total_time` | `integer` | O | 출발부터 마지막 장소를 떠날 때까지(분) |
| `total_walk` | `integer` | O | 총 도보량(m) |
| `total_cost` | `integer` | O | 교통비 + 장소별 예상 지출(원) |
| `fatigue_score` | `number` | O |  |
| `fatigue_level` | `string` | O |  |
| `has_estimated_travel` | `boolean` | O | 일부 구간 이동시간이 직선거리 추정값인지 (저장된 코스를 나중에 조회해도 알 수 있음) |
| `priority_label` | `string` | O |  |
| `end_time` | `string` | O |  |
| `end_day_offset` | `integer` | O |  |

#### `GET /courses/groups/{group_id}`

같은 요청에서 만들어진 3개 버전 조회 · 🔒 로그인 필요

같은 요청에서 만든 3개 버전을 모두 돌려줍니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `group_id` | path | `string` | O |  |

**응답 `200`** — `CoursePlanResponse`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `group_id` | `string` | O |  |
| `courses` | `CourseRead`[] | O |  |
| `warnings` | `string`[] |  |  |

#### `GET /courses/{course_id}`

코스 상세 (주인 또는 그룹 멤버) · 🔒 로그인 필요

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `course_id` | path | `string` | O |  |

**응답 `200`** — `CourseRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `group_id` | `string` | O |  |
| `priority_type` | enum(time \| walk \| cost) | O |  |
| `is_active` | `boolean` | O |  |
| `title` | `string` | O |  |
| `share_uuid` | `string` | O |  |
| `course_date` | `string` (date) | O |  |
| `created_at` | `string` (date-time) | O |  |
| `status` | enum(OK \| PARTIAL \| NO_FEASIBLE) |  |  |
| `start_lat` | `number` (선택) |  |  |
| `start_lng` | `number` (선택) |  |  |
| `start_min` | `integer` |  |  |
| `end_min` | `integer` |  |  |
| `total_travel_min` | `integer` |  |  |
| `total_walk_min` | `integer` |  |  |
| `total_walk_m` | `integer` |  |  |
| `total_fare` | `integer` |  |  |
| `excluded` | `ExcludedRead`[] (선택) |  |  |
| `stops` | `CourseStopRead`[] |  |  |
| `total_time` | `integer` | O | 출발부터 마지막 장소를 떠날 때까지(분) |
| `total_walk` | `integer` | O | 총 도보량(m) |
| `total_cost` | `integer` | O | 교통비 + 장소별 예상 지출(원) |
| `fatigue_score` | `number` | O |  |
| `fatigue_level` | `string` | O |  |
| `has_estimated_travel` | `boolean` | O | 일부 구간 이동시간이 직선거리 추정값인지 (저장된 코스를 나중에 조회해도 알 수 있음) |
| `priority_label` | `string` | O |  |
| `end_time` | `string` | O |  |
| `end_day_offset` | `integer` | O |  |

#### `PATCH /courses/{course_id}`

코스 이름 수정 · 🔒 로그인 필요

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `course_id` | path | `string` | O |  |

**요청 본문** — `CourseUpdate`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `title` | `string` | O |  |

**응답 `200`** — `CourseRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `group_id` | `string` | O |  |
| `priority_type` | enum(time \| walk \| cost) | O |  |
| `is_active` | `boolean` | O |  |
| `title` | `string` | O |  |
| `share_uuid` | `string` | O |  |
| `course_date` | `string` (date) | O |  |
| `created_at` | `string` (date-time) | O |  |
| `status` | enum(OK \| PARTIAL \| NO_FEASIBLE) |  |  |
| `start_lat` | `number` (선택) |  |  |
| `start_lng` | `number` (선택) |  |  |
| `start_min` | `integer` |  |  |
| `end_min` | `integer` |  |  |
| `total_travel_min` | `integer` |  |  |
| `total_walk_min` | `integer` |  |  |
| `total_walk_m` | `integer` |  |  |
| `total_fare` | `integer` |  |  |
| `excluded` | `ExcludedRead`[] (선택) |  |  |
| `stops` | `CourseStopRead`[] |  |  |
| `total_time` | `integer` | O | 출발부터 마지막 장소를 떠날 때까지(분) |
| `total_walk` | `integer` | O | 총 도보량(m) |
| `total_cost` | `integer` | O | 교통비 + 장소별 예상 지출(원) |
| `fatigue_score` | `number` | O |  |
| `fatigue_level` | `string` | O |  |
| `has_estimated_travel` | `boolean` | O | 일부 구간 이동시간이 직선거리 추정값인지 (저장된 코스를 나중에 조회해도 알 수 있음) |
| `priority_label` | `string` | O |  |
| `end_time` | `string` | O |  |
| `end_day_offset` | `integer` | O |  |

#### `DELETE /courses/{course_id}`

코스 삭제 (3개 버전 묶음 전체) · 🔒 로그인 필요

코스를 삭제합니다. 3개 버전이 한 묶음이라 같은 group_id 의 코스를 모두 지웁니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `course_id` | path | `string` | O |  |

**응답 `204`** — 본문 없음

#### `POST /courses/{course_id}/activate`

3개 버전 중 이 코스를 선택(활성화) · 🔒 로그인 필요

3개 버전 중 이 코스를 '선택된 버전'으로 바꿉니다. 그룹에 연결된 코스라면 그룹도 이 버전을 가리킵니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `course_id` | path | `string` | O |  |

**응답 `200`** — `CourseRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `group_id` | `string` | O |  |
| `priority_type` | enum(time \| walk \| cost) | O |  |
| `is_active` | `boolean` | O |  |
| `title` | `string` | O |  |
| `share_uuid` | `string` | O |  |
| `course_date` | `string` (date) | O |  |
| `created_at` | `string` (date-time) | O |  |
| `status` | enum(OK \| PARTIAL \| NO_FEASIBLE) |  |  |
| `start_lat` | `number` (선택) |  |  |
| `start_lng` | `number` (선택) |  |  |
| `start_min` | `integer` |  |  |
| `end_min` | `integer` |  |  |
| `total_travel_min` | `integer` |  |  |
| `total_walk_min` | `integer` |  |  |
| `total_walk_m` | `integer` |  |  |
| `total_fare` | `integer` |  |  |
| `excluded` | `ExcludedRead`[] (선택) |  |  |
| `stops` | `CourseStopRead`[] |  |  |
| `total_time` | `integer` | O | 출발부터 마지막 장소를 떠날 때까지(분) |
| `total_walk` | `integer` | O | 총 도보량(m) |
| `total_cost` | `integer` | O | 교통비 + 장소별 예상 지출(원) |
| `fatigue_score` | `number` | O |  |
| `fatigue_level` | `string` | O |  |
| `has_estimated_travel` | `boolean` | O | 일부 구간 이동시간이 직선거리 추정값인지 (저장된 코스를 나중에 조회해도 알 수 있음) |
| `priority_label` | `string` | O |  |
| `end_time` | `string` | O |  |
| `end_day_offset` | `integer` | O |  |

#### `POST /courses/{course_id}/replan`

현재 위치·시각 기준으로 남은 구간 재계획 (예: 30분 더 머무르기) · 🔒 로그인 필요

현재 위치·시각 기준으로 남은 장소만 다시 계산합니다. (예: 30분 더 머무르기)

- 내 코스이면 같은 코스(3개 버전)를 **덮어써서 갱신**합니다. 코스 ID, 공유 링크, 히스토리 항목은 그대로입니다.
- 다른 사람의 코스(그룹 멤버로 열람)이면 원래 코스는 그대로 두고, 내 새 코스 3개를 만듭니다.
- 체류시간은 `stay_adjustments` 로 장소별 증감(분)을 줍니다. 영업시간은 원래 코스에 저장된 값을 씁니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `course_id` | path | `string` | O |  |

**요청 본문** — `ReplanRequest`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `current_time` | `string` (time) | O |  |
| `current_lat` | `number` | O |  |
| `current_lng` | `number` | O |  |
| `visited_place_ids` | `string`[] |  | 이미 방문을 끝낸 장소 |
| `stay_adjustments` | `object` |  | 장소별 체류시간 증감(분). 예: {'12345': 30} = 30분 더 머무르기 |

**응답 `201`** — `CoursePlanResponse`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `group_id` | `string` | O |  |
| `courses` | `CourseRead`[] | O |  |
| `warnings` | `string`[] |  |  |

### 그룹 투표

#### `GET /groups`

내 그룹 목록 · 🔒 로그인 필요

**응답 `200`** — `GroupSummary[]`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `title` | `string` (선택) |  |  |
| `invite_code` | `string` | O |  |
| `status` | `string` | O |  |
| `my_role` | `string` | O |  |
| `member_count` | `integer` | O |  |
| `candidate_count` | `integer` | O |  |
| `course_id` | `string` (선택) |  |  |

#### `POST /groups`

그룹 생성 (초대코드 발급, 만든 사람이 대표) · 🔒 로그인 필요

그룹(모임)을 만들고 나를 대표(owner)로 등록합니다. 초대코드를 친구에게 공유하세요.

**요청 본문** — `GroupCreate`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `title` | `string` (선택) |  |  |

**응답 `201`** — `GroupRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `title` | `string` (선택) |  |  |
| `invite_code` | `string` | O |  |
| `status` | `string` | O |  |
| `course_id` | `string` (선택) |  |  |
| `course_group_id` | `string` (선택) |  |  |
| `my_role` | `string` | O |  |
| `members` | `GroupMemberRead`[] | O |  |
| `candidates` | `CandidateRead`[] | O |  |

#### `POST /groups/join`

초대코드로 그룹 참여 · 🔒 로그인 필요

초대코드로 그룹에 참여합니다. 이미 참여 중이면 그대로 그룹 정보를 돌려줍니다.

**요청 본문** — `GroupJoin`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `invite_code` | `string` | O |  |

**응답 `200`** — `GroupRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `title` | `string` (선택) |  |  |
| `invite_code` | `string` | O |  |
| `status` | `string` | O |  |
| `course_id` | `string` (선택) |  |  |
| `course_group_id` | `string` (선택) |  |  |
| `my_role` | `string` | O |  |
| `members` | `GroupMemberRead`[] | O |  |
| `candidates` | `CandidateRead`[] | O |  |

#### `GET /groups/{group_id}`

그룹 상세 (후보 장소·득표 포함) · 🔒 로그인 필요

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `group_id` | path | `string` | O |  |

**응답 `200`** — `GroupRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `title` | `string` (선택) |  |  |
| `invite_code` | `string` | O |  |
| `status` | `string` | O |  |
| `course_id` | `string` (선택) |  |  |
| `course_group_id` | `string` (선택) |  |  |
| `my_role` | `string` | O |  |
| `members` | `GroupMemberRead`[] | O |  |
| `candidates` | `CandidateRead`[] | O |  |

#### `DELETE /groups/{group_id}`

그룹 삭제 (대표만) · 🔒 로그인 필요

그룹을 삭제합니다 (대표만). 후보·투표·멤버가 함께 지워지고, 이미 만든 코스는 남습니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `group_id` | path | `string` | O |  |

**응답 `204`** — 본문 없음

#### `POST /groups/{group_id}/candidates`

후보 장소 추가 · 🔒 로그인 필요

후보 장소를 추가합니다. 같은 장소가 이미 후보면 중복으로 만들지 않고 409 를 돌려줍니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `group_id` | path | `string` | O |  |

**요청 본문** — `CandidateCreate`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `place_id` | `string` | O | 먼저 POST /places 로 저장한 장소 |

**응답 `201`** — `GroupRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `title` | `string` (선택) |  |  |
| `invite_code` | `string` | O |  |
| `status` | `string` | O |  |
| `course_id` | `string` (선택) |  |  |
| `course_group_id` | `string` (선택) |  |  |
| `my_role` | `string` | O |  |
| `members` | `GroupMemberRead`[] | O |  |
| `candidates` | `CandidateRead`[] | O |  |

#### `DELETE /groups/{group_id}/candidates/{candidate_id}`

후보 장소 삭제 · 🔒 로그인 필요

후보를 삭제합니다. 후보를 추가한 사람이나 그룹 대표만 삭제할 수 있고, 투표도 함께 지워집니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `group_id` | path | `string` | O |  |
| `candidate_id` | path | `string` | O |  |

**응답 `200`** — `GroupRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `title` | `string` (선택) |  |  |
| `invite_code` | `string` | O |  |
| `status` | `string` | O |  |
| `course_id` | `string` (선택) |  |  |
| `course_group_id` | `string` (선택) |  |  |
| `my_role` | `string` | O |  |
| `members` | `GroupMemberRead`[] | O |  |
| `candidates` | `CandidateRead`[] | O |  |

#### `POST /groups/{group_id}/candidates/{candidate_id}/vote`

후보에 투표 (1인 1표, 중복 불가) · 🔒 로그인 필요

투표합니다. 이미 투표했다면 아무 일도 일어나지 않습니다(중복 안 됨).

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `group_id` | path | `string` | O |  |
| `candidate_id` | path | `string` | O |  |

**응답 `200`** — `GroupRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `title` | `string` (선택) |  |  |
| `invite_code` | `string` | O |  |
| `status` | `string` | O |  |
| `course_id` | `string` (선택) |  |  |
| `course_group_id` | `string` (선택) |  |  |
| `my_role` | `string` | O |  |
| `members` | `GroupMemberRead`[] | O |  |
| `candidates` | `CandidateRead`[] | O |  |

#### `DELETE /groups/{group_id}/candidates/{candidate_id}/vote`

투표 취소 · 🔒 로그인 필요

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `group_id` | path | `string` | O |  |
| `candidate_id` | path | `string` | O |  |

**응답 `200`** — `GroupRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `title` | `string` (선택) |  |  |
| `invite_code` | `string` | O |  |
| `status` | `string` | O |  |
| `course_id` | `string` (선택) |  |  |
| `course_group_id` | `string` (선택) |  |  |
| `my_role` | `string` | O |  |
| `members` | `GroupMemberRead`[] | O |  |
| `candidates` | `CandidateRead`[] | O |  |

#### `POST /groups/{group_id}/finalize`

득표 상위 장소로 코스 확정 (대표만) · 🔒 로그인 필요

투표를 마감하고, 득표 상위 장소로 코스 3개를 만들어 그룹에 연결합니다. (대표만 가능)

- 1표 이상 받은 후보가 있으면 그 후보들만, 아무도 투표하지 않았으면 오류(422)입니다.
- 영업시간은 그룹 대표가 저장한 값을 씁니다. 코스는 모든 멤버가 볼 수 있습니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `group_id` | path | `string` | O |  |

**요청 본문** — `GroupFinalizeRequest`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `course_date` | `string` (date) | O |  |
| `start` | `StartPoint` | O |  |
| `start_time` | `string` (time) | O |  |
| `title` | `string` (선택) |  |  |
| `max_places` | `integer` |  | 득표 상위 N곳만 코스에 넣습니다 |
| `default_stay_min` | `integer` (선택) |  | 비우면 장소 유형별 추천 체류시간 |
| `stay_overrides` | `object` |  | 장소별 체류시간(분) |

**응답 `201`** — `CoursePlanResponse`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `group_id` | `string` | O |  |
| `courses` | `CourseRead`[] | O |  |
| `warnings` | `string`[] |  |  |

#### `DELETE /groups/{group_id}/members/me`

그룹 나가기 · 🔒 로그인 필요

그룹에서 나갑니다. 대표는 나갈 수 없고, 그룹 삭제를 사용해야 합니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `group_id` | path | `string` | O |  |

**응답 `204`** — 본문 없음

### 날씨

#### `GET /weather`

기상청 단기예보 (약 3일 이내) · 🔒 로그인 필요

방문일의 날씨를 기상청 단기예보로 조회합니다. 예보 범위(약 3일)를 벗어나면 available=false 입니다.

**파라미터**

| 이름 | 위치 | 타입 | 필수 | 설명 |
|---|---|---|---|---|
| `lat` | query | `number` | O | (minimum=-90.0, maximum=90.0) |
| `lng` | query | `number` | O | (minimum=-180.0, maximum=180.0) |
| `date` | query | `string` (date) (선택) |  | 방문일 (기본: 오늘) |
| `hour` | query | `integer` |  | 알고 싶은 시각(시) (default=12, minimum=0, maximum=23) |

**응답 `200`** — `WeatherRead`

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `available` | `boolean` | O |  |
| `reason` | `string` (선택) |  |  |
| `date` | `string` (date) | O |  |
| `hour` | `integer` | O |  |
| `temp_c` | `number` (선택) |  |  |
| `sky` | `string` (선택) |  |  |
| `precipitation` | `string` (선택) |  |  |
| `pop` | `integer` (선택) |  |  |
| `summary` | `string` (선택) |  |  |
| `grid` | `any`[] | O |  |

## 데이터 스키마 (부록)

응답/요청에서 공통으로 쓰는 객체입니다.

### BusinessHoursCreate

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `is_closed` | `boolean` |  |  |
| `open_time` | `string` (time) (선택) |  |  |
| `close_time` | `string` (time) (선택) |  |  |
| `break_start` | `string` (time) (선택) |  |  |
| `break_end` | `string` (time) (선택) |  |  |
| `weekday` | `integer` | O | 0=월 ~ 6=일 |

### BusinessHoursExceptionCreate

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `is_closed` | `boolean` |  |  |
| `open_time` | `string` (time) (선택) |  |  |
| `close_time` | `string` (time) (선택) |  |  |
| `break_start` | `string` (time) (선택) |  |  |
| `break_end` | `string` (time) (선택) |  |  |
| `date` | `string` (date) | O |  |

### BusinessHoursExceptionRead

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `is_closed` | `boolean` |  |  |
| `open_time` | `string` (time) (선택) |  |  |
| `close_time` | `string` (time) (선택) |  |  |
| `break_start` | `string` (time) (선택) |  |  |
| `break_end` | `string` (time) (선택) |  |  |
| `place_id` | `string` | O |  |
| `date` | `string` (date) | O |  |

### BusinessHoursRead

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `is_closed` | `boolean` |  |  |
| `open_time` | `string` (time) (선택) |  |  |
| `close_time` | `string` (time) (선택) |  |  |
| `break_start` | `string` (time) (선택) |  |  |
| `break_end` | `string` (time) (선택) |  |  |
| `weekday` | `integer` | O | 0=월 ~ 6=일 |
| `place_id` | `string` | O |  |

### CandidateCreate

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `place_id` | `string` | O | 먼저 POST /places 로 저장한 장소 |

### CandidateRead

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `place` | `PlaceRead` | O |  |
| `added_by_user_id` | `string` | O |  |
| `added_by_nickname` | `string` (선택) |  |  |
| `vote_count` | `integer` | O |  |
| `voted_by_me` | `boolean` | O |  |

### CourseCreateRequest

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `title` | `string` (선택) |  |  |
| `course_date` | `string` (date) | O |  |
| `start` | `StartPoint` | O |  |
| `start_time` | `string` (time) | O | 출발 시각 (예: 10:00) |
| `stops` | `StopInput`[] | O |  |

### CoursePlanResponse

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `group_id` | `string` | O |  |
| `courses` | `CourseRead`[] | O |  |
| `warnings` | `string`[] |  |  |

### CourseRead

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `group_id` | `string` | O |  |
| `priority_type` | enum(time \| walk \| cost) | O |  |
| `is_active` | `boolean` | O |  |
| `title` | `string` | O |  |
| `share_uuid` | `string` | O |  |
| `course_date` | `string` (date) | O |  |
| `created_at` | `string` (date-time) | O |  |
| `status` | enum(OK \| PARTIAL \| NO_FEASIBLE) |  |  |
| `start_lat` | `number` (선택) |  |  |
| `start_lng` | `number` (선택) |  |  |
| `start_min` | `integer` |  |  |
| `end_min` | `integer` |  |  |
| `total_travel_min` | `integer` |  |  |
| `total_walk_min` | `integer` |  |  |
| `total_walk_m` | `integer` |  |  |
| `total_fare` | `integer` |  |  |
| `excluded` | `ExcludedRead`[] (선택) |  |  |
| `stops` | `CourseStopRead`[] |  |  |
| `total_time` | `integer` | O | 출발부터 마지막 장소를 떠날 때까지(분) |
| `total_walk` | `integer` | O | 총 도보량(m) |
| `total_cost` | `integer` | O | 교통비 + 장소별 예상 지출(원) |
| `fatigue_score` | `number` | O |  |
| `fatigue_level` | `string` | O |  |
| `has_estimated_travel` | `boolean` | O | 일부 구간 이동시간이 직선거리 추정값인지 (저장된 코스를 나중에 조회해도 알 수 있음) |
| `priority_label` | `string` | O |  |
| `end_time` | `string` | O |  |
| `end_day_offset` | `integer` | O |  |

### CourseStopRead

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `visit_order` | `integer` | O |  |
| `arrival_min` | `integer` (선택) |  |  |
| `start_min` | `integer` (선택) |  |  |
| `departure_min` | `integer` (선택) |  |  |
| `stay_duration` | `integer` (선택) |  |  |
| `estimated_cost` | `integer` |  |  |
| `travel_min` | `integer` |  |  |
| `wait_min` | `integer` |  |  |
| `walk_min` | `integer` |  |  |
| `walk_m` | `integer` |  |  |
| `fare` | `integer` |  |  |
| `travel_source` | `string` |  |  |
| `hours` | `HoursSnapshot` (선택) |  |  |
| `place` | `PlaceRead` | O |  |
| `arrival_time` | `string` (선택) | O |  |
| `start_time` | `string` (선택) | O |  |
| `departure_time` | `string` (선택) | O |  |
| `arrival_day_offset` | `integer` | O |  |
| `departure_day_offset` | `integer` | O |  |

### CourseSummary

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `group_id` | `string` | O |  |
| `title` | `string` | O |  |
| `course_date` | `string` (date) | O |  |
| `created_at` | `string` (date-time) | O |  |
| `priority_type` | enum(time \| walk \| cost) | O |  |
| `is_active` | `boolean` | O |  |
| `status` | enum(OK \| PARTIAL \| NO_FEASIBLE) | O |  |
| `total_time` | `integer` | O |  |
| `total_cost` | `integer` | O |  |
| `stop_count` | `integer` | O |  |
| `place_names` | `string`[] | O |  |

### CourseUpdate

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `title` | `string` | O |  |

### ExcludedRead

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `place_id` | `string` | O |  |
| `name` | `string` (선택) |  |  |
| `reason` | `string` | O |  |

### GroupCreate

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `title` | `string` (선택) |  |  |

### GroupFinalizeRequest

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `course_date` | `string` (date) | O |  |
| `start` | `StartPoint` | O |  |
| `start_time` | `string` (time) | O |  |
| `title` | `string` (선택) |  |  |
| `max_places` | `integer` |  | 득표 상위 N곳만 코스에 넣습니다 |
| `default_stay_min` | `integer` (선택) |  | 비우면 장소 유형별 추천 체류시간 |
| `stay_overrides` | `object` |  | 장소별 체류시간(분) |

### GroupJoin

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `invite_code` | `string` | O |  |

### GroupMemberRead

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `user_id` | `string` | O |  |
| `nickname` | `string` | O |  |
| `role` | `string` | O |  |
| `joined_at` | `string` (date-time) | O |  |

### GroupRead

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `title` | `string` (선택) |  |  |
| `invite_code` | `string` | O |  |
| `status` | `string` | O |  |
| `course_id` | `string` (선택) |  |  |
| `course_group_id` | `string` (선택) |  |  |
| `my_role` | `string` | O |  |
| `members` | `GroupMemberRead`[] | O |  |
| `candidates` | `CandidateRead`[] | O |  |

### GroupSummary

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `title` | `string` (선택) |  |  |
| `invite_code` | `string` | O |  |
| `status` | `string` | O |  |
| `my_role` | `string` | O |  |
| `member_count` | `integer` | O |  |
| `candidate_count` | `integer` | O |  |
| `course_id` | `string` (선택) |  |  |

### HoursOverride

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `is_closed` | `boolean` |  |  |
| `open_time` | `string` (time) (선택) |  |  |
| `close_time` | `string` (time) (선택) |  |  |
| `break_start` | `string` (time) (선택) |  |  |
| `break_end` | `string` (time) (선택) |  |  |

### HoursSnapshot

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `closed` | `boolean` |  |  |
| `open` | `string` (선택) |  |  |
| `close` | `string` (선택) |  |  |
| `break_start` | `string` (선택) |  |  |
| `break_end` | `string` (선택) |  |  |
| `source` | enum(saved \| inline \| assumed \| exception) | O |  |

### KakaoLoginRequest

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `access_token` | `string` | O |  |

### PlaceCreate

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `kakao_place_id` | `string` | O |  |
| `name` | `string` | O |  |
| `address` | `string` | O |  |
| `lat` | `number` | O |  |
| `lng` | `number` | O |  |
| `category` | `string` (선택) |  |  |

### PlaceRead

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `kakao_place_id` | `string` | O |  |
| `name` | `string` | O |  |
| `address` | `string` | O |  |
| `lat` | `number` | O |  |
| `lng` | `number` | O |  |
| `category` | `string` (선택) |  |  |

### ReplanRequest

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `current_time` | `string` (time) | O |  |
| `current_lat` | `number` | O |  |
| `current_lng` | `number` | O |  |
| `visited_place_ids` | `string`[] |  | 이미 방문을 끝낸 장소 |
| `stay_adjustments` | `object` |  | 장소별 체류시간 증감(분). 예: {'12345': 30} = 30분 더 머무르기 |

### StartPoint

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `lat` | `number` | O |  |
| `lng` | `number` | O |  |

### StopInput

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `place_id` | `string` | O | 먼저 POST /places 로 저장한 장소의 kakao_place_id |
| `stay_min` | `integer` (선택) |  | 체류시간(분). 비우면 장소 유형별 추천값을 씁니다 |
| `estimated_cost` | `integer` |  | 이 장소에서 쓸 예상 지출(원) |
| `hours` | `HoursOverride` (선택) |  |  |

### TokenResponse

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `access_token` | `string` | O |  |
| `token_type` | enum(bearer) |  |  |
| `user` | `UserRead` | O |  |

### UserRead

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | `string` | O |  |
| `kakao_id` | `string` | O |  |
| `nickname` | `string` | O |  |
| `email` | `string` (선택) |  |  |
| `created_at` | `string` (date-time) | O |  |

### UserUpdate

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `nickname` | `string` | O |  |

### WeatherRead

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `available` | `boolean` | O |  |
| `reason` | `string` (선택) |  |  |
| `date` | `string` (date) | O |  |
| `hour` | `integer` | O |  |
| `temp_c` | `number` (선택) |  |  |
| `sky` | `string` (선택) |  |  |
| `precipitation` | `string` (선택) |  |  |
| `pop` | `integer` (선택) |  |  |
| `summary` | `string` (선택) |  |  |
| `grid` | `any`[] | O |  |


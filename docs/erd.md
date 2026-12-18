# Route-ON 데이터베이스 설계 (ERD)

실제 SQLAlchemy 모델(`backend/app/models/`)과 alembic 마이그레이션(`backend/alembic/versions/`)을 기준으로 정리했습니다. 스키마를 바꾸면 이 문서도 함께 고쳐 주세요.

- DB: PostgreSQL (개발은 `backend/docker-compose.yml`)
- 마이그레이션 적용: `cd backend && alembic upgrade head`

## ER 다이어그램

```mermaid
erDiagram
    users ||--o{ business_hours : "입력"
    users ||--o{ business_hours_exceptions : "입력"
    users ||--o{ courses : "소유"
    users ||--o{ group_members : "참여"
    users ||--o{ group_candidate_places : "추가"
    users ||--o{ votes : "투표"

    places ||--o{ business_hours : ""
    places ||--o{ business_hours_exceptions : ""
    places ||--o{ course_stops : ""
    places ||--o{ group_candidate_places : ""

    courses ||--|{ course_stops : "방문 순서"
    courses |o--o| group_sessions : "확정된 코스"

    group_sessions ||--|{ group_members : ""
    group_sessions ||--o{ group_candidate_places : "후보"
    group_candidate_places ||--o{ votes : "득표"

    users {
        string id PK "UUID"
        string kakao_id UK
        string nickname
        string email "nullable"
        datetime created_at
    }

    places {
        string kakao_place_id PK
        string name
        string address
        float lat
        float lng
        string category "nullable"
    }

    business_hours {
        string user_id PK, FK
        string place_id PK, FK
        int weekday PK "0=월 ~ 6=일"
        bool is_closed
        time open_time "nullable"
        time close_time "nullable"
        time break_start "nullable"
        time break_end "nullable"
    }

    business_hours_exceptions {
        string user_id PK, FK
        string place_id PK, FK
        date date PK
        bool is_closed
        time open_time "nullable"
        time close_time "nullable"
        time break_start "nullable"
        time break_end "nullable"
    }

    courses {
        string id PK "UUID"
        string owner_user_id FK
        string group_id "시간/도보/비용 3개 세트 묶음"
        string priority_type "time | walk | cost"
        bool is_active "묶음 중 선택된 버전"
        string title
        string share_uuid UK "공유 링크용"
        date course_date
        string status "OK | PARTIAL | NO_FEASIBLE"
        float start_lat
        float start_lng
        int start_min
        int end_min
        int total_travel_min
        int total_walk_min
        int total_walk_m
        int total_fare
        json excluded "제외 추천 장소와 사유"
        datetime created_at
    }

    course_stops {
        string id PK "UUID"
        string course_id FK
        string place_id FK
        int visit_order
        int arrival_min
        int start_min
        int departure_min
        int stay_duration
        int estimated_cost
        int travel_min
        int wait_min
        int walk_min
        int walk_m
        int fare
        string travel_source "tmap | cache | estimate | same | unknown"
        json hours "계산에 쓴 영업시간 기록"
    }

    group_sessions {
        string id PK "UUID"
        string title "nullable"
        string course_id FK, UK "nullable, 확정 전에는 없음"
        string invite_code UK
        string status "open | closed"
    }

    group_members {
        string group_session_id PK, FK
        string user_id PK, FK
        string role "owner | member"
        datetime joined_at
    }

    group_candidate_places {
        string id PK "UUID"
        string group_session_id FK
        string place_id FK
        string added_by_user_id FK
    }

    votes {
        string id PK "UUID"
        string candidate_place_id FK
        string user_id FK
    }

    travel_time_cache {
        string id PK "UUID"
        string key UK "출발/도착 좌표 + 시간대"
        int travel_min
        int walk_min
        int walk_m
        int fare
        datetime created_at
    }
```

`travel_time_cache` 는 다른 테이블과 FK 로 연결되지 않는 독립 캐시 테이블입니다.

## 테이블 설명

| 테이블 | 역할 |
|---|---|
| `users` | 카카오 로그인 사용자 |
| `places` | 카카오 로컬 검색으로 저장한 장소 (기본키는 카카오 장소 ID) |
| `business_hours` | **사용자별** 요일 영업시간/브레이크타임/휴무. 다른 사용자와 공유하지 않음 |
| `business_hours_exceptions` | 특정 날짜의 임시휴무·특별 영업. 요일별 영업시간보다 우선 |
| `courses` | 계산된 코스 1개 버전. 한 번의 요청이 `group_id` 가 같은 3개(시간/도보/비용)를 만들고, 그중 하나만 `is_active` |
| `course_stops` | 코스의 방문 1건. 도착·체류 시작·출발 시각과 이전 장소에서 오는 구간 정보 |
| `group_sessions` | 그룹 코스 투표 방. 투표가 끝나 확정되면 `course_id` 가 채워짐 |
| `group_members` | 초대코드로 참여한 멤버 (`owner` 가 대표) |
| `group_candidate_places` | 그룹의 후보 장소 |
| `votes` | 후보별 투표 |
| `travel_time_cache` | Tmap 이동시간 조회 결과 캐시 (외부 API 호출 절감) |

## 설계 규칙 (제약 조건)

| 규칙 | 구현 |
|---|---|
| 영업시간은 개인 계정에만 저장 (크라우드소싱 허위 정보 방지) | `business_hours` 기본키가 `(user_id, place_id, weekday)` |
| 같은 날짜 예외는 사용자·장소당 1건 | `business_hours_exceptions` 기본키가 `(user_id, place_id, date)` |
| 3개 버전 중 활성 코스는 1개만 | `courses` 의 `(group_id)` 부분 유니크 인덱스 `uq_courses_one_active_per_group` (`is_active` 일 때만) |
| 코스 공유 링크는 추측 불가능 | `courses.share_uuid` UUID, 유니크 |
| 1인 1표 (중복 투표 금지) | `votes` 의 `(candidate_place_id, user_id)` 유니크 `uq_votes_candidate_user` |
| 그룹당 확정 코스 1개 | `group_sessions.course_id` 유니크 |
| 그룹 초대코드는 겹치지 않음 | `group_sessions.invite_code` 유니크 |
| 코스를 지우면 방문 기록도 함께 삭제 | `Course.stops` 의 `cascade="all, delete-orphan"` |
| 그룹을 지우면 후보·멤버·투표도 함께 삭제 | `GroupSession.candidate_places`, `members`, `GroupCandidatePlace.votes` 의 cascade |

## 시각 표현 규칙

코스 관련 `*_min` 컬럼은 모두 **출발일 0시부터 지난 분**입니다. 자정을 넘기면 1440 이상이 될 수 있습니다. (예: 13:30 → 810, 다음날 02:00 → 1560)

## 마이그레이션 이력

순서대로 한 줄로 이어지며 head 는 1개입니다.

| 순서 | 리비전 | 내용 |
|---|---|---|
| 1 | `c97062c7a257` | 초기 테이블 |
| 2 | `8411b41d91d1` | 브레이크타임, 그룹 멤버, 중복 투표 방지 |
| 3 | `d4a7e1b92c03` | 코스·그룹·이동시간 캐시 |
| 4 | `e5b8c2d41f07` | 영업시간 `is_closed` (휴무일) |
| 5 | `f6c9d3e52a18` | 코스 방문의 이동시간 출처(`travel_source`) |
| 6 | `a7d1e4f63b29` | 날짜별 영업시간 예외 |

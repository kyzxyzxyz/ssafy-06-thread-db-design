# 06-pjt · 관계형 DB 설계 — ThRead (도서 감상 공유 커뮤니티)

AI 기반 도서 분석과 창작 지원 통합 솔루션 서비스의 6회차 프로젝트입니다.
도서 데이터와 도서에 대한 감상(쓰레드)을 생성·조회·수정·삭제하고, 회원·팔로우·좋아요·댓글·카테고리 기능을 제공하는 Django 웹 애플리케이션입니다.

## 실행 방법

```bash
python -m venv venv
source venv/Scripts/activate        # Windows Git Bash
pip install -r requirements.txt
cp .env.example .env                 # (선택) OPENAI_API_KEY 입력
python manage.py migrate             # 카테고리 7종이 데이터 마이그레이션으로 자동 생성됨
python manage.py runserver
python manage.py test                # 17개 테스트
```

- 개발 환경: Python 3.11, Django 5.2, Bootstrap 5.3
- `OPENAI_API_KEY`가 비어 있으면 AI 기능(F625 GPT 요약, F626 커버 이미지)은 건너뛰고 나머지 기능은 정상 동작합니다. (F625는 이 경우 위키피디아 요약만 저장)
- SSAFY 제공 프록시 등 별도 엔드포인트를 사용할 때는 `.env`에 `OPENAI_BASE_URL`을 지정합니다.

## 프로젝트 구조

```
06-pjt/
├─ mypjt/          # 프로젝트 설정 (settings, urls)
├─ accounts/       # 사용자: 커스텀 User, 로그인/로그아웃/회원가입/프로필/팔로우/수정/탈퇴/비밀번호 변경
├─ books/          # 도서, 쓰레드, 댓글, 카테고리 / ai.py (위키피디아·GPT·DALL-E 연동)
├─ templates/      # base.html(공통 Navbar), _form.html(공통 Form 렌더링)
└─ live_codes/     # 수업 라이브 코드 (참고용)
```

## 모델 설계 (ERD)

```mermaid
erDiagram
    User ||--o{ Book : "작성 (1:N)"
    User ||--o{ Thread : "작성 (1:N)"
    User ||--o{ Comment : "작성 (1:N)"
    Book ||--o{ Thread : "N:1"
    Thread ||--o{ Comment : "N:1"
    Category ||--o{ Book : "1:N"
    User }o--o{ User : "follow (M:N)"
    User }o--o{ Thread : "like (M:N)"
    User }o--o{ Category : "관심 장르 (M:N)"
```

| 모델 | 주요 필드 |
| --- | --- |
| `accounts.User` (AbstractUser 상속) | username, password, email, last_name, first_name, gender, age, weekly_avg_reading_time, annual_reading_amount, profile_image, followings(M:N self), interested_categories(M:N) |
| `books.Book` | title, description, customer_review_rank, author, user(FK), category(FK), author_info, author_works, author_image_url |
| `books.Thread` | title, content, reading_date, created_at, updated_at, book(FK), user(FK), like_users(M:N), cover_image |
| `books.Comment` | thread(FK), user(FK), content, created_at |
| `books.Category` | name (소설/시/희곡, 경제/경영, 자기계발, 인문/교양, 취미/실용, 어린이/청소년, 과학) |

## 주요 기능 / URL

| 번호 | 기능 | URL | 허용 Method |
| --- | --- | --- | --- |
| F607 | 로그인 | `/accounts/login/` | GET, POST |
| F608 | 로그아웃 | `/accounts/logout/` | POST |
| F609 | 회원가입 (+자동 로그인) | `/accounts/signup/` | GET, POST |
| F610 | 프로필 | `/accounts/profile/<username>/` | GET |
| F611 | 팔로우/언팔로우 | `/accounts/<user_pk>/follow/` | POST |
| F612 | 회원정보 수정 | `/accounts/update/` | GET, POST |
| F613 | 회원탈퇴 | `/accounts/delete/` | POST |
| F614 | 비밀번호 변경 (세션 유지) | `/accounts/password/` | GET, POST |
| F615 | 도서 목록 (+카테고리 필터) | `/` , `/?category=<pk>` | GET |
| F616 | 도서 등록 | `/create/` | GET, POST |
| F617 | 도서 상세 | `/<pk>/` | GET |
| F618 | 도서 수정 | `/<pk>/update/` | GET, POST |
| F619 | 도서 삭제 | `/<pk>/delete/` | POST |
| F620 | 쓰레드 작성 | `/<pk>/threads/create/` | GET, POST |
| F621 | 쓰레드 상세 | `/<pk>/threads/<thread_pk>/` | GET |
| F622 | 쓰레드 수정 | `/<pk>/threads/<thread_pk>/update/` | GET, POST |
| F623 | 쓰레드 삭제 | `/<pk>/threads/<thread_pk>/delete/` | POST |
| F624 | 좋아요/취소 | `/<pk>/threads/<thread_pk>/like/` | POST |
| F627 | 댓글 작성 / 삭제 | `/<pk>/threads/<thread_pk>/comments/`, `.../comments/<comment_pk>/delete/` | POST |

- **NF602 URL 구성**: 모든 URL은 `app_name` + `name`으로 관리하고, 템플릿·뷰에서는 `{% url %}` / `redirect('app:name')`만 사용합니다.
- **NF603 HTTP Method**: `require_safe`, `require_POST`, `require_http_methods`로 허용 메서드만 처리합니다. (예: 로그아웃·삭제에 GET 요청 시 405)
- **권한**: 생성/수정 화면은 `login_required`, 수정·삭제는 작성자 본인만 가능 (타인은 403 또는 상세 페이지로 redirect). 로그인 후 `next` 파라미터는 같은 호스트일 때만 이동합니다.
- **회원정보 수정 폼**: `UserChangeForm`을 상속하되 `is_staff`, `is_superuser`, `groups` 등 일반 사용자가 접근하면 안 되는 필드는 노출하지 않습니다.

### 심화 (F625 ~ F628)

- **F625 작가 정보**: 도서 등록 시(또는 저자 변경 시) 위키피디아 REST API로 작가 요약·사진을 검색 → `gpt-5-nano`에 JSON 형식(`author_info`, `author_works`)으로 요청 → Book에 저장, 상세 페이지에 안내 문구와 함께 출력.
- **F626 커버 이미지**: 쓰레드 작성 시 `gpt-5-nano`로 도서 제목·저자·감상 감정 기반 키워드 5개 추출 → 프롬프트 작성 → `dall-e-3`로 이미지 생성 → `media/thread_covers/`에 저장 후 `cover_image` 필드에 기록.
- **F627 댓글**: Comment 모델, 쓰레드 상세에서 목록/작성, 작성자 프로필 링크, 본인 댓글만 삭제 버튼.
- **F628 카테고리**: Category 모델(데이터 마이그레이션으로 7종 생성), User와 M:N(회원가입·수정 시 다중 선택, 프로필에 출력), Book과 1:N(등록 시 선택, 목록 필터).
- 외부 API 호출이 실패해도 예외를 잡아 도서/쓰레드 저장은 정상 진행됩니다.

## 협업 원칙 (NF601)

- **Branch 전략**: 프로젝트 규모가 작고 2인 팀이라 별도 기능 브랜치 없이 단일 `master` 브랜치에서 작업한다.
  - `master`는 항상 `python manage.py test`가 통과하는 실행 가능한 상태로 유지한다.
  - 작업 전 `git pull`로 최신 상태를 받고, 같은 파일(특히 `models.py`, 마이그레이션)을 동시에 수정하지 않도록 담당을 나눈다.
- **Commit 메시지 규칙**: `타입: 내용` 형식 — `feat`(기능), `fix`(버그), `refactor`, `style`, `docs`, `test`, `chore`
  - 예) `feat: 도서 커뮤니티 ThRead 구현 (F601-F628)`, `docs: 실행 결과 캡처 및 느낀 점 추가`
- **Commit 시점**: 기능 구현이 끝나 테스트가 통과했을 때, 문서·캡처 등 산출물이 정리되었을 때
- **제외 파일**: `.gitignore`로 `db.sqlite3`, `media/`, `.env`, `__pycache__/` 등은 커밋하지 않는다.

### 브랜치 사용 내역 / 커밋 기록

| 브랜치 | 용도 |
| --- | --- |
| `master` | 개발 및 제출 (단일 브랜치) |

| 커밋 | 내용 |
| --- | --- |
| `dfd1e9a` | Initial commit (GitLab 프로젝트 생성) |
| `c094cdf` | feat: 도서 커뮤니티 ThRead 구현 (F601-F628) |
| `961c577` | docs: 실행 결과 캡처 및 느낀 점 추가 |
| `44f3836` | docs: 협업 원칙을 실제 작업 방식에 맞게 수정 |

**GitLab 커밋 내역**

![GitLab 커밋 내역](docs/commits.png)

## 실행 결과

> 캡처 화면은 `docs/screenshots/`에 있습니다. OpenAI API Key 없이 촬영하여 F625는 위키피디아 요약·사진만 표시되고(대표작 미표시), F626 커버 이미지는 생성되지 않았습니다.

### F607 로그인

![02_login](docs/screenshots/02_login.png)
![03_login_error](docs/screenshots/03_login_error.png)

### F607 로그인 전후 Navbar 변화

![01_index_logged_out](docs/screenshots/01_index_logged_out.png)
![06_index_logged_in](docs/screenshots/06_index_logged_in.png)

### F608 로그아웃 / F613 회원탈퇴 (탈퇴 후 메인으로 이동, 로그아웃 상태)

![26_profile_before_withdraw](docs/screenshots/26_profile_before_withdraw.png)
![27_withdrawn_logged_out](docs/screenshots/27_withdrawn_logged_out.png)

### F609 회원가입 (+F628 관심 장르 다중 선택)

![04_signup](docs/screenshots/04_signup.png)
![05_signup_done_index_logged_in](docs/screenshots/05_signup_done_index_logged_in.png)

### F610 프로필 (본인: 회원정보 수정·회원탈퇴 버튼)

![21_profile_mine](docs/screenshots/21_profile_mine.png)

### F610·F611 다른 사용자 프로필 팔로우 → 언팔로우

![19_profile_other_follow](docs/screenshots/19_profile_other_follow.png)
![20_profile_other_unfollow](docs/screenshots/20_profile_other_unfollow.png)

### F612 회원정보 수정

![22_account_update](docs/screenshots/22_account_update.png)

### F614 비밀번호 변경

![23_change_password](docs/screenshots/23_change_password.png)

### F615 도서 목록

![06_index_logged_in](docs/screenshots/06_index_logged_in.png)

### F628 카테고리 필터 (과학 / 해당 도서 없음)

![07_index_filter_science](docs/screenshots/07_index_filter_science.png)
![08_index_filter_empty](docs/screenshots/08_index_filter_empty.png)

### F616 도서 등록 (유효성 검증 오류 / 입력)

![09_book_create_error](docs/screenshots/09_book_create_error.png)
![10_book_create](docs/screenshots/10_book_create.png)

### F617·F625 도서 상세 + 작가 정보

![11_book_detail_author_info](docs/screenshots/11_book_detail_author_info.png)
![13_book_detail_owner](docs/screenshots/13_book_detail_owner.png)

### F618 도서 수정

![12_book_update](docs/screenshots/12_book_update.png)

### F619 도서 삭제 (삭제 후 메인으로 이동)

![25_book_deleted_back_to_index](docs/screenshots/25_book_deleted_back_to_index.png)

### F620 쓰레드 작성

![14_thread_create](docs/screenshots/14_thread_create.png)

### F621 쓰레드 상세 (작성자 시점: 수정·삭제 버튼)

![15_thread_detail_owner](docs/screenshots/15_thread_detail_owner.png)

### F622 쓰레드 수정

![16_thread_update](docs/screenshots/16_thread_update.png)

### F623 쓰레드 삭제 (삭제 후 도서 상세로 이동)

![24_thread_deleted_back_to_book](docs/screenshots/24_thread_deleted_back_to_book.png)

### F624·F627 좋아요, 댓글 (다른 사용자 시점)

![17_thread_detail_other_user](docs/screenshots/17_thread_detail_other_user.png)
![18_thread_liked_and_commented](docs/screenshots/18_thread_liked_and_commented.png)

## 학습 내용

- **커스텀 User 모델**: 프로젝트 시작 시 `AbstractUser`를 상속하고 `AUTH_USER_MODEL`을 지정해야 하며, 다른 모델에서는 `settings.AUTH_USER_MODEL`/`get_user_model()`로 참조한다.
- **N:1 관계**: `ForeignKey`와 `related_name`(`book.threads`, `thread.comments`)으로 역참조를 읽기 쉽게 만들 수 있다.
- **M:N 관계**: 팔로우는 `ManyToManyField('self', symmetrical=False)`, 좋아요는 User–Thread 중개 테이블로 구현했다. `add()` / `remove()`로 토글한다.
- **순환 참조 마이그레이션**: `accounts.User → books.Category`, `books.Book → accounts.User`가 서로를 참조하여 Django가 마이그레이션을 `0001`/`0002`로 자동 분리했다.
- **Django Form**: `AuthenticationForm`, `UserCreationForm`, `UserChangeForm`, `PasswordChangeForm`을 상속해 재사용하고, `update_session_auth_hash`로 비밀번호 변경 후에도 로그인이 유지되도록 했다.
- **ModelForm `commit=False`**: 폼에 없는 작성자(user), 도서(book) 정보를 채운 후 저장한다.

## 느낀 점

### 최기영

- **모델 설계가 먼저라는 것**: 처음에는 화면부터 만들고 싶었지만, User–Book–Thread–Comment–Category 사이의 관계를 먼저 정리하고 나니 view와 template은 그 관계를 따라가기만 하면 됐다. 특히 커스텀 User는 프로젝트 시작 시점에 정하지 않으면 나중에 되돌리기 어렵다는 점을 실감했다.
- **순환 참조 마이그레이션**: `User`는 관심 장르로 `Category`를, `Book`은 작성자로 `User`를 참조하다 보니 두 앱이 서로를 의존하게 되었다. Django가 마이그레이션을 `0001`/`0002`로 나눠서 해결해 주는 것을 보고, 마이그레이션 파일이 단순한 자동 생성물이 아니라 의존성 순서를 담은 설계도라는 것을 이해하게 됐다.
- **Django가 제공하는 Form을 그대로 쓰면 생기는 일**: 회원정보 수정 폼에서 `UserChangeForm`을 상속했더니, `Meta.fields`에 password가 없어 "비밀번호가 설정되지 않습니다"라는 잘못된 안내가 나왔다. 상속한 클래스가 내부에서 무엇을 하는지 확인해야 한다는 것, 그리고 일반 사용자에게 `is_staff` 같은 필드가 노출되지 않도록 필드를 직접 골라야 한다는 것을 배웠다.

### 나선환

- **권한과 HTTP Method**: 버튼을 숨기는 것만으로는 부족하고, view에서 작성자 확인과 `require_POST` 같은 데코레이터로 막아야 실제로 안전하다는 것을 테스트 코드를 작성하며 확인했다.
- **외부 API는 실패할 수 있다**: 위키피디아·GPT·DALL-E 호출은 느리거나 실패할 수 있어서, 예외가 나도 도서와 쓰레드 저장은 정상적으로 되도록 처리했다. AI 기능은 "있으면 좋은 부가 기능"으로 설계해야 서비스 전체가 흔들리지 않는다는 점이 인상 깊었다.
- **아쉬운 점**: 커버 이미지 생성이 요청 안에서 동기적으로 처리되어 쓰레드 작성 후 응답이 오래 걸린다. 다음에는 비동기 작업(Celery 등)으로 분리해 보고 싶다.

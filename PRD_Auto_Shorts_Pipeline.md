# PRD: Auto-Shorts-Pipeline (ASP)
**Google Drive 기반 숏폼 YouTube Shorts 자동 업로드 파이프라인**

---

## 1. 개요 (Overview)
- **프로젝트명:** Auto-Shorts-Pipeline (ASP)
- **목적:** 구글 드라이브에 저장된 숏폼 영상 파일을 자동으로 감지하여, 단일 Python 스크립트를 통해 유튜브 쇼츠에 자동 업로드하는 시스템 구축.
- **핵심 가치:** 100% 공식 API 사용을 통한 계정 안전성(Anti-Ban) 확보 및 반복 업로드 업무의 자동화.
- **대상 플랫폼:**
  - **YouTube:** YouTube Data API v3 (Shorts)
  - ~~**Instagram:** Instagram Graph API (Reels)~~ → **향후 확장**
- **소스 데이터:** Google Drive API

---

## 2. 시스템 아키텍처 (System Architecture)

### 2.1 전체 구성도
```
┌─────────────────────────────────────────────────────────────┐
│                   Google Drive (Source)                      │
│  ├─ Input_Folder (대기 영상)                                 │
│  ├─ Archive_Folder (완료)                                    │
│  └─ Error_Folder (실패)                                      │
└────────────────────────┬────────────────────────────────────┘
                         │
                    [Polling 감시]
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              Python ASP Controller (main.py)                │
│  ├─ DriveModule (파일 감지)                                 │
│  ├─ YouTubeModule (Shorts 업로드)                           │
│  ├─ [향후] InstagramModule (Reels 업로드)                   │
│  └─ LogManager (로깅)                                        │
└───────┬─────────────────────────────────────────────────────┘
        │
        ▼
   ┌─────────────┐
   │  YouTube    │
   │  Data API   │
   └─────────────┘
        │
        ▼
   ┌─────────────┐
   │  Shorts     │
   │  Published  │
   └─────────────┘
```

### 2.2 데이터 흐름 (Data Flow)
```
Step 1: Google Drive 파일 감지
   Input_Folder → File List 조회 → 최신/최오래 영상 선택

Step 2: 전처리
   파일명 파싱 → 메타데이터 추출 → 권한 공개로 변경

Step 3: 병렬/순차 업로드
   ├─ YouTube: Binary Stream 방식 (직접 업로드)
   └─ Instagram: URL 방식 (공개 링크 전송)

Step 4: 상태 확인
   YouTube: 즉시 응답 수신
   Instagram: Polling으로 인코딩 상태 확인 → 게시

Step 5: 후처리
   ├─ 성공: Archive_Folder로 이동 & 권한 복구
   └─ 실패: Error_Folder로 이동 & 로그 기록
```

---

## 3. 상세 기능 요구사항 (Functional Requirements)

### 3.1 소스 데이터 핸들링 (Google Drive Module)

#### FR-01: 파일 타겟팅 (File Targeting)
- **기능:** `Input_Folder`에서 업로드할 영상 파일 감지
- **지원 형식:** `.mp4`, `.mov`, `.mkv`
- **선택 모드:**
  - **자동 모드 - FIFO:** 가장 오래된 파일부터 순차적으로 선택 (기본값)
  - **자동 모드 - LIFO:** 가장 최신 파일부터 선택
  - **수동 모드:** 파일명을 인자로 받아 특정 파일 직접 선택
- **검증:** 영상 길이 60초 이상이면 경고 메시지 출력 (업로드는 진행)

#### FR-02: 전처리 (Pre-processing)
- **파일명 파싱:**
  - 입력: `20260121_맛있는요리_숏폼.mp4`
  - 출력 제목: `맛있는 요리`
  - 규칙: 날짜 제거 후 언더스코어 기준 분할 및 마지막 단어 제거
- **권한 관리:**
  - Instagram API 요구사항에 따라 파일 권한을 `Anyone with the link` (공개)로 임시 변경
  - 공개 다운로드 링크 생성: `https://drive.google.com/uc?export=download&id={FILE_ID}`
  - 링크 유효성 테스트 (HEAD 요청)

#### FR-03: 후처리 (Post-processing)
- **성공 케이스:**
  - 파일을 `Archive_Folder`로 이동
  - 권한을 원래대로 복구 (비공개)
  - 로그 기록: `[SUCCESS] {filename} uploaded to YouTube & Instagram`
- **실패 케이스:**
  - 파일을 `Error_Folder`로 이동
  - 실패 원인을 로그에 기록
  - 권한 복구 시도 (실패해도 계속 진행)

---

### 3.2 YouTube Shorts 업로드 모듈 (YouTube Module)

#### FR-04: API 기본 구성
- **Endpoint:** `POST https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable`
- **인증:** OAuth 2.0 Access Token (`.env`에서 로드)
- **요청 헤더:**
  ```
  Authorization: Bearer {ACCESS_TOKEN}
  Content-Type: application/json
  ```

#### FR-05: Shorts 특화 로직
- **필수 요소:**
  - 영상 길이: 60초 이하 (사전 검증)
  - 해시태그: 제목 또는 설명에 `#Shorts` 포함
- **메타데이터:**
  - `title`: 파일명에서 파싱한 제목
  - `description`: `#Shorts [생성날짜] [자동업로드]`
  - `tags`: `["shorts", "shortform", "viral"]`
- **분류:** `categoryId: 22` (Shorts 자동 분류)

#### FR-06: 공개 설정 (Visibility)
- **옵션:** 설정 파일(`config.yaml`)에서 선택
  - `public`: 즉시 공개 (기본값)
  - `unlisted`: 링크 공유 가능하나 검색 불가
  - `private`: 비공개 (검토 후 공개)
- **구현:** `privacyStatus` 파라미터로 제어

#### FR-07: 할당량 관리 (Quota Management)
- **감시:** 403 에러 코드 감지
- **에러 메시지 파싱:** `"quotaExceeded"` 문자열 포함 여부 확인
- **조치:**
  - 에러 메시지 출력: `[ERROR] YouTube Quota exceeded. Daily limit reached.`
  - 스크립트 실행 중단 (Instagram 업로드는 진행 검토)
  - 로그에 Quota 부족 기록

---

### 3.3 Instagram Reels 업로드 모듈 (Instagram Module)

#### FR-08: 미디어 컨테이너 생성 (Media Container Creation)
- **Endpoint:** `POST /{ig-user-id}/media`
- **요청 본문:**
  ```json
  {
    "video_url": "{GOOGLE_DRIVE_PUBLIC_URL}",
    "media_type": "REELS",
    "caption": "[생성된 캡션 텍스트]",
    "access_token": "{LONG_LIVED_TOKEN}"
  }
  ```
- **응답:** `creation_id` (컨테이너 ID) 추출 및 저장
- **에러 처리:**
  - `VIDEO_DOWNLOAD_ERROR`: 드라이브 링크 접근 불가 → 권한 재확인 후 재시도
  - `INVALID_VIDEO_FORMAT`: 영상 포맷 부적합 → 로그 기록 후 중단

#### FR-09: 상태 폴링 (Status Polling)
- **Endpoint:** `GET /{container-id}?fields=status`
- **폴링 조건:**
  - 주기: 10초
  - 최대 대기시간: 300초 (5분)
  - 최대 시도 횟수: 30회
- **상태값 종류:**
  - `PROCESSING`: 인코딩 중 → 대기 후 재시도
  - `FINISHED`: 완료 → 게시 단계로 진행
  - `ERROR`: 실패 → 에러 로그 기록 및 중단
- **타임아웃:** 5분 경과 시 `TIMEOUT` 에러로 처리

#### FR-10: 미디어 게시 (Media Publishing)
- **Endpoint:** `POST /{ig-user-id}/media_publish`
- **요청 본문:**
  ```json
  {
    "creation_id": "{CONTAINER_ID}",
    "access_token": "{LONG_LIVED_TOKEN}"
  }
  ```
- **응답:** `media_id` 수신 및 로그 기록
- **에러 처리:**
  - 게시 실패 시 로그 기록하고 중단

---

### 3.4 공통 기능 (Common Features)

#### FR-11: 메타데이터 매핑 (Metadata Mapping)
- **파일명 규칙 (예시):**
  ```
  📁 Input:    20260121_맛있는요리_숏폼.mp4
  📌 파싱 규칙: [날짜]_[제목1]_[제목2]
  ✅ 출력:
     - YouTube Title: "맛있는 요리" (#Shorts 자동 추가)
     - Instagram Caption: "맛있는 요리 | 2026.01.21 자동 업로드"
  ```
- **파일명 미발견 시:** 기본 제목 사용 (예: `Video_{timestamp}`)

#### FR-12: 로깅 (Logging)
- **로그 파일:** `logs/execution.log`
- **기록 형식:**
  ```
  [2026-01-21 15:35:22] [INFO] Starting upload pipeline...
  [2026-01-21 15:35:25] [INFO] Selected file: 20260121_맛있는요리_숏폼.mp4
  [2026-01-21 15:35:27] [INFO] Changed file permission to PUBLIC
  [2026-01-21 15:35:45] [SUCCESS] YouTube upload completed (video_id: abc123)
  [2026-01-21 15:35:47] [INFO] Instagram container created (creation_id: xyz789)
  [2026-01-21 15:36:00] [INFO] Instagram status: PROCESSING
  [2026-01-21 15:36:10] [INFO] Instagram status: FINISHED
  [2026-01-21 15:36:15] [SUCCESS] Instagram reels published (media_id: def456)
  [2026-01-21 15:36:17] [INFO] Moved file to Archive_Folder
  [2026-01-21 15:36:18] [SUCCESS] Pipeline completed successfully
  ```
- **레벨:** INFO, WARNING, ERROR, SUCCESS

---

## 4. 기술 스택 (Tech Stack)

### 4.1 개발 언어 및 환경
- **Python:** 3.10 이상
- **패키지 관리자:** [uv](https://github.com/astral-sh/uv) (빠르고 현대적인 Python 패키지 관리자)

#### 프로젝트 초기화
```bash
# uv로 프로젝트 초기화
uv init

# 의존성 설치
uv add google-api-python-client google-auth-oauthlib google-auth-httplib2
uv add requests python-dotenv pyyaml
uv add moviepy  # 선택: 영상 메타데이터 검증용

# 개발 의존성
uv add --dev pytest
```

### 4.2 의존성 라이브러리
```
# Google API & Authentication
google-api-python-client==2.89.0
google-auth-oauthlib==1.2.0
google-auth-httplib2==0.2.0

# HTTP Requests
requests==2.31.0

# Environment & Configuration
python-dotenv==1.0.0

# Logging (선택)
python-logging-loki==0.3.2

# Video Metadata (선택)
moviepy==1.0.3
```

### 4.3 인증 방식
- **Google (YouTube + Drive):**
  - 타입: OAuth 2.0 (Server-side)
  - 파일: `credentials.json`, `token.json`
  - 스코프: `https://www.googleapis.com/auth/youtube`, `https://www.googleapis.com/auth/drive`
- **Meta (Instagram):**
  - 타입: Long-lived Access Token (60일 유효)
  - 저장: `.env` 파일
  - 환경변수: `INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_USER_ID`

---

## 5. 설정 파일 (Configuration)

### 5.1 .env 파일 샘플
```dotenv
# Google API
GOOGLE_CREDENTIALS_PATH=./credentials.json

# Google Drive
DRIVE_FOLDER_INPUT_ID=1abc2def3ghi4jkl
DRIVE_FOLDER_ARCHIVE_ID=2xyz3uvw4rst5opq
DRIVE_FOLDER_ERROR_ID=3mno4pqr5stu6vwx

# YouTube
YOUTUBE_VISIBILITY=public  # public, unlisted, private

# Instagram
INSTAGRAM_ACCESS_TOKEN=abc123xyz789def456uvw...
INSTAGRAM_USER_ID=17841400000000000

# Logging
LOG_LEVEL=INFO
LOG_FILE=./logs/execution.log
```

### 5.2 config.yaml 샘플
```yaml
google_drive:
  polling_interval: 300  # 초 단위 (5분)
  supported_formats:
    - mp4
    - mov
    - mkv

youtube:
  api_version: v3
  visibility: public
  max_duration_seconds: 60
  tags:
    - shorts
    - shortform

instagram:
  polling_interval: 10  # 초 단위
  max_polling_attempts: 30
  timeout_seconds: 300

logging:
  level: INFO
  format: "[%(asctime)s] [%(levelname)s] %(message)s"
  date_format: "%Y-%m-%d %H:%M:%S"
```

---

## 6. 제약 사항 및 위험 요소 (Constraints & Risks)

### 6.1 Instagram URL 접근 제약 (Critical)
- **문제:** Meta Graph API는 로컬 파일 직접 업로드를 지원하지 않음.
- **해결:**
  1. 스크립트 실행 시 파일 권한을 `Anyone with the link` (공개)로 임시 변경
  2. 공개 다운로드 링크를 `video_url` 파라미터로 전송
  3. Instagram 업로드 완료 후 권한을 원래대로 복구 (비공개)
- **보안 권장:** 권한 복구 실패 시에도 알림을 발송하여 수동 확인 필요

### 6.2 YouTube API 할당량 (Quota Limit)
- **기본 할당량:** 10,000 unit/day
- **업로드 비용:** 1,600 unit/video
- **실질적 제한:** 하루 약 6개 영상 업로드 가능
- **상향 신청:** 할당량 추가 필요 시 Google에 요청 가능하나, 개인용 승인은 어려움
- **대응:** Quota 초과 시 `403` 에러를 감지하여 스크립트 즉시 중단

### 6.3 Instagram 토큰 만료 (Token Expiration)
- **기본 토큰:** 1시간 유효
- **Long-lived 토큰:** 약 60일 유효
- **만료 시:** 스크립트가 `401 INVALID_ACCESS_TOKEN` 에러로 중단
- **관리 전략:**
  - `.env` 파일에 Long-lived 토큰 저장
  - 만료 14일 전 갱신 알림 발송 (선택 사항)

### 6.4 파일 형식 검증 부재
- **위험:** 지원하지 않는 코덱(예: VP9)이나 손상된 파일이 업로드될 수 있음
- **개선 방안:** `moviepy` 또는 `ffmpeg`를 사용한 사전 검증 (선택 사항)

### 6.5 인스타그램 폴링 타임아웃
- **시나리오:** 인스타그램 서버의 인코딩이 5분 이상 지연되면 `TIMEOUT` 에러
- **대응:** 타임아웃 발생 시 컨테이너 ID를 로그에 기록하여 수동 게시 가능하도록 설계

---

## 7. 개발 마일스톤 (Development Milestones)

### Phase 1: 환경 구성 (Setup)
- [ ] GCP 프로젝트 생성 및 YouTube Data API v3 활성화
- [ ] Google Drive API 활성화 및 OAuth 2.0 인증 설정
- [ ] Meta Developer 앱 생성 및 Instagram Graph API 연동
- [ ] Long-lived Access Token 발급
- [ ] `.env` 파일 작성 및 폴더 구조 초기화

### Phase 2: Google Drive 모듈 (Drive Module)
- [ ] `DriveModule` 클래스 구현
  - [ ] 폴더 내 파일 리스트 조회
  - [ ] FIFO/LIFO 선택에 따른 파일 선택 로직
  - [ ] 파일명 파싱 및 메타데이터 추출
  - [ ] 파일 권한 공개/복구 기능
  - [ ] 파일 이동 기능 (Archive/Error)
- [ ] 단위 테스트 작성 및 실행

### Phase 3: YouTube 모듈 (YouTube Module)
- [ ] `YouTubeModule` 클래스 구현
  - [ ] OAuth 2.0 토큰 로드 및 갱신
  - [ ] Resumable Upload 구현
  - [ ] 메타데이터(제목, 설명, 태그) 설정
  - [ ] 공개 설정 (public/private/unlisted)
  - [ ] Quota 초과 에러 감지 및 처리
- [ ] 단위 테스트 작성 및 실행
- [ ] Sandbox 계정으로 테스트 업로드

### Phase 4: Instagram 모듈 (Instagram Module)
- [ ] `InstagramModule` 클래스 구현
  - [ ] 토큰 로드 및 유효성 검증
  - [ ] Media Container 생성 (3-Step Process)
  - [ ] 상태 폴링 로직 (Polling)
  - [ ] Media Publish 요청
  - [ ] 타임아웃 및 에러 핸들링
- [ ] 단위 테스트 작성 및 실행
- [ ] 테스트 계정으로 Reels 게시 확인

### Phase 5: 통합 및 예외 처리 (Integration)
- [ ] `main.py` 작성 (메인 파이프라인)
  - [ ] 모듈 간 데이터 흐름 연결
  - [ ] 예외 처리 및 복구 로직
  - [ ] 파일 이동 및 권한 복구 로직
- [ ] 엔드-투-엔드(E2E) 테스트
- [ ] 로깅 및 모니터링 설정

### Phase 6: 배포 및 문서화 (Deployment)
- [ ] Docker 컨테이너화 (선택 사항)
- [ ] Cron Job 또는 Task Scheduler 설정
- [ ] README.md 및 설치 가이드 작성
- [ ] 트러블슈팅 가이드 작성

---

## 8. 테스트 전략 (Test Strategy)

### 8.1 단위 테스트 (Unit Test)
```python
# test_drive_module.py
def test_parse_filename():
    """파일명 파싱 테스트"""
    filename = "20260121_맛있는요리_숏폼.mp4"
    title = parse_filename(filename)
    assert title == "맛있는 요리"

def test_generate_public_link():
    """공개 링크 생성 테스트"""
    drive = DriveModule()
    link = drive.generate_public_link(file_id="abc123")
    assert link.startswith("https://drive.google.com/uc?")
```

### 8.2 통합 테스트 (Integration Test)
```python
# test_integration.py
def test_full_pipeline_with_test_video():
    """전체 파이프라인 테스트"""
    # 테스트 영상 준비
    test_file_id = "test_video_123"
    
    # 파이프라인 실행
    result = run_pipeline(test_file_id)
    
    # YouTube 업로드 확인
    assert result['youtube_status'] == 'SUCCESS'
    
    # Instagram 업로드 확인
    assert result['instagram_status'] == 'SUCCESS'
```

### 8.3 엔드-투-엔드 테스트 (E2E Test)
1. 테스트 영상을 `Input_Folder`에 업로드
2. 스크립트 실행
3. YouTube 및 Instagram에서 영상 공개 확인
4. 파일이 `Archive_Folder`로 이동했는지 확인
5. 로그 파일에 SUCCESS 기록 확인

---

## 9. 배포 및 운영 (Deployment & Operations)

### 9.1 Cron Job 설정 (Linux/Mac)
```bash
# 매일 오전 10시에 파이프라인 실행
0 10 * * * cd /path/to/project && python main.py >> logs/cron.log 2>&1
```

### 9.2 Windows Task Scheduler
- 작업명: `Auto-Shorts-Pipeline`
- 트리거: 매일 오전 10시
- 작업: `python.exe main.py`

### 9.3 모니터링
- 로그 파일 정기 확인
- 실패 알림 설정 (Slack, Email 등)

---

## 10. 향후 확장 기능 (Future Enhancements)

1. **TikTok 지원:**
2. **스케줄링:** 특정 시간에 자동 업로드
3. **메타데이터 DB:** 업로드 이력 관리 및 중복 방지
4. **AI 캡션 생성:** OpenAI API를 이용한 자동 캡션 작성
5. **웹 대시보드:** 업로드 상태 실시간 모니터링
6. **멀티 계정:** 여러 YouTube/Instagram 계정 동시 관리

---

## 11. 참고 자료 (References)

- [YouTube Data API v3 문서](https://developers.google.com/youtube/v3)
- [Google Drive API 문서](https://developers.google.com/drive/api/v3/about-sdk)
- [Instagram Graph API 문서](https://developers.facebook.com/docs/instagram-api)
- [Meta for Developers](https://developers.facebook.com)

---

**작성일:** 2026-01-21  
**버전:** 1.0  
**상태:** Active

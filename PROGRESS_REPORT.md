# Auto-Shorts-Pipeline 개발 진행 보고서

**작성일**: 2026-01-21  
**프로젝트**: Auto-Shorts-Pipeline (ASP)  
**상태**: ✅ 1차 릴리즈 완료

---

## 📋 프로젝트 개요

| 항목 | 내용 |
|------|------|
| **목적** | Google Drive에 저장된 숏폼 영상을 YouTube Shorts에 자동 업로드 |
| **핵심 가치** | 100% 공식 API 사용으로 계정 안전성 확보, 반복 업무 자동화 |
| **개발 환경** | Python 3.11, uv 패키지 관리자 |
| **소요 시간** | 약 30분 (계획 수립 ~ E2E 테스트 완료) |

---

## ✅ 완료된 작업

### Phase 1: 환경 구성
- [x] uv 프로젝트 초기화 및 의존성 설치
- [x] 프로젝트 디렉토리 구조 생성 (`src/`, `tests/`, `logs/`)
- [x] 설정 파일 작성 (`.env`, `config.yaml`, `.gitignore`)
- [x] `config.py`, `log_manager.py` 모듈 구현

### Phase 2: Google Drive 모듈
- [x] `drive_module.py` 구현
  - OAuth 2.0 인증 (`_authenticate`)
  - 파일 목록 조회 (`list_files`)
  - FIFO/LIFO/수동 파일 선택 (`select_file`)
  - 파일명 파싱 및 메타데이터 추출 (`parse_filename`)
  - 파일 다운로드 (`download_file`)
  - Archive/Error 폴더 이동 (`move_file`)

### Phase 3: YouTube 모듈
- [x] `youtube_module.py` 구현
  - Shorts 최적화 메타데이터 빌더 (`build_metadata`)
  - Resumable Upload 구현 (`upload_video`)
  - Quota 초과 에러 감지 및 처리 (`QuotaExceededError`)

### Phase 4: 통합 및 테스트
- [x] `main.py` 메인 파이프라인 구현
- [x] CLI 인터페이스 (`--mode`, `--file` 옵션)
- [x] 단위 테스트 작성 (8개 테스트 통과)
- [x] E2E 테스트 성공

---

## 🔧 기술 스택

```
# 핵심 의존성
google-api-python-client  # Google API 클라이언트
google-auth-oauthlib      # OAuth 2.0 인증
requests                  # HTTP 요청
python-dotenv             # 환경 변수 관리
pyyaml                    # YAML 설정 파일
moviepy                   # 테스트 영상 생성

# 개발 의존성
pytest                    # 테스트 프레임워크
```

---

## 📁 프로젝트 구조

```
uploader/
├── src/
│   ├── __init__.py
│   ├── config.py           # 환경변수/YAML 설정 로더
│   ├── log_manager.py      # 로깅 설정
│   ├── drive_module.py     # Google Drive 연동
│   ├── youtube_module.py   # YouTube Shorts 업로드
│   └── main.py             # 메인 파이프라인 & CLI
├── tests/
│   ├── __init__.py
│   └── test_drive_module.py
├── logs/
│   └── execution.log
├── credentials.json        # OAuth 클라이언트 (gitignore)
├── token.json             # 인증 토큰 (gitignore)
├── .env                   # 환경변수 (gitignore)
├── .env.example           # 환경변수 템플릿
├── config.yaml            # 설정 파일
├── pyproject.toml         # uv 의존성 관리
├── README.md              # 프로젝트 문서
├── PRD_Auto_Shorts_Pipeline.md  # 요구사항 문서
└── prepare_test_video.py  # 테스트 영상 생성 스크립트
```

---

## 🧪 테스트 결과

### 단위 테스트
```
tests/test_drive_module.py ... 8 passed ✓
```

### E2E 테스트 (2026-01-21 16:55)
```
[INFO] Found 1 video file(s) in Input folder
[INFO] Selected: 20260121_TestUpload_20260121_165459_Shorts.mp4
[INFO] Parsed title: TestUpload 20260121 165459
[INFO] Downloading video from Drive...
[INFO] Download progress: 100%
[INFO] Uploading to YouTube Shorts...
[SUCCESS] YouTube upload completed: https://www.youtube.com/shorts/HSz0FNFAqYs
[INFO] Moved file to archive folder
[SUCCESS] Pipeline completed successfully!
```

**결과**: YouTube Shorts 업로드 성공 ✅  
**URL**: https://www.youtube.com/shorts/HSz0FNFAqYs

---

## ⚙️ 환경 설정

### Google Drive 폴더 구성
| 폴더 | ID | 용도 |
|------|------|------|
| Input | `1P-EYHK2Et-1Rtm5eOHSDp-JftO5bYyAA` | 업로드 대기 영상 |
| Archive | `12zTJ50va6eVbIhu6RYPZIhJTC2hYhKU8` | 완료된 영상 |
| Error | `1RxKY1d14qX-vTTxp4WkflJeGX0OYIYGA` | 실패한 영상 |

### GCP API 활성화
- [x] YouTube Data API v3
- [x] Google Drive API
- [x] OAuth 동의 화면 → 프로덕션 모드

---

## 🚀 사용 방법

```bash
# 1. 환경 설정 (최초 1회)
cp .env.example .env
# .env 파일에 Drive 폴더 ID 입력

# 2. 파이프라인 실행
uv run python -m src.main              # FIFO (기본)
uv run python -m src.main --mode lifo  # LIFO (최신 우선)
uv run python -m src.main --file "영상.mp4"  # 특정 파일
```

---

## 📌 향후 계획

### 단기 (보류 상태)
| 기능 | 상태 | 비고 |
|------|------|------|
| Instagram Reels 업로드 | ⏸️ 보류 | 토큰 발급 지연으로 향후 확장 |

### 중장기
- [ ] Cron Job 설정으로 완전 자동화
- [ ] TikTok 지원 추가
- [ ] AI 캡션 자동 생성 (OpenAI API 연동)
- [ ] 웹 대시보드 구축
- [ ] 멀티 계정 지원

---

## 📝 주요 이슈 및 해결

| 이슈 | 원인 | 해결 |
|------|------|------|
| OAuth 인증 차단 | 앱이 테스트 모드 | GCP에서 프로덕션으로 변경 |
| WSL에서 브라우저 미열림 | xdg-open 미지원 | URL 수동 복사하여 인증 |

---

## 🔗 참고 자료

- [YouTube Data API v3 문서](https://developers.google.com/youtube/v3)
- [Google Drive API 문서](https://developers.google.com/drive/api/v3)
- [PRD 문서](./PRD_Auto_Shorts_Pipeline.md)

---

**작성자**: Auto-Shorts-Pipeline 개발팀  
**버전**: 1.0.0

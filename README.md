# Auto-Shorts-Pipeline

Google Drive 기반 숏폼 영상을 YouTube Shorts에 자동 업로드하는 파이프라인.

## 사전 요구사항

- Python 3.10+
- [uv](https://github.com/astral-sh/uv) 패키지 관리자
- Google Cloud Platform 프로젝트
  - YouTube Data API v3 활성화
  - Google Drive API 활성화
  - OAuth 2.0 Client ID (`credentials.json`)

## 설치

```bash
# 의존성 설치
uv sync

# 환경 변수 설정
cp .env.example .env
# .env 파일을 편집하여 Drive 폴더 ID 입력
```

## 사용법

```bash
# 가장 오래된 파일부터 업로드 (FIFO)
uv run python -m src.main

# 가장 최근 파일부터 업로드 (LIFO)
uv run python -m src.main --mode lifo

# 특정 파일 업로드
uv run python -m src.main --file "파일명.mp4"
```

## 프로젝트 구조

```
uploader/
├── src/
│   ├── main.py           # 메인 파이프라인
│   ├── config.py         # 설정 로드
│   ├── drive_module.py   # Google Drive 연동
│   ├── youtube_module.py # YouTube 업로드
│   └── log_manager.py    # 로깅
├── tests/
├── logs/
├── credentials.json      # OAuth 인증 (gitignore)
├── .env                  # 환경 변수 (gitignore)
└── config.yaml           # 설정 파일
```

## 환경 변수

| 변수명 | 설명 |
|--------|------|
| `GOOGLE_CREDENTIALS_PATH` | credentials.json 경로 |
| `DRIVE_FOLDER_INPUT_ID` | 입력 폴더 ID |
| `DRIVE_FOLDER_ARCHIVE_ID` | 완료 폴더 ID |
| `DRIVE_FOLDER_ERROR_ID` | 에러 폴더 ID |
| `YOUTUBE_VISIBILITY` | public/unlisted/private |

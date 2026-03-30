# Pharmacy Finder

공공 약국 정보 Open API와 Google Maps를 활용해 근처 약국을 찾는 웹 서비스입니다.

사용자는 지역과 시군구, 운영 요일, 약국명으로 약국을 검색할 수 있고, `영업중인 약국 찾기` 기능을 통해 현재 위치 기준 5km 이내의 영업중 약국을 조회할 수 있습니다. 결과는 리스트와 지도에 함께 표시되며, 약국명, 주소, 전화번호, 운영시간, 좌표 정보를 확인할 수 있습니다.

## 주요 기능

- 지역 선택 `Q0`, 시군구 선택 `Q1`, 요일 선택 `QT`, 기관명 검색 `QN`
- 약국 목록 조회 및 페이지네이션
- 현재 위치 기반 근처 약국 탐색
- 현재 위치 기준 5km 이내 영업중 약국 조회
- Google Maps 기반 지도 마커 표시
- Streamlit 기반 백엔드 대시보드
- SQLite 캐시 및 약국 데이터 저장

## 기술 스택

- Frontend: React + Vite
- Backend: Python + Streamlit
- Database: SQLite
- External APIs:
  - 공공데이터포털 약국 정보 조회 API
  - Google Maps JavaScript API

## 프로젝트 구조

- `frontend`: React + Vite 프론트엔드
- `backend`: Python API 프록시, SQLite, Streamlit 대시보드

## GitHub에서 클론 후 로컬에서 실행하는 방법

### 1. 프로젝트 클론

```powershell
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd OSS_pharmacy
```

### 2. 백엔드 환경변수 파일 생성

`backend/.env.example` 파일을 복사해서 `backend/.env`를 만듭니다.

```powershell
Copy-Item .\backend\.env.example .\backend\.env
```

`backend/.env`에 아래 값을 채워 주세요.

```env
PHARMACY_API_BASE_URL=https://apis.data.go.kr/B552657
PHARMACY_API_SERVICE_KEY=여기에_공공데이터포털_서비스키
FRONTEND_ORIGIN=http://localhost:5173
DATABASE_PATH=backend/data/pharmacy.db
```

설명:
- `PHARMACY_API_SERVICE_KEY`: 공공데이터포털에서 발급받은 약국 정보 조회 API 서비스 키
- `FRONTEND_ORIGIN`: 프론트엔드 개발 서버 주소
- `DATABASE_PATH`: 로컬 SQLite 파일 저장 경로

### 3. 프론트엔드 환경변수 파일 생성

`frontend/.env.example` 파일을 복사해서 `frontend/.env`를 만듭니다.

```powershell
Copy-Item .\frontend\.env.example .\frontend\.env
```

`frontend/.env`에 아래 값을 채워 주세요.

```env
VITE_API_BASE_URL=https://apis.data.go.kr/B552657
VITE_API_SERVICE_KEY=
VITE_GOOGLE_MAPS_API_KEY=여기에_구글맵_API_키
VITE_BACKEND_BASE_URL=http://localhost:8000
```

설명:
- `VITE_GOOGLE_MAPS_API_KEY`: Google Maps JavaScript API 키
- `VITE_BACKEND_BASE_URL`: 로컬 백엔드 서버 주소

참고:
- 현재 구조에서는 공공 API 호출을 백엔드 프록시가 담당하므로 프론트의 `VITE_API_SERVICE_KEY`는 비워 둬도 됩니다.

### 4. 백엔드 실행

```powershell
cd .\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r .\requirements.txt
python .\api_server.py
```

백엔드 서버가 정상 실행되면 기본적으로 `http://localhost:8000` 에서 동작합니다.

### 5. Streamlit 대시보드 실행

백엔드와 별도의 터미널에서 실행합니다.

```powershell
cd .\backend
.\.venv\Scripts\Activate.ps1
streamlit run .\streamlit_app.py
```

### 6. 프론트엔드 실행

새 터미널에서 실행합니다.

```powershell
cd .\frontend
npm install
npm run dev
```

프론트엔드 개발 서버가 실행되면 브라우저에서 Vite가 안내하는 주소로 접속하면 됩니다. 보통 `http://localhost:5173` 입니다.

## 실행 순서 요약

1. 저장소 클론
2. `backend/.env`, `frontend/.env` 생성
3. 백엔드 API 서버 실행
4. Streamlit 실행
5. 프론트엔드 실행

## 주의사항

- API 서비스 키와 Google Maps 키는 절대 코드에 하드코딩하지 않습니다.
- 실제 키는 `.env` 파일에만 저장하고, `.gitignore`에 의해 Git에 올라가지 않도록 설정되어 있습니다.
- 공공 API 특성상 일부 지역/운영시간 데이터는 비어 있거나 형식이 일정하지 않을 수 있습니다.

## 참고 환경변수

### Frontend

- `VITE_API_BASE_URL=https://apis.data.go.kr/B552657`
- `VITE_API_SERVICE_KEY=`
- `VITE_GOOGLE_MAPS_API_KEY=`
- `VITE_BACKEND_BASE_URL=http://localhost:8000`

### Backend

- `PHARMACY_API_BASE_URL=https://apis.data.go.kr/B552657`
- `PHARMACY_API_SERVICE_KEY=`
- `FRONTEND_ORIGIN=http://localhost:5173`
- `DATABASE_PATH=backend/data/pharmacy.db`

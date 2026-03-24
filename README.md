# QR 정품/가품 판별 데모

특정 URL과 난수형 파라미터를 포함한 QR을 생성하고, 스캔 시 아래처럼 동작하는 시연용 웹 앱입니다.

- 최초 1회 스캔: `정품입니다`
- 2회 이상 스캔: `가품 / 재사용 의심`

## 기능

- QR 생성 관리자 화면
- URL + 난수 파라미터 저장
- QR 이미지 즉시 생성
- 스캔 횟수 누적 저장
- 스캔 이력 조회
- Render/Railway 등 배포 가능 구조

## 로컬 실행

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

브라우저에서 `http://localhost:5000` 접속

## Render 배포

1. 이 폴더를 GitHub 저장소에 업로드
2. Render에서 New Web Service 선택
3. 저장소 연결
4. 아래 값 사용
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`
5. 배포 후 발급된 URL로 접속

## 시연 흐름

1. 관리자 화면에서 대상 URL 입력 후 QR 생성
2. 생성된 QR을 모바일로 1회 스캔 → 정품 페이지 표시
3. 같은 QR을 다시 스캔 → 가품/재사용 의심 페이지 표시
4. 이력 보기에서 접속 로그 확인

## 주의

이 프로젝트는 **시연용**입니다. 실제 운영 시에는 아래 추가가 필요합니다.

- 관리자 로그인
- 제품 단위 식별자 정책
- 위변조 방지 로직 강화
- 디바이스/지역/시간대 기반 탐지
- HTTPS, WAF, 로그 보안, 백업 정책

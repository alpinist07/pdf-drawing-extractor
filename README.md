# 📐 PDF 도면 치수 추출기

Google Cloud Document AI를 활용하여 PDF 도면에서 치수, 공차, 넘버링을 자동으로 추출하고 엑셀 파일로 변환하는 웹 애플리케이션입니다.

## 🌟 주요 기능

- **자동 OCR 처리**: Google Cloud Document AI를 사용한 고정밀 문자 인식
- **넘버링 인식**: ①, (1), [1] 등 다양한 도면 넘버링 형식 지원
- **치수 패턴 추출**:
  - 직경 (Ø, φ, ⌀)
  - 반지름 (R, r)
  - 각도 (°)
  - 나사 규격 (M8x1.25)
  - 양방향/단방향 공차 (±0.1, +0.05/-0.02)
  - ISO 끼워맞춤 공차 (H7, f7)
- **공간 매칭**: 넘버링과 치수의 위치 기반 자동 매칭
- **엑셀 출력**:
  - 구조화된 치수 목록
  - 요약 정보 시트
  - OCR 원본 데이터 검증 시트 (옵션)
- **웹 인터페이스**: 드래그 앤 드롭 파일 업로드, 실시간 진행 상태, 결과 미리보기

## 📋 요구사항

- Python 3.8+
- Google Cloud Platform 계정 (Document AI 사용 시)
- Flask 및 관련 라이브러리

## 🚀 설치 및 설정

### 1. 프로젝트 클론 또는 다운로드

```bash
cd drawing-extractor
```

### 2. 가상환경 생성 (권장)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. 패키지 설치

```bash
pip install -r requirements.txt
```

### 4. Google Cloud Document AI 설정 (실제 OCR 사용 시)

#### 4.1 GCP 프로젝트 설정

1. [Google Cloud Console](https://console.cloud.google.com/)에서 프로젝트 생성
2. Document AI API 활성화
   - API 및 서비스 > 라이브러리에서 "Document AI API" 검색
   - API 활성화 클릭

#### 4.2 프로세서 생성

1. Document AI > 프로세서로 이동
2. "프로세서 만들기" 클릭
3. "Document OCR" 선택
4. 프로세서 이름 입력 및 리전 선택 (예: us)
5. 생성된 프로세서 ID 복사

#### 4.3 서비스 계정 키 생성

1. IAM 및 관리자 > 서비스 계정
2. 서비스 계정 만들기
3. Document AI 사용자 역할 부여
4. 키 생성 (JSON 형식)
5. 다운로드한 JSON 파일을 프로젝트 폴더에 저장

#### 4.4 환경 변수 설정

프로젝트 루트에 `.env` 파일 생성:

```env
# Google Cloud 설정
GCP_PROJECT_ID=your-project-id
GCP_LOCATION=us
GCP_PROCESSOR_ID=your-processor-id
GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account-key.json

# Mock 모드 설정 (개발/테스트용)
# true: Mock 데이터 사용, false: 실제 Document AI 사용
USE_MOCK_OCR=false

# Flask 설정
SECRET_KEY=your-secret-key-here
```

**환경 변수 설명:**
- `GCP_PROJECT_ID`: Google Cloud 프로젝트 ID
- `GCP_LOCATION`: Document AI 프로세서 위치 (기본값: us)
- `GCP_PROCESSOR_ID`: Document AI 프로세서 ID
- `GOOGLE_APPLICATION_CREDENTIALS`: 서비스 계정 키 JSON 파일 경로
- `USE_MOCK_OCR`: Mock 모드 활성화 여부 (true/false)

### 5. 테스트 모드로 실행 (Document AI 없이)

Document AI 설정 없이 Mock 데이터로 테스트할 수 있습니다:

```env
USE_MOCK_OCR=true
```

이 경우 미리 정의된 샘플 데이터로 애플리케이션을 테스트할 수 있습니다.

## 💻 실행

```bash
python app.py
```

브라우저에서 http://localhost:5000 접속

## 📖 사용 방법

1. **PDF 업로드**
   - 웹 페이지에서 PDF 파일을 드래그 앤 드롭하거나 클릭하여 선택
   - 최대 파일 크기: 50MB

2. **옵션 선택**
   - "검증용 OCR 원본 데이터 포함": 원본 OCR 결과를 엑셀에 추가

3. **처리 대기**
   - 자동으로 OCR 처리 및 치수 추출 진행
   - 진행 상태 표시줄로 진행 상황 확인

4. **결과 확인**
   - 요약 정보 (총 치수 개수, 공차 포함 개수 등)
   - 데이터 미리보기 (처음 10개 항목)

5. **엑셀 다운로드**
   - "엑셀 파일 다운로드" 버튼 클릭
   - 다운로드된 파일에는 3개 시트 포함:
     - **요약**: 전체 분석 결과 요약
     - **치수 목록**: 추출된 치수 데이터
     - **OCR 원본**: 원본 OCR 데이터 (옵션)

## 📁 출력 엑셀 형식

### 치수 목록 시트

| 번호 | 넘버링 | 치수 | 공차 | 끼워맞춤 | 유형 | 기호 | 원문 | 거리(px) |
|------|--------|------|------|----------|------|------|------|----------|
| 1 | ① | 100 | ±0.1 | | 길이 | | 100±0.1 | 28.3 |
| 2 | ② | 50 | | H7 | 직경 | Ø | Ø50H7 | 30.0 |
| 3 | ③ | 10 | | | 반지름 | R | R10 | 25.5 |

### 지원하는 도면 표기법

#### 넘버링
- 원형 숫자: ①②③④⑤...⑳
- 괄호: (1), (2), (3)...
- 대괄호: [1], [2], [3]...
- 평문: 1., 2., 3.

#### 치수
- **직경**: Ø50, φ100, ⌀25
- **반지름**: R10, r5.5
- **각도**: 45°, 30°±1°
- **나사**: M8, M10x1.5
- **공차**:
  - 양방향: ±0.1, ± 0.05
  - 단방향: +0.05/-0.02
  - ISO 끼워맞춤: H7, f7, H7/g6

## 🏗️ 프로젝트 구조

```
drawing-extractor/
├── app.py                    # Flask 메인 애플리케이션
├── ocr_processor.py          # Document AI OCR 처리
├── dimension_extractor.py    # 치수/넘버링 추출 로직
├── excel_generator.py        # 엑셀 파일 생성
├── requirements.txt          # 패키지 의존성
├── README.md                 # 이 파일
├── .env                      # 환경 변수 (생성 필요)
├── templates/
│   └── index.html           # 웹 UI
├── static/
│   ├── style.css            # 스타일시트
│   ├── script.js            # JavaScript
│   └── downloads/           # 생성된 엑셀 파일 저장
└── uploads/                 # 업로드된 PDF 임시 저장
```

## 🔧 주요 모듈 설명

### dimension_extractor.py
- 정규표현식 기반 치수 패턴 매칭
- 넘버링 인식
- 공간적 근접성 알고리즘으로 넘버링-치수 매칭
- 엑셀 형식 변환

### ocr_processor.py
- Google Cloud Document AI 클라이언트
- PDF OCR 처리
- Bounding box 좌표 추출
- 테이블 감지 (치수표 자동 인식)
- Mock 데이터 생성 (테스트용)

### excel_generator.py
- pandas/openpyxl 기반 엑셀 생성
- 스타일 적용 (헤더, 테두리, 정렬)
- 요약 시트 생성
- 검증용 OCR 원본 시트 추가

### app.py
- Flask 라우팅
- 파일 업로드 처리
- OCR 및 치수 추출 파이프라인
- 결과 JSON 반환

## 🎯 알고리즘 설명

### 넘버링-치수 매칭 알고리즘

1. **텍스트 분류**
   - OCR 결과를 넘버링과 치수로 분류
   - 각각의 정규표현식 패턴 적용

2. **공간 분석**
   - 각 항목의 bounding box 중심점 계산
   - 유클리드 거리로 근접성 측정

3. **매칭**
   - 각 넘버링에 대해 검색 반경(기본 100px) 내의 치수 탐색
   - 가장 가까운 치수를 매칭
   - 대안 치수도 저장 (상위 3개)

4. **결과 정렬**
   - 넘버링 순서대로 정렬
   - 엑셀 형식으로 변환

## ⚠️ 제한사항 및 알려진 이슈

1. **OCR 정확도**
   - 손글씨나 저화질 이미지는 인식률이 낮을 수 있음
   - 특수 기호(Ø, ±)가 일반 문자(O, +/-)로 오인식 가능

2. **도면 표기법**
   - 모든 국가/산업별 표준을 100% 지원하지 않음
   - 복잡한 기하공차 데이터 프레임은 미지원

3. **매칭 정확도**
   - 넘버링과 치수가 멀리 떨어진 경우 매칭 실패 가능
   - 검색 반경 조정 가능 (`DimensionExtractor(search_radius=150)`)

4. **성능**
   - 대용량 PDF(100페이지 이상)는 처리 시간이 오래 걸릴 수 있음

## 🔍 문제 해결

### Document AI 오류

**오류**: "Processor ID가 설정되지 않았습니다"
```
해결: .env 파일에 GCP_PROCESSOR_ID 설정 확인
```

**오류**: "Permission denied"
```
해결: 서비스 계정에 Document AI 사용자 역할 부여 확인
```

### Mock 모드가 계속 실행됨

```
해결: .env 파일에서 USE_MOCK_OCR=false 설정
     GOOGLE_APPLICATION_CREDENTIALS 경로 확인
```

### 치수가 추출되지 않음

```
해결: 1. PDF 품질 확인 (해상도 300dpi 이상 권장)
     2. search_radius 값 증가
     3. OCR 원본 데이터 시트 확인하여 텍스트가 인식되었는지 확인
```

## 🚀 고급 설정

### 검색 반경 조정

`app.py`에서:
```python
dimension_extractor = DimensionExtractor(search_radius=150)  # 기본값: 100
```

### 사용자 정의 패턴 추가

`dimension_extractor.py`의 `DIMENSION_PATTERNS`에 패턴 추가:
```python
DIMENSION_PATTERNS = {
    # 기존 패턴...
    'custom_pattern': r'your_regex_here',
}
```

## 📝 라이선스

이 프로젝트는 MIT 라이선스를 따릅니다.

## 🤝 기여

버그 리포트, 기능 제안, Pull Request를 환영합니다!

## 📞 지원

문제가 발생하면 이슈를 등록해 주세요.

---

**Note**: 이 애플리케이션은 Google Cloud Document AI를 사용하며, 사용량에 따라 비용이 발생할 수 있습니다.
[Document AI 가격 정책](https://cloud.google.com/document-ai/pricing)을 확인하세요.

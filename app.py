"""
Flask 웹 애플리케이션
PDF 도면 치수 추출 및 엑셀 변환 서비스
"""
import os
import uuid
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from ocr_processor import OCRProcessor
from dimension_extractor import DimensionExtractor
from excel_generator import ExcelGenerator

# 환경 변수 로드
load_dotenv()

# Flask 앱 초기화
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB 제한
app.config['ALLOWED_EXTENSIONS'] = {'pdf'}

# 디렉토리 생성
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('static/downloads', exist_ok=True)

# Google Cloud 설정
PROJECT_ID = os.environ.get('GCP_PROJECT_ID', '')
LOCATION = os.environ.get('GCP_LOCATION', 'us')
PROCESSOR_ID = os.environ.get('GCP_PROCESSOR_ID', '')
USE_MOCK = os.environ.get('USE_MOCK_OCR', 'true').lower() == 'true'

# 프로세서 초기화
ocr_processor = None
if PROJECT_ID and PROCESSOR_ID and not USE_MOCK:
    try:
        ocr_processor = OCRProcessor(PROJECT_ID, LOCATION, PROCESSOR_ID)
        print(f"[OK] Document AI initialized (Project: {PROJECT_ID})")
    except Exception as e:
        print(f"[WARNING] Document AI initialization failed: {e}")
        print("  Running in Mock mode.")
        USE_MOCK = True
else:
    print("[WARNING] Document AI not configured. Running in Mock mode.")
    USE_MOCK = True

dimension_extractor = DimensionExtractor(search_radius=100)
excel_generator = ExcelGenerator()


def allowed_file(filename):
    """허용된 파일 확장자 확인"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


@app.route('/')
def index():
    """메인 페이지"""
    return render_template('index.html', use_mock=USE_MOCK)


@app.route('/upload', methods=['POST'])
def upload_file():
    """PDF 파일 업로드 및 처리"""
    try:
        # 파일 확인
        if 'file' not in request.files:
            return jsonify({'error': '파일이 없습니다.'}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({'error': '파일이 선택되지 않았습니다.'}), 400

        if not allowed_file(file.filename):
            return jsonify({'error': 'PDF 파일만 업로드 가능합니다.'}), 400

        # 파일 저장
        filename = secure_filename(file.filename)
        unique_id = str(uuid.uuid4())[:8]
        saved_filename = f"{unique_id}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], saved_filename)
        file.save(filepath)

        # OCR 처리
        if USE_MOCK or not ocr_processor:
            # Mock 데이터 사용
            ocr_results = OCRProcessor(PROJECT_ID or "mock", LOCATION).process_pdf_mock(filepath)
        else:
            # 실제 Document AI 사용
            ocr_results = ocr_processor.process_pdf(filepath)

        # 치수 추출 및 매칭
        matched_results = dimension_extractor.match_numbering_to_dimensions(ocr_results)

        # 엑셀 형식으로 변환
        excel_data = dimension_extractor.format_for_excel(matched_results)

        # 엑셀 파일 생성
        excel_filename = f"{unique_id}_{os.path.splitext(filename)[0]}_dimensions.xlsx"
        excel_path = os.path.join('static', 'downloads', excel_filename)

        excel_generator.generate_excel_with_summary(
            excel_data,
            excel_path,
            original_filename=filename
        )

        # 검증 시트 추가 (옵션)
        if request.form.get('include_validation', 'false') == 'true':
            excel_generator.add_validation_sheet(excel_path, ocr_results, matched_results)

        # 결과 반환
        return jsonify({
            'success': True,
            'message': '처리가 완료되었습니다.',
            'data': {
                'total_items': len(matched_results),
                'excel_file': excel_filename,
                'download_url': f'/download/{excel_filename}',
                'preview': excel_data[:10],  # 처음 10개 미리보기
                'summary': {
                    'total': len(excel_data),
                    'with_tolerance': sum(1 for item in excel_data if item.get('공차')),
                    'with_fit': sum(1 for item in excel_data if item.get('끼워맞춤')),
                }
            }
        })

    except Exception as e:
        return jsonify({'error': f'처리 중 오류 발생: {str(e)}'}), 500

    finally:
        # 업로드된 PDF 파일 삭제 (옵션)
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except:
                pass


@app.route('/download/<filename>')
def download_file(filename):
    """엑셀 파일 다운로드"""
    try:
        filepath = os.path.join('static', 'downloads', secure_filename(filename))

        if not os.path.exists(filepath):
            return jsonify({'error': '파일을 찾을 수 없습니다.'}), 404

        return send_file(
            filepath,
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

    except Exception as e:
        return jsonify({'error': f'다운로드 중 오류 발생: {str(e)}'}), 500


@app.route('/config')
def get_config():
    """현재 설정 정보 반환"""
    return jsonify({
        'use_mock': USE_MOCK,
        'project_id': PROJECT_ID if PROJECT_ID else 'Not configured',
        'processor_configured': bool(PROCESSOR_ID),
        'max_file_size_mb': app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024)
    })


@app.route('/health')
def health_check():
    """헬스 체크"""
    return jsonify({
        'status': 'healthy',
        'ocr_mode': 'mock' if USE_MOCK else 'document_ai'
    })


if __name__ == '__main__':
    print("\n" + "="*60)
    print("  PDF Drawing Dimension Extractor")
    print("="*60)
    print(f"\nConfiguration:")
    print(f"  - OCR Mode: {'Mock (Test)' if USE_MOCK else 'Google Document AI'}")
    if not USE_MOCK:
        print(f"  - GCP Project: {PROJECT_ID}")
        print(f"  - Processor Location: {LOCATION}")
    print(f"  - Max File Size: {app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024)}MB")
    print(f"\nServer starting...")
    print(f"  http://localhost:5000\n")

    app.run(debug=True, host='0.0.0.0', port=5000)

"""
Google Cloud Document AI를 사용한 PDF OCR 처리 모듈
"""
import os
from typing import List, Dict, Optional
from google.cloud import documentai_v1 as documentai
from google.api_core.client_options import ClientOptions


class OCRProcessor:
    """Document AI를 사용하여 PDF를 처리하는 클래스"""

    def __init__(
        self,
        project_id: str,
        location: str = "us",
        processor_id: Optional[str] = None
    ):
        """
        Args:
            project_id: Google Cloud 프로젝트 ID
            location: Document AI 프로세서 위치 (기본값: us)
            processor_id: Document AI 프로세서 ID (없으면 기본 OCR 사용)
        """
        self.project_id = project_id
        self.location = location
        self.processor_id = processor_id

        # Document AI 클라이언트 초기화
        opts = ClientOptions(api_endpoint=f"{location}-documentai.googleapis.com")
        self.client = documentai.DocumentProcessorServiceClient(client_options=opts)

        # 프로세서 이름 설정
        if processor_id:
            self.processor_name = self.client.processor_path(
                project_id, location, processor_id
            )
        else:
            # 프로세서 ID가 없으면 나중에 설정해야 함
            self.processor_name = None

    def set_processor_id(self, processor_id: str):
        """프로세서 ID 설정"""
        self.processor_id = processor_id
        self.processor_name = self.client.processor_path(
            self.project_id, self.location, processor_id
        )

    def process_pdf(self, pdf_path: str) -> List[Dict]:
        """
        PDF 파일을 OCR 처리하여 텍스트와 위치 정보 추출

        Args:
            pdf_path: PDF 파일 경로

        Returns:
            OCR 결과 리스트, 각 항목은:
                - text: 인식된 텍스트
                - position: {x, y, width, height} bounding box
                - confidence: 신뢰도 (0-1)
        """
        if not self.processor_name:
            raise ValueError("Processor ID가 설정되지 않았습니다. set_processor_id()를 먼저 호출하세요.")

        # PDF 파일 읽기
        with open(pdf_path, "rb") as pdf_file:
            pdf_content = pdf_file.read()

        # Document AI 요청 생성
        raw_document = documentai.RawDocument(
            content=pdf_content,
            mime_type="application/pdf"
        )

        request = documentai.ProcessRequest(
            name=self.processor_name,
            raw_document=raw_document
        )

        # OCR 처리
        result = self.client.process_document(request=request)
        document = result.document

        # 결과 추출
        ocr_results = []

        # 페이지별 처리
        for page in document.pages:
            page_height = page.dimension.height
            page_width = page.dimension.width

            # 토큰(단어) 단위로 추출
            for token in page.tokens:
                # 텍스트 추출
                text = self._get_text_from_layout(token.layout, document.text)

                # Bounding box 추출
                vertices = token.layout.bounding_poly.normalized_vertices
                if vertices:
                    # 정규화된 좌표를 픽셀 좌표로 변환
                    x_coords = [v.x * page_width for v in vertices]
                    y_coords = [v.y * page_height for v in vertices]

                    x = min(x_coords)
                    y = min(y_coords)
                    width = max(x_coords) - x
                    height = max(y_coords) - y

                    position = {
                        'x': x,
                        'y': y,
                        'width': width,
                        'height': height,
                        'page': page.page_number
                    }
                else:
                    position = {}

                # 신뢰도
                confidence = token.layout.confidence if hasattr(token.layout, 'confidence') else 1.0

                ocr_results.append({
                    'text': text,
                    'position': position,
                    'confidence': confidence
                })

            # 블록 단위로도 추출 (더 큰 단위의 텍스트)
            for block in page.blocks:
                text = self._get_text_from_layout(block.layout, document.text)

                # 짧은 텍스트나 이미 처리된 것 제외
                if len(text.strip()) < 2:
                    continue

                vertices = block.layout.bounding_poly.normalized_vertices
                if vertices:
                    x_coords = [v.x * page_width for v in vertices]
                    y_coords = [v.y * page_height for v in vertices]

                    x = min(x_coords)
                    y = min(y_coords)
                    width = max(x_coords) - x
                    height = max(y_coords) - y

                    position = {
                        'x': x,
                        'y': y,
                        'width': width,
                        'height': height,
                        'page': page.page_number
                    }
                else:
                    position = {}

                confidence = block.layout.confidence if hasattr(block.layout, 'confidence') else 1.0

                # 중복 제거를 위해 블록은 별도로 표시
                ocr_results.append({
                    'text': text,
                    'position': position,
                    'confidence': confidence,
                    'type': 'block'
                })

        # 테이블 감지 (치수표가 있는 경우)
        tables = self._extract_tables(document)
        if tables:
            ocr_results.append({
                'text': '[TABLE_DETECTED]',
                'position': {},
                'confidence': 1.0,
                'tables': tables
            })

        return ocr_results

    def _get_text_from_layout(self, layout, full_text: str) -> str:
        """Layout 객체에서 텍스트 추출"""
        text = ""
        for segment in layout.text_anchor.text_segments:
            start_index = int(segment.start_index) if hasattr(segment, 'start_index') else 0
            end_index = int(segment.end_index)
            text += full_text[start_index:end_index]
        return text

    def _extract_tables(self, document) -> List[Dict]:
        """문서에서 테이블 추출"""
        tables = []

        for page in document.pages:
            if not hasattr(page, 'tables'):
                continue

            for table in page.tables:
                table_data = {
                    'rows': [],
                    'header_rows': table.header_rows if hasattr(table, 'header_rows') else []
                }

                # 행 추출
                for row in table.body_rows:
                    cells = []
                    for cell in row.cells:
                        cell_text = self._get_text_from_layout(cell.layout, document.text)
                        cells.append(cell_text.strip())
                    table_data['rows'].append(cells)

                tables.append(table_data)

        return tables

    def process_pdf_mock(self, pdf_path: str) -> List[Dict]:
        """
        Document AI 없이 테스트용 Mock 데이터 생성
        실제 Document AI를 사용할 수 없을 때 테스트용으로 사용
        """
        # Mock 데이터 - 실제 도면을 시뮬레이션
        mock_results = [
            # 넘버링과 치수
            {'text': '①', 'position': {'x': 100, 'y': 100, 'width': 20, 'height': 20}, 'confidence': 0.95},
            {'text': '100±0.1', 'position': {'x': 130, 'y': 100, 'width': 50, 'height': 15}, 'confidence': 0.98},

            {'text': '②', 'position': {'x': 100, 'y': 150, 'width': 20, 'height': 20}, 'confidence': 0.95},
            {'text': 'Ø50H7', 'position': {'x': 130, 'y': 150, 'width': 50, 'height': 15}, 'confidence': 0.97},

            {'text': '③', 'position': {'x': 100, 'y': 200, 'width': 20, 'height': 20}, 'confidence': 0.95},
            {'text': 'R10', 'position': {'x': 130, 'y': 200, 'width': 40, 'height': 15}, 'confidence': 0.99},

            {'text': '④', 'position': {'x': 100, 'y': 250, 'width': 20, 'height': 20}, 'confidence': 0.95},
            {'text': '45°±1°', 'position': {'x': 130, 'y': 250, 'width': 50, 'height': 15}, 'confidence': 0.96},

            {'text': '(5)', 'position': {'x': 100, 'y': 300, 'width': 25, 'height': 20}, 'confidence': 0.94},
            {'text': 'M8x1.25', 'position': {'x': 130, 'y': 300, 'width': 60, 'height': 15}, 'confidence': 0.98},

            {'text': '[6]', 'position': {'x': 100, 'y': 350, 'width': 25, 'height': 20}, 'confidence': 0.93},
            {'text': '25+0.05/-0.02', 'position': {'x': 130, 'y': 350, 'width': 80, 'height': 15}, 'confidence': 0.97},

            # 일부 노이즈 (제목, 기타 텍스트)
            {'text': 'DRAWING NO.', 'position': {'x': 500, 'y': 50, 'width': 100, 'height': 20}, 'confidence': 0.99},
            {'text': 'SCALE 1:2', 'position': {'x': 500, 'y': 80, 'width': 80, 'height': 15}, 'confidence': 0.98},
        ]

        return mock_results

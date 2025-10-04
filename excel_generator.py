"""
엑셀 파일 생성 모듈
추출된 치수 데이터를 엑셀 파일로 변환합니다.
"""
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from typing import List, Dict
import os


class ExcelGenerator:
    """치수 데이터를 엑셀로 변환하는 클래스"""

    def __init__(self):
        # 엑셀 스타일 정의
        self.header_font = Font(bold=True, color="FFFFFF", size=11)
        self.header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        self.cell_alignment = Alignment(horizontal="center", vertical="center")
        self.border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

    def generate_excel(
        self,
        data: List[Dict],
        output_path: str,
        sheet_name: str = "치수 목록"
    ) -> str:
        """
        치수 데이터를 엑셀 파일로 생성

        Args:
            data: 치수 데이터 리스트 (dimension_extractor의 format_for_excel 출력)
            output_path: 출력 파일 경로
            sheet_name: 시트 이름

        Returns:
            생성된 파일 경로
        """
        if not data:
            # 빈 데이터인 경우 기본 템플릿 생성
            data = [{
                '번호': '',
                '넘버링': '',
                '치수': '',
                '공차': '',
                '끼워맞춤': '',
                '유형': '',
                '기호': '',
                '원문': '',
                '거리(px)': ''
            }]

        # DataFrame 생성
        df = pd.DataFrame(data)

        # 엑셀 파일로 저장
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name=sheet_name, index=False)

            # 워크북과 시트 가져오기
            workbook = writer.book
            worksheet = writer.sheets[sheet_name]

            # 헤더 스타일 적용
            for cell in worksheet[1]:
                cell.font = self.header_font
                cell.fill = self.header_fill
                cell.alignment = self.cell_alignment
                cell.border = self.border

            # 데이터 셀 스타일 적용
            for row in worksheet.iter_rows(min_row=2, max_row=worksheet.max_row):
                for cell in row:
                    cell.alignment = self.cell_alignment
                    cell.border = self.border

            # 열 너비 자동 조정
            column_widths = {
                'A': 8,   # 번호
                'B': 12,  # 넘버링
                'C': 12,  # 치수
                'D': 15,  # 공차
                'E': 12,  # 끼워맞춤
                'F': 10,  # 유형
                'G': 8,   # 기호
                'H': 25,  # 원문
                'I': 12,  # 거리
            }

            for col, width in column_widths.items():
                worksheet.column_dimensions[col].width = width

        return output_path

    def generate_excel_with_summary(
        self,
        data: List[Dict],
        output_path: str,
        original_filename: str = ""
    ) -> str:
        """
        요약 정보를 포함한 엑셀 파일 생성

        Args:
            data: 치수 데이터 리스트
            output_path: 출력 파일 경로
            original_filename: 원본 PDF 파일명

        Returns:
            생성된 파일 경로
        """
        # 기본 엑셀 생성
        self.generate_excel(data, output_path, sheet_name="치수 목록")

        # 워크북 다시 열기
        workbook = load_workbook(output_path)

        # 요약 시트 추가
        summary_sheet = workbook.create_sheet("요약", 0)

        # 요약 정보 작성
        summary_data = [
            ["도면 분석 결과 요약"],
            [],
            ["원본 파일", original_filename],
            ["총 치수 개수", len(data)],
            [],
            ["치수 유형별 분포"],
        ]

        # 유형별 개수 계산
        type_counts = {}
        for item in data:
            dim_type = item.get('유형', '기타')
            type_counts[dim_type] = type_counts.get(dim_type, 0) + 1

        for dim_type, count in sorted(type_counts.items()):
            summary_data.append([f"  - {dim_type}", count])

        summary_data.append([])
        summary_data.append(["공차 정보"])

        # 공차 있는 항목 개수
        tolerance_count = sum(1 for item in data if item.get('공차'))
        fit_count = sum(1 for item in data if item.get('끼워맞춤'))

        summary_data.append(["  - 공차 포함", tolerance_count])
        summary_data.append(["  - ISO 끼워맞춤 포함", fit_count])

        # 요약 시트에 데이터 쓰기
        for row_idx, row_data in enumerate(summary_data, start=1):
            for col_idx, value in enumerate(row_data, start=1):
                cell = summary_sheet.cell(row=row_idx, column=col_idx, value=value)

                # 제목 스타일
                if row_idx == 1:
                    cell.font = Font(bold=True, size=14)
                    cell.fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
                elif ":" not in str(value) and col_idx == 1 and value and not value.startswith("  -"):
                    cell.font = Font(bold=True)

        # 열 너비 조정
        summary_sheet.column_dimensions['A'].width = 30
        summary_sheet.column_dimensions['B'].width = 20

        # 저장
        workbook.save(output_path)

        return output_path

    def add_validation_sheet(
        self,
        output_path: str,
        ocr_results: List[Dict],
        matched_results: List[Dict]
    ):
        """
        검증용 시트 추가 - OCR 원본 데이터와 매칭 결과 비교

        Args:
            output_path: 엑셀 파일 경로
            ocr_results: 원본 OCR 결과
            matched_results: 매칭된 결과
        """
        workbook = load_workbook(output_path)

        # 검증 시트 추가
        validation_sheet = workbook.create_sheet("OCR 원본")

        # 헤더
        headers = ["텍스트", "X좌표", "Y좌표", "너비", "높이", "신뢰도", "매칭여부"]
        for col_idx, header in enumerate(headers, start=1):
            cell = validation_sheet.cell(row=1, column=col_idx, value=header)
            cell.font = self.header_font
            cell.fill = self.header_fill
            cell.alignment = self.cell_alignment
            cell.border = self.border

        # 매칭된 텍스트 목록 생성
        matched_texts = set()
        for result in matched_results:
            matched_texts.add(result.get('numbering_text', ''))
            if result.get('dimension'):
                matched_texts.add(result['dimension'].get('raw', ''))

        # 데이터 쓰기
        for row_idx, ocr_item in enumerate(ocr_results, start=2):
            pos = ocr_item.get('position', {})
            text = ocr_item.get('text', '')

            row_data = [
                text,
                round(pos.get('x', 0), 1),
                round(pos.get('y', 0), 1),
                round(pos.get('width', 0), 1),
                round(pos.get('height', 0), 1),
                round(ocr_item.get('confidence', 0), 2),
                "✓" if text in matched_texts else ""
            ]

            for col_idx, value in enumerate(row_data, start=1):
                cell = validation_sheet.cell(row=row_idx, column=col_idx, value=value)
                cell.alignment = self.cell_alignment
                cell.border = self.border

                # 매칭된 항목 강조
                if col_idx == 7 and value == "✓":
                    cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")

        # 열 너비 조정
        validation_sheet.column_dimensions['A'].width = 30
        for col in ['B', 'C', 'D', 'E', 'F']:
            validation_sheet.column_dimensions[col].width = 12
        validation_sheet.column_dimensions['G'].width = 10

        # 저장
        workbook.save(output_path)

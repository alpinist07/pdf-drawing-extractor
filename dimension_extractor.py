"""
치수 및 넘버링 추출 모듈
OCR 결과에서 도면의 넘버링과 치수를 매칭하여 추출합니다.
"""
import re
import math
from typing import List, Dict, Tuple, Optional


class DimensionExtractor:
    """도면에서 치수와 넘버링을 추출하는 클래스"""

    # 넘버링 패턴 정의
    NUMBERING_PATTERNS = {
        'circled': r'[①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳]',
        'parenthesis': r'\(\s*(\d+)\s*\)',
        'bracket': r'\[\s*(\d+)\s*\]|【\s*(\d+)\s*】',
        'plain': r'^(\d+)[.)]\s*',
    }

    # 치수 패턴 정의
    DIMENSION_PATTERNS = {
        'diameter_with_tolerance': r'[ØøΦφ⌀]\s*(\d+\.?\d*)\s*([±+][\d./±\-\s]+)?([A-Z][a-z]?\d{1,2})?',
        'bilateral_tolerance': r'(\d+\.?\d*)\s*[±]\s*(\d+\.?\d*)',
        'unilateral_tolerance': r'(\d+\.?\d*)\s*[+](\d+\.?\d*)\s*/\s*[-]?(\d+\.?\d*)',
        'fit_tolerance': r'(\d+\.?\d*)\s*([A-Z][a-z]?\d{1,2})',
        'radius': r'[Rr]\s*(\d+\.?\d*)',
        'angle': r'(\d+\.?\d*)\s*[°](?:\s*[±]\s*(\d+\.?\d*)\s*[°])?',
        'thread': r'M\s*(\d+\.?\d*)(?:\s*[xX×]\s*(\d+\.?\d*))?',
        'basic_dimension': r'\d+\.?\d*',
    }

    # 원형 숫자 매핑
    CIRCLED_NUMBERS = {
        '①': 1, '②': 2, '③': 3, '④': 4, '⑤': 5,
        '⑥': 6, '⑦': 7, '⑧': 8, '⑨': 9, '⑩': 10,
        '⑪': 11, '⑫': 12, '⑬': 13, '⑭': 14, '⑮': 15,
        '⑯': 16, '⑰': 17, '⑱': 18, '⑲': 19, '⑳': 20,
    }

    def __init__(self, search_radius: int = 100):
        """
        Args:
            search_radius: 넘버링 주변에서 치수를 찾을 검색 반경(픽셀)
        """
        self.search_radius = search_radius

    def extract_numbering(self, text: str) -> Optional[int]:
        """텍스트에서 넘버링 추출"""
        # 원형 숫자 체크
        if text in self.CIRCLED_NUMBERS:
            return self.CIRCLED_NUMBERS[text]

        # 괄호 패턴
        match = re.search(self.NUMBERING_PATTERNS['parenthesis'], text)
        if match:
            return int(match.group(1))

        # 대괄호 패턴
        match = re.search(self.NUMBERING_PATTERNS['bracket'], text)
        if match:
            return int(match.group(1) or match.group(2))

        # 평문 패턴 (줄 시작)
        match = re.match(self.NUMBERING_PATTERNS['plain'], text.strip())
        if match:
            return int(match.group(1))

        return None

    def extract_dimension(self, text: str) -> Optional[Dict]:
        """텍스트에서 치수 정보 추출"""
        text = text.strip()

        # 직경 + 공차
        match = re.search(self.DIMENSION_PATTERNS['diameter_with_tolerance'], text)
        if match:
            value, tolerance, fit = match.groups()
            return {
                'type': '직경',
                'value': float(value),
                'tolerance': tolerance.strip() if tolerance else None,
                'fit': fit.strip() if fit else None,
                'raw': text,
                'symbol': 'Ø'
            }

        # 반지름
        match = re.search(self.DIMENSION_PATTERNS['radius'], text)
        if match:
            return {
                'type': '반지름',
                'value': float(match.group(1)),
                'tolerance': None,
                'fit': None,
                'raw': text,
                'symbol': 'R'
            }

        # 각도
        match = re.search(self.DIMENSION_PATTERNS['angle'], text)
        if match:
            value = match.group(1)
            tolerance = match.group(2) if len(match.groups()) > 1 else None
            return {
                'type': '각도',
                'value': float(value),
                'tolerance': f"±{tolerance}°" if tolerance else None,
                'fit': None,
                'raw': text,
                'symbol': '°'
            }

        # 나사
        match = re.search(self.DIMENSION_PATTERNS['thread'], text)
        if match:
            diameter = match.group(1)
            pitch = match.group(2) if len(match.groups()) > 1 and match.group(2) else None
            return {
                'type': '나사',
                'value': float(diameter),
                'tolerance': f"피치 {pitch}" if pitch else None,
                'fit': None,
                'raw': text,
                'symbol': 'M'
            }

        # 단방향 공차
        match = re.search(self.DIMENSION_PATTERNS['unilateral_tolerance'], text)
        if match:
            value, plus, minus = match.groups()
            return {
                'type': '길이',
                'value': float(value),
                'tolerance': f"+{plus}/-{minus}",
                'fit': None,
                'raw': text,
                'symbol': None
            }

        # 양방향 공차
        match = re.search(self.DIMENSION_PATTERNS['bilateral_tolerance'], text)
        if match:
            value, tolerance = match.groups()
            return {
                'type': '길이',
                'value': float(value),
                'tolerance': f"±{tolerance}",
                'fit': None,
                'raw': text,
                'symbol': None
            }

        # ISO 끼워맞춤 공차
        match = re.search(self.DIMENSION_PATTERNS['fit_tolerance'], text)
        if match:
            value, fit = match.groups()
            return {
                'type': '길이',
                'value': float(value),
                'tolerance': None,
                'fit': fit,
                'raw': text,
                'symbol': None
            }

        # 기본 치수 (숫자만)
        match = re.search(self.DIMENSION_PATTERNS['basic_dimension'], text)
        if match and len(text) < 20:  # 너무 긴 텍스트는 제외
            try:
                value = float(match.group(0))
                # 너무 작거나 큰 값은 제외
                if 0.01 <= value <= 10000:
                    return {
                        'type': '길이',
                        'value': value,
                        'tolerance': None,
                        'fit': None,
                        'raw': text,
                        'symbol': None
                    }
            except ValueError:
                pass

        return None

    def calculate_distance(self, pos1: Dict, pos2: Dict) -> float:
        """두 위치 사이의 유클리드 거리 계산"""
        x1 = pos1.get('x', 0) + pos1.get('width', 0) / 2
        y1 = pos1.get('y', 0) + pos1.get('height', 0) / 2
        x2 = pos2.get('x', 0) + pos2.get('width', 0) / 2
        y2 = pos2.get('y', 0) + pos2.get('height', 0) / 2

        return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)

    def find_nearby_dimensions(
        self,
        numbering_pos: Dict,
        all_items: List[Dict]
    ) -> List[Tuple[Dict, float]]:
        """넘버링 주변의 치수를 찾아 거리순으로 반환"""
        nearby = []

        for item in all_items:
            if 'dimension' in item and item['dimension']:
                distance = self.calculate_distance(numbering_pos, item['position'])
                if distance <= self.search_radius:
                    nearby.append((item, distance))

        # 거리순 정렬
        nearby.sort(key=lambda x: x[1])
        return nearby

    def match_numbering_to_dimensions(
        self,
        ocr_results: List[Dict]
    ) -> List[Dict]:
        """
        OCR 결과에서 넘버링과 치수를 매칭

        Args:
            ocr_results: OCR 결과 리스트, 각 항목은 다음을 포함:
                - text: 인식된 텍스트
                - position: bounding box 정보 {x, y, width, height}
                - confidence: 신뢰도

        Returns:
            매칭된 넘버링-치수 리스트
        """
        # 1단계: 모든 항목 분류
        processed_items = []
        for item in ocr_results:
            text = item.get('text', '')

            # 넘버링 추출 시도
            number = self.extract_numbering(text)

            # 치수 추출 시도
            dimension = self.extract_dimension(text)

            processed_items.append({
                'text': text,
                'number': number,
                'dimension': dimension,
                'position': item.get('position', {}),
                'confidence': item.get('confidence', 0)
            })

        # 2단계: 넘버링이 있는 항목 찾기
        numbered_items = [item for item in processed_items if item['number'] is not None]

        # 3단계: 각 넘버링에 대해 가장 가까운 치수 찾기
        results = []
        for num_item in numbered_items:
            nearby_dims = self.find_nearby_dimensions(
                num_item['position'],
                processed_items
            )

            # 가장 가까운 치수 선택
            matched_dim = None
            matched_distance = None

            if nearby_dims:
                matched_dim = nearby_dims[0][0]['dimension']
                matched_distance = nearby_dims[0][1]

            results.append({
                'number': num_item['number'],
                'numbering_text': num_item['text'],
                'dimension': matched_dim,
                'distance': matched_distance,
                'position': num_item['position'],
                'alternatives': [
                    {
                        'dimension': dim[0]['dimension'],
                        'distance': dim[1]
                    }
                    for dim in nearby_dims[1:4]  # 상위 3개 대안
                ]
            })

        # 번호순 정렬
        results.sort(key=lambda x: x['number'])
        return results

    def format_for_excel(self, matched_results: List[Dict]) -> List[Dict]:
        """매칭 결과를 엑셀 형식으로 변환"""
        excel_data = []

        for item in matched_results:
            dim = item.get('dimension')

            row = {
                '번호': item['number'],
                '넘버링': item['numbering_text'],
                '치수': dim['value'] if dim else '',
                '공차': dim['tolerance'] if dim and dim['tolerance'] else '',
                '끼워맞춤': dim['fit'] if dim and dim['fit'] else '',
                '유형': dim['type'] if dim else '',
                '기호': dim['symbol'] if dim and dim['symbol'] else '',
                '원문': dim['raw'] if dim else '',
                '거리(px)': round(item['distance'], 1) if item['distance'] else '',
            }

            excel_data.append(row)

        return excel_data

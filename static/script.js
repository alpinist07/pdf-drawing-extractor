// PDF 도면 치수 추출기 JavaScript

let currentDownloadUrl = '';

// DOM 요소
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const includeValidation = document.getElementById('includeValidation');
const progressSection = document.getElementById('progressSection');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');
const resultSection = document.getElementById('resultSection');
const errorSection = document.getElementById('errorSection');
const errorMessage = document.getElementById('errorMessage');
const downloadBtn = document.getElementById('downloadBtn');
const resetBtn = document.getElementById('resetBtn');
const errorResetBtn = document.getElementById('errorResetBtn');

// 이벤트 리스너
uploadArea.addEventListener('click', () => fileInput.click());
fileInput.addEventListener('change', handleFileSelect);
downloadBtn.addEventListener('click', downloadFile);
resetBtn.addEventListener('click', resetApp);
errorResetBtn.addEventListener('click', resetApp);

// 드래그 앤 드롭
uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('dragover');
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.classList.remove('dragover');
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea.classList.remove('dragover');

    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
});

// 파일 선택 핸들러
function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFile(file);
    }
}

// 파일 처리
function handleFile(file) {
    // PDF 파일 확인
    if (!file.name.toLowerCase().endsWith('.pdf')) {
        showError('PDF 파일만 업로드 가능합니다.');
        return;
    }

    // 파일 크기 확인 (50MB)
    if (file.size > 50 * 1024 * 1024) {
        showError('파일 크기가 너무 큽니다. 50MB 이하의 파일을 선택하세요.');
        return;
    }

    // 업로드 시작
    uploadFile(file);
}

// 파일 업로드
async function uploadFile(file) {
    // UI 상태 변경
    document.querySelector('.upload-section').style.display = 'none';
    resultSection.style.display = 'none';
    errorSection.style.display = 'none';
    progressSection.style.display = 'block';

    // FormData 생성
    const formData = new FormData();
    formData.append('file', file);
    formData.append('include_validation', includeValidation.checked ? 'true' : 'false');

    try {
        // 진행 상태 업데이트
        updateProgress(20, '파일 업로드 중...');

        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        updateProgress(50, 'OCR 처리 중...');

        const result = await response.json();

        if (response.ok && result.success) {
            updateProgress(80, '엑셀 파일 생성 중...');

            // 잠시 대기 (UI 효과)
            await new Promise(resolve => setTimeout(resolve, 500));

            updateProgress(100, '완료!');

            // 결과 표시
            setTimeout(() => {
                showResult(result.data);
            }, 500);
        } else {
            throw new Error(result.error || '알 수 없는 오류가 발생했습니다.');
        }
    } catch (error) {
        console.error('Error:', error);
        showError(error.message);
    }
}

// 진행 상태 업데이트
function updateProgress(percent, text) {
    progressFill.style.width = percent + '%';
    progressText.textContent = text;
}

// 결과 표시
function showResult(data) {
    progressSection.style.display = 'none';
    resultSection.style.display = 'block';

    // 요약 정보 업데이트
    document.getElementById('totalItems').textContent = data.summary.total;
    document.getElementById('toleranceItems').textContent = data.summary.with_tolerance;
    document.getElementById('fitItems').textContent = data.summary.with_fit;

    // 다운로드 URL 저장
    currentDownloadUrl = data.download_url;

    // 미리보기 테이블 생성
    const tbody = document.getElementById('previewBody');
    tbody.innerHTML = '';

    data.preview.forEach(row => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${row['번호'] || ''}</td>
            <td>${row['넘버링'] || ''}</td>
            <td>${row['치수'] || ''}</td>
            <td>${row['공차'] || ''}</td>
            <td>${row['끼워맞춤'] || ''}</td>
            <td>${row['유형'] || ''}</td>
            <td>${row['기호'] || ''}</td>
            <td>${row['원문'] || ''}</td>
        `;
        tbody.appendChild(tr);
    });

    // 미리보기가 비어있는 경우
    if (data.preview.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8">추출된 데이터가 없습니다.</td></tr>';
    }
}

// 에러 표시
function showError(message) {
    progressSection.style.display = 'none';
    resultSection.style.display = 'none';
    errorSection.style.display = 'block';
    errorMessage.textContent = message;
}

// 다운로드
function downloadFile() {
    if (currentDownloadUrl) {
        window.location.href = currentDownloadUrl;
    }
}

// 앱 리셋
function resetApp() {
    document.querySelector('.upload-section').style.display = 'block';
    progressSection.style.display = 'none';
    resultSection.style.display = 'none';
    errorSection.style.display = 'none';
    fileInput.value = '';
    currentDownloadUrl = '';
    progressFill.style.width = '0%';
}

// 페이지 로드 시 설정 확인
document.addEventListener('DOMContentLoaded', async () => {
    try {
        const response = await fetch('/config');
        const config = await response.json();

        console.log('App Configuration:', config);

        // Mock 모드인 경우 콘솔에 안내
        if (config.use_mock) {
            console.log('%c테스트 모드로 실행 중입니다.', 'color: orange; font-weight: bold;');
            console.log('실제 Document AI를 사용하려면 .env 파일을 설정하세요.');
        }
    } catch (error) {
        console.error('Failed to load config:', error);
    }
});

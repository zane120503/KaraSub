# Script tạo virtual environment riêng cho Google Cloud Vision
# Giải quyết xung đột protobuf với paddlepaddle-gpu

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Setup Google Cloud Vision Environment" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Kiểm tra Python
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Python không được tìm thấy!" -ForegroundColor Red
    exit 1
}
Write-Host "Python version: $pythonVersion" -ForegroundColor Green

# Tạo virtual environment
Write-Host ""
Write-Host "Đang tạo virtual environment..." -ForegroundColor Yellow
python -m venv venv_google_vision

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Không thể tạo virtual environment!" -ForegroundColor Red
    exit 1
}

# Activate và cài đặt packages
Write-Host "Đang kích hoạt virtual environment..." -ForegroundColor Yellow
& .\venv_google_vision\Scripts\Activate.ps1

Write-Host "Đang cài đặt packages..." -ForegroundColor Yellow
python -m pip install --upgrade pip

# Cài đặt Google Cloud Vision và dependencies
Write-Host "Cài đặt Google Cloud Vision..." -ForegroundColor Yellow
pip install "google-cloud-vision>=3.0.0" "google-auth>=2.0.0"

# Cài đặt các dependencies cần thiết cho KaraSub (không có paddlepaddle-gpu)
Write-Host "Cài đặt dependencies cho KaraSub..." -ForegroundColor Yellow
pip install "opencv-python>=4.6.0" "opencv-contrib-python>=4.6.0"
pip install "numpy>=1.23.0,<2.0.0"
pip install "Pillow>=10.0.0"
pip install "pyyaml>=6.0"
pip install "tqdm>=4.65.0"
pip install "click>=8.1.0"
pip install "scikit-image>=0.20.0"
pip install "scipy>=1.10.0"
pip install "pysrt>=1.1.2"
pip install "ffmpeg-python>=0.2.0"

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Hoàn thành!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Để sử dụng Google Cloud Vision:" -ForegroundColor Cyan
Write-Host "  1. Activate environment: .\venv_google_vision\Scripts\Activate.ps1" -ForegroundColor Yellow
Write-Host "  2. Cập nhật config.yaml: engine: 'google_vision'" -ForegroundColor Yellow
Write-Host "  3. Chạy: python main.py --input video.mp4 --output subtitle.ass" -ForegroundColor Yellow
Write-Host ""
Write-Host "Luu y: Environment nay KHONG co paddlepaddle-gpu!" -ForegroundColor Yellow
Write-Host "Chi dung khi engine = 'google_vision'" -ForegroundColor Yellow
Write-Host ""


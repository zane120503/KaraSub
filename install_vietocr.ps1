# Script cài đặt VietOCR cho KaraSub
# VietOCR là OCR engine chuyên biệt cho tiếng Việt, nhận diện dấu tốt nhất

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Cài đặt VietOCR cho KaraSub" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Kiểm tra Python
Write-Host "Kiểm tra Python..." -ForegroundColor Yellow
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "Lỗi: Python chưa được cài đặt!" -ForegroundColor Red
    exit 1
}

# Kiểm tra virtual environment
Write-Host ""
Write-Host "Kiểm tra virtual environment..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "Virtual environment đã tồn tại" -ForegroundColor Green
    Write-Host "Kích hoạt virtual environment..." -ForegroundColor Yellow
    .\venv\Scripts\Activate.ps1
} else {
    Write-Host "Tạo virtual environment..." -ForegroundColor Yellow
    python -m venv venv
    .\venv\Scripts\Activate.ps1
}

# Cài đặt VietOCR
Write-Host ""
Write-Host "Cài đặt VietOCR và dependencies..." -ForegroundColor Yellow
Write-Host "Lưu ý: Quá trình này có thể mất vài phút..." -ForegroundColor Yellow
Write-Host ""

# Cài đặt PyTorch (nếu chưa có)
Write-Host "Cài đặt PyTorch..." -ForegroundColor Yellow
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# Cài đặt VietOCR
Write-Host ""
Write-Host "Cài đặt VietOCR..." -ForegroundColor Yellow
pip install vietocr

# Kiểm tra cài đặt
Write-Host ""
Write-Host "Kiểm tra cài đặt..." -ForegroundColor Yellow
python -c "try:
    import vietocr
    print('✅ VietOCR đã được cài đặt thành công!')
except ImportError:
    print('❌ Lỗi: VietOCR chưa được cài đặt!')
    exit(1)
"

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "❌ Lỗi: VietOCR chưa được cài đặt thành công!" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "✅ Cài đặt hoàn tất!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Bước tiếp theo:" -ForegroundColor Yellow
Write-Host "1. Sửa file config.yaml:" -ForegroundColor White
Write-Host "   ocr:" -ForegroundColor Gray
Write-Host "     engine: `"vietocr`"" -ForegroundColor Gray
Write-Host "     lang: `"vi`"" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Chạy lại KaraSub:" -ForegroundColor White
Write-Host "   python main.py --input video.mp4 --output subtitle.ass --format ass" -ForegroundColor Gray
Write-Host ""
Write-Host "Xem thêm hướng dẫn tại: docs/VIETNAMESE_DIACRITICS.md" -ForegroundColor Cyan
Write-Host ""


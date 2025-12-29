# PowerShell script để fix lỗi PaddleOCR version conflict

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Fix PaddleOCR Version Conflict" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Kiểm tra version hiện tại
Write-Host "Đang kiểm tra version hiện tại..." -ForegroundColor Yellow
pip show paddleocr paddlepaddle 2>$null

Write-Host ""
Write-Host "Đang gỡ cài đặt PaddleOCR và PaddlePaddle..." -ForegroundColor Yellow
pip uninstall paddleocr paddlepaddle paddlepaddle-gpu -y

Write-Host ""
Write-Host "Đang kiểm tra version có sẵn của paddlepaddle-gpu..." -ForegroundColor Yellow
$available_versions = pip index versions paddlepaddle-gpu 2>&1 | Select-String -Pattern "\d+\.\d+\.\d+"
Write-Host "Các version có sẵn: $available_versions" -ForegroundColor Cyan

Write-Host ""
Write-Host "Đang cài đặt PyMuPDF từ wheel (tránh build)..." -ForegroundColor Yellow
pip install PyMuPDF --only-binary :all: 2>&1 | Out-Null

Write-Host ""
Write-Host "Đang cài đặt PaddleOCR 2.7.0 (không cài dependencies tự động)..." -ForegroundColor Yellow
pip install paddleocr==2.7.0 --no-deps

Write-Host ""
Write-Host "Đang cài đặt dependencies của PaddleOCR..." -ForegroundColor Yellow
pip install shapely scikit-image pyclipper lmdb visualdl rapidfuzz "opencv-python==4.6.0.66" "opencv-contrib-python==4.6.0.66" cython lxml premailer openpyxl attrdict python-docx fire pdf2docx imgaug "numpy<2.0,>=1.22"

Write-Host ""
Write-Host "Đang cài đặt PaddlePaddle-GPU..." -ForegroundColor Yellow
# Thử các version từ thấp đến cao
$versions = @("2.6.0", "2.6.1", "2.6.2")
$installed = $false

foreach ($version in $versions) {
    Write-Host "Thử cài paddlepaddle-gpu==$version..." -ForegroundColor Yellow
    pip install paddlepaddle-gpu==$version 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Đã cài paddlepaddle-gpu==$version" -ForegroundColor Green
        $installed = $true
        break
    }
}

if (-not $installed) {
    Write-Host "Không thể cài paddlepaddle-gpu, thử cài paddlepaddle (CPU)..." -ForegroundColor Yellow
    pip install paddlepaddle==2.5.2 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Đã cài paddlepaddle (CPU)" -ForegroundColor Green
    } else {
        Write-Host "⚠ Cảnh báo: Không thể cài PaddlePaddle. Có thể cần cài thủ công." -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "Lưu ý: PyMuPDF có thể không tương thích version nhưng là optional dependency." -ForegroundColor Yellow
Write-Host "PaddleOCR vẫn có thể hoạt động được." -ForegroundColor Yellow

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Hoàn thành!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Kiểm tra lại version:" -ForegroundColor Yellow
pip show paddleocr paddlepaddle

Write-Host ""
Write-Host "Bây giờ bạn có thể chạy lại GUI!" -ForegroundColor Green


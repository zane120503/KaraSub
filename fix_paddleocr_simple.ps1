# PowerShell script để fix lỗi PaddleOCR version conflict (phiên bản đơn giản)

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
Write-Host "Đang cài đặt PyMuPDF từ wheel (tránh build)..." -ForegroundColor Yellow
pip install PyMuPDF --only-binary :all:

Write-Host ""
Write-Host "Đang cài đặt PaddleOCR 2.7.0..." -ForegroundColor Yellow
pip install paddleocr==2.7.0 --no-deps

Write-Host ""
Write-Host "Đang cài đặt dependencies..." -ForegroundColor Yellow
pip install shapely scikit-image pyclipper lmdb visualdl rapidfuzz opencv-python==4.6.0.66 opencv-contrib-python==4.6.0.66 cython lxml premailer openpyxl attrdict python-docx fire pdf2docx imgaug

Write-Host ""
Write-Host "Đang fix numpy version..." -ForegroundColor Yellow
pip install "numpy<2.0,>=1.22" --force-reinstall

Write-Host ""
Write-Host "Đang cài đặt PaddlePaddle-GPU 2.6.0..." -ForegroundColor Yellow
pip install paddlepaddle-gpu==2.6.0

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Hoàn thành!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Kiểm tra lại version:" -ForegroundColor Yellow
pip show paddleocr paddlepaddle-gpu

Write-Host ""
Write-Host "Test PaddleOCR:" -ForegroundColor Yellow
python -c "from paddleocr import PaddleOCR; ocr = PaddleOCR(); print('✓ PaddleOCR initialized successfully!')"

Write-Host ""
Write-Host "Bây giờ bạn có thể chạy lại GUI!" -ForegroundColor Green


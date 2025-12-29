# PowerShell script để chạy KaraSub GUI

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "KaraSub GUI" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Kích hoạt virtual environment nếu có
if (Test-Path "venv\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..." -ForegroundColor Yellow
    & "venv\Scripts\Activate.ps1"
}

# Chạy GUI
python gui.py

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "ERROR: Không thể chạy GUI!" -ForegroundColor Red
    Read-Host "Nhấn Enter để thoát"
}


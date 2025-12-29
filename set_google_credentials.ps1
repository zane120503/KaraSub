# Script để set Google Cloud Vision credentials
# Sử dụng: .\set_google_credentials.ps1 "path\to\credentials.json"

param(
    [Parameter(Mandatory=$true)]
    [string]$CredentialsPath
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Setup Google Cloud Vision Credentials" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Kiểm tra file có tồn tại không
if (-not (Test-Path $CredentialsPath)) {
    Write-Host "ERROR: File credentials khong ton tai: $CredentialsPath" -ForegroundColor Red
    Write-Host ""
    Write-Host "Huong dan:" -ForegroundColor Yellow
    Write-Host "  1. Vao Google Cloud Console: https://console.cloud.google.com/" -ForegroundColor Yellow
    Write-Host "  2. Tao Service Account va download file JSON" -ForegroundColor Yellow
    Write-Host "  3. Chay lai script: .\set_google_credentials.ps1 `"duong_dan_toi_file.json`"" -ForegroundColor Yellow
    exit 1
}

# Convert đường dẫn tương đối thành tuyệt đối
$FullPath = (Resolve-Path $CredentialsPath).Path

# Set environment variable cho session hiện tại
$env:GOOGLE_APPLICATION_CREDENTIALS = $FullPath

Write-Host "Da set GOOGLE_APPLICATION_CREDENTIALS cho session hien tai" -ForegroundColor Green
Write-Host "Path: $FullPath" -ForegroundColor Green
Write-Host ""

# Hỏi có muốn set vĩnh viễn không
$setPermanent = Read-Host "Ban co muon set vinh vien cho user? (y/n)"
if ($setPermanent -eq "y" -or $setPermanent -eq "Y") {
    [System.Environment]::SetEnvironmentVariable('GOOGLE_APPLICATION_CREDENTIALS', $FullPath, 'User')
    Write-Host "Da set vinh vien cho user!" -ForegroundColor Green
    Write-Host "Luu y: Can restart terminal de ap dung" -ForegroundColor Yellow
} else {
    Write-Host "Chi set cho session hien tai" -ForegroundColor Yellow
    Write-Host "Luu y: Environment variable se mat khi dong terminal" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "De test:" -ForegroundColor Cyan
Write-Host "  .\venv_google_vision\Scripts\Activate.ps1" -ForegroundColor Yellow
Write-Host "  python main.py --input `"video test/karaoke bong hoa dep nhat.mp4`" --output `"output/test.ass`"" -ForegroundColor Yellow
Write-Host ""


# Script chạy KaraSub cho video "Bông hoa đẹp nhất"

$VideoPath = "video test\karaoke bong hoa dep nhat.mp4"
$OutputPath = "output\subtitle_bong_hoa_dep_nhat.ass"
$LyricsFile = "lyrics\lyrics_bong_hoa_dep_nhat.txt"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "KaraSub - Bông hoa đẹp nhất" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Video: $VideoPath" -ForegroundColor Yellow
Write-Host "Lyrics: $LyricsFile" -ForegroundColor Yellow
Write-Host "Output: $OutputPath" -ForegroundColor Yellow
Write-Host ""

# Kiểm tra file tồn tại
if (-not (Test-Path $VideoPath)) {
    Write-Host "ERROR: Video file không tồn tại: $VideoPath" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $LyricsFile)) {
    Write-Host "ERROR: Lyrics file không tồn tại: $LyricsFile" -ForegroundColor Red
    exit 1
}

# Tạo thư mục output nếu chưa có
$outputDir = Split-Path -Parent $OutputPath
if (-not (Test-Path $outputDir)) {
    New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
}

Write-Host "Đang chạy KaraSub..." -ForegroundColor Green
Write-Host ""

# Tạo thư mục output nếu chưa có
$logDir = "output"
if (-not (Test-Path $logDir)) {
    New-Item -ItemType Directory -Path $logDir -Force | Out-Null
}

# Chạy KaraSub với output trực tiếp và log
$logFile = Join-Path $logDir "karasub_log.txt"
Write-Host "Log file: $logFile" -ForegroundColor Gray
Write-Host ""

python -u main.py `
    --input "$VideoPath" `
    --output "$OutputPath" `
    --lyrics "$LyricsFile" `
    --format ass `
    --verbose *>&1 | Tee-Object -FilePath $logFile

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "✅ Hoàn thành!" -ForegroundColor Green
    Write-Host "File ASS đã được tạo tại: $OutputPath" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "❌ Có lỗi xảy ra!" -ForegroundColor Red
    Write-Host "========================================" -ForegroundColor Red
    exit 1
}


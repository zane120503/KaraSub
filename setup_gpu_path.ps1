# setup_gpu_path.ps1
# Script tự động set PATH cho CUDA/cuDNN khi chạy KaraSub với GPU
# Tự động phát hiện CUDA 11.8 hoặc 12.1

# Kiểm tra phiên bản CUDA
$cuda118 = Test-Path "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v11.8\bin"
$cuda121 = Test-Path "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin"

if ($cuda118 -and $cuda121) {
    # Cả hai đều có - ưu tiên CUDA 12.1 (phiên bản mới hơn)
    Write-Host "⚠️ Phát hiện cả CUDA 11.8 và 12.1. Sử dụng CUDA 12.1 (ưu tiên)." -ForegroundColor Yellow
    $env:Path = "C:\tools\cuda12-shim\bin;C:\tools\cudnn-8.9-cuda12\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin;$env:Path"
    Write-Host "✅ GPU PATH đã được set (CUDA 12.1)!" -ForegroundColor Green
} elseif ($cuda121) {
    # Chỉ có CUDA 12.1
    $env:Path = "C:\tools\cuda12-shim\bin;C:\tools\cudnn-8.9-cuda12\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin;$env:Path"
    Write-Host "✅ GPU PATH đã được set (CUDA 12.1)!" -ForegroundColor Green
} elseif ($cuda118) {
    # Chỉ có CUDA 11.8
    $env:Path = "C:\tools\cudnn-8.9-cuda11\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v11.8\bin;$env:Path"
    Write-Host "✅ GPU PATH đã được set (CUDA 11.8)!" -ForegroundColor Green
} else {
    Write-Host "⚠️ Không tìm thấy CUDA 11.8 hoặc 12.1!" -ForegroundColor Yellow
    Write-Host "Vui lòng kiểm tra lại cài đặt CUDA." -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "Kiểm tra DLLs:" -ForegroundColor Cyan
where.exe cudnn64_8.dll 2>$null
where.exe cublas64_12.dll 2>$null
where.exe cublas64_11.dll 2>$null


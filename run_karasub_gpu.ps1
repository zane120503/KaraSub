# run_karasub_gpu.ps1
# Script tự động chạy KaraSub với GPU

param(
    [Parameter(Mandatory=$true)]
    [string]$VideoPath,
    
    [Parameter(Mandatory=$false)]
    [string]$OutputPath = "output.ass",
    
    [Parameter(Mandatory=$false)]
    [ValidateSet("ass", "lrc", "both")]
    [string]$Format = "ass",
    
    [Parameter(Mandatory=$false)]
    [string]$LyricsFile = $null
)

# Set GPU PATH cho CUDA 12.1 (ưu tiên)
$cuda121 = Test-Path "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin"
$cuda118 = Test-Path "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v11.8\bin"
$cudnnDll = $null  # Khai báo biến để dùng sau
$cudnnPath = $null  # Khai báo biến để dùng sau

if ($cuda121) {
    # Sử dụng CUDA 12.1 (ưu tiên)
    $cuda121Path = "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1"
    $cuda121Bin = "$cuda121Path\bin"
    $cuda121Lib = "$cuda121Path\lib\x64"
    
    # Set CUDA_PATH để PaddlePaddle tìm đúng CUDA
    $env:CUDA_PATH = $cuda121Path
    $env:CUDA_PATH_V12_1 = $cuda121Path
    
    # Set PATH với CUDA 12.1 ở đầu (ưu tiên)
    $cudnnPath = "C:\tools\cudnn-8.9-cuda12\bin"
    $cudaShimPath = "C:\tools\cuda12-shim\bin"
    $cudnnDll = "$cudnnPath\cudnn64_8.dll"
    
    # Kiểm tra file cuDNN DLL cụ thể
    if (Test-Path $cudnnDll) {
        # Thứ tự quan trọng: CUDA bin phải có trước cuDNN để dependencies có sẵn
        # Shim -> CUDA bin -> cuDNN -> CUDA lib
        $env:Path = "$cudaShimPath;$cuda121Bin;$cudnnPath;$cuda121Lib;$env:Path"
        
        # Set biến môi trường cuDNN
        $env:CUDNN_HOME = "C:\tools\cudnn-8.9-cuda12"
        $env:CUDNN_PATH = $cudnnPath
        
        # Giải pháp dự phòng: Copy TẤT CẢ DLL từ cuDNN vào CUDA bin
        # (Một số phiên bản PaddlePaddle tìm cuDNN trong thư mục CUDA bin)
        # Error 126 thường do thiếu dependencies, copy tất cả DLL giúp đảm bảo đủ dependencies
        $cudnnInCudaBin = "$cuda121Bin\cudnn64_8.dll"
        if (-not (Test-Path $cudnnInCudaBin)) {
            try {
                # Copy tất cả DLL từ cuDNN bin vào CUDA bin
                $cudnnDlls = Get-ChildItem $cudnnPath -Filter "*.dll" -ErrorAction SilentlyContinue
                $copiedCount = 0
                foreach ($dll in $cudnnDlls) {
                    $destPath = Join-Path $cuda121Bin $dll.Name
                    if (-not (Test-Path $destPath)) {
                        Copy-Item $dll.FullName -Destination $destPath -Force -ErrorAction SilentlyContinue
                        if (Test-Path $destPath) {
                            $copiedCount++
                        }
                    }
                }
                if ($copiedCount -gt 0) {
                    Write-Host "   Đã copy $copiedCount DLL từ cuDNN vào CUDA bin (dự phòng)" -ForegroundColor Gray
                }
            } catch {
                Write-Host "   ⚠️ Không thể copy cuDNN DLL (có thể cần quyền admin)" -ForegroundColor Yellow
            }
        } else {
            Write-Host "   cuDNN DLL đã có trong CUDA bin" -ForegroundColor Gray
        }
        
        Write-Host "✅ Đã cấu hình CUDA 12.1 với cuDNN 8.9" -ForegroundColor Green
        Write-Host "   cuDNN DLL: $cudnnDll" -ForegroundColor Gray
    } else {
        $env:Path = "$cudaShimPath;$cuda121Bin;$cuda121Lib;$env:Path"
        Write-Host "⚠️ Đã cấu hình CUDA 12.1 (chưa tìm thấy cuDNN DLL)" -ForegroundColor Yellow
        Write-Host "   Đang tìm tại: $cudnnDll" -ForegroundColor Gray
    }
    
    Write-Host "CUDA_PATH: $env:CUDA_PATH" -ForegroundColor Cyan
    
    # Debug: Kiểm tra PATH có chứa cuDNN không
    if ($env:Path -match [regex]::Escape($cudnnPath)) {
        Write-Host "✅ cuDNN đã được thêm vào PATH" -ForegroundColor Green
    } else {
        Write-Host "⚠️ cuDNN chưa có trong PATH" -ForegroundColor Yellow
    }
} elseif ($cuda118) {
    # Fallback về CUDA 11.8 nếu không có CUDA 12.1
    $cuda118Path = "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v11.8"
    $cuda118Bin = "$cuda118Path\bin"
    
    $env:CUDA_PATH = $cuda118Path
    $cudnnPath = "C:\tools\cudnn-8.9-cuda11\bin"
    
    if (Test-Path $cudnnPath) {
        $env:Path = "$cudnnPath;$cuda118Bin;$env:Path"
    } else {
        $env:Path = "$cuda118Bin;$env:Path"
    }
    
    Write-Host "⚠️ Sử dụng CUDA 11.8 (không tìm thấy CUDA 12.1)" -ForegroundColor Yellow
} else {
    Write-Host "❌ Không tìm thấy CUDA 11.8 hoặc 12.1!" -ForegroundColor Red
    Write-Host "Vui lòng kiểm tra lại cài đặt CUDA." -ForegroundColor Yellow
    exit 1
}

# Kiểm tra file video
if (-not (Test-Path $VideoPath)) {
    Write-Host "❌ ERROR: Video file not found: $VideoPath" -ForegroundColor Red
    Write-Host "Please provide the full path to your video file." -ForegroundColor Yellow
    exit 1
}

Write-Host "Video file found: $VideoPath" -ForegroundColor Green

# Kích hoạt venv
$pythonPath = $null
if (Test-Path ".\.venv\Scripts\Activate.ps1") {
    .\.venv\Scripts\Activate.ps1
    $pythonPath = (Get-Command python -ErrorAction SilentlyContinue).Source
} elseif (Test-Path ".\venv\Scripts\Activate.ps1") {
    .\venv\Scripts\Activate.ps1
    $pythonPath = (Get-Command python -ErrorAction SilentlyContinue).Source
} else {
    $pythonPath = (Get-Command python -ErrorAction SilentlyContinue).Source
}

# Giải pháp bổ sung: Copy TẤT CẢ cuDNN DLL vào thư mục Python
# (Python có thể tìm DLL trong thư mục của nó thay vì PATH)
if ($pythonPath -and $cudnnPath -and (Test-Path $cudnnPath)) {
    $pythonDir = Split-Path $pythonPath -Parent
    $cudnnDlls = Get-ChildItem $cudnnPath -Filter "*.dll" -ErrorAction SilentlyContinue
    
    if ($cudnnDlls) {
        $copiedCount = 0
        foreach ($dll in $cudnnDlls) {
            $destPath = Join-Path $pythonDir $dll.Name
            if (-not (Test-Path $destPath)) {
                try {
                    Copy-Item $dll.FullName -Destination $destPath -Force -ErrorAction SilentlyContinue
                    if (Test-Path $destPath) {
                        $copiedCount++
                    }
                } catch {
                    # Bỏ qua lỗi nếu không copy được
                }
            }
        }
        if ($copiedCount -gt 0) {
            Write-Host "   Đã copy $copiedCount cuDNN DLL vào thư mục Python" -ForegroundColor Gray
        }
    }
}

# Chạy KaraSub
Write-Host ""
Write-Host "🚀 Đang chạy KaraSub với GPU..." -ForegroundColor Cyan
Write-Host ""

# Set UTF-8 encoding for Python
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# Ép PaddlePaddle và PaddleOCR chỉ dùng GPU NVIDIA (tránh dùng Intel GPU)
# CUDA_VISIBLE_DEVICES=0 nghĩa là chỉ GPU index 0 (thường là NVIDIA) được nhìn thấy
$env:CUDA_VISIBLE_DEVICES = "0"
Write-Host "CUDA_VISIBLE_DEVICES set to: $env:CUDA_VISIBLE_DEVICES (chỉ GPU NVIDIA sẽ được sử dụng)" -ForegroundColor Gray

$pythonArgs = @("main.py", "--input", $VideoPath, "--output", $OutputPath, "--format", $Format, "--gpu")
if ($LyricsFile) {
    $pythonArgs += "--lyrics"
    $pythonArgs += $LyricsFile
}
python @pythonArgs

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ Hoàn thành! File đã được lưu tại: $OutputPath" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "❌ Lỗi khi xử lý!" -ForegroundColor Red
    exit 1
}


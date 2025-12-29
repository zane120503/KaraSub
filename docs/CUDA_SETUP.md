# Hướng dẫn Setup CUDA và cuDNN cho KaraSub

## Yêu cầu

- **NVIDIA GPU** với CUDA Compute Capability 3.5+
- **Windows 10/11** (hướng dẫn này dành cho Windows)
- **Python 3.8+**
- **PaddlePaddle GPU** (sẽ cài qua `requirements.txt`)

## Tổng quan

KaraSub sử dụng **PaddleOCR** với GPU để tăng tốc xử lý. PaddleOCR hỗ trợ:
- **CUDA 11.8** (đã cài sẵn trên nhiều hệ thống)
- **CUDA 12.1** (phiên bản mới hơn, khuyến nghị)
- **cuDNN 8.x** tương ứng với phiên bản CUDA
- **DLL shim** (chỉ cần khi có xung đột phiên bản)

### Kiểm tra phiên bản CUDA hiện tại

```powershell
nvcc --version
```

**Nếu bạn thấy**:
- `release 11.8` → Bạn có CUDA 11.8 (có thể dùng luôn, không cần cài lại)
- `release 12.1` → Bạn có CUDA 12.1 (phiên bản mới nhất)
- Không có output → Chưa cài CUDA, cần cài đặt

**Khuyến nghị**:
- Nếu đã có CUDA 11.8 và hoạt động tốt → **Giữ nguyên**, không cần nâng cấp
- Nếu chưa có CUDA hoặc muốn phiên bản mới nhất → Cài CUDA 12.1

## Bước 1: Kiểm tra GPU

```powershell
# Kiểm tra GPU có hỗ trợ CUDA không
nvidia-smi
```

Kết quả mong đợi:
```
+-----------------------------------------------------------------------------+
| NVIDIA-SMI 5xx.xx       Driver Version: 5xx.xx       CUDA Version: 12.x    |
|-------------------------------+----------------------+----------------------+
| GPU  Name            TCC/WDDM | Bus-Id        Disp.A | Volatile Uncorr. ECC |
| Fan  Temp  Perf  Pwr:Usage/Cap|         Memory-Usage | GPU-Util  Compute M. |
|===============================+======================+======================|
|   0  NVIDIA GeForce ...  On   | 00000000:01:00.0 On |                  N/A |
...
```

Nếu không thấy output, GPU của bạn có thể không hỗ trợ CUDA hoặc driver chưa được cài.

## Bước 2: Cài đặt CUDA

### 2.0. Kiểm tra CUDA hiện tại

```powershell
nvcc --version
```

**Nếu bạn đã có CUDA 11.8 hoặc 12.1**:
- Bỏ qua bước cài đặt CUDA
- Chuyển sang [Bước 3: Cài đặt cuDNN](#bước-3-cài-đặt-cudnn-8x)

**Nếu chưa có CUDA hoặc muốn nâng cấp**:
- Tiếp tục các bước bên dưới

### 2.1. Chọn phiên bản CUDA

**CUDA 11.8** (nếu bạn muốn tương thích tốt với các thư viện cũ):
- Link: https://developer.nvidia.com/cuda-11-8-0-download-archive
- Tương thích tốt với PaddleOCR 2.7.x

**CUDA 12.1** (khuyến nghị, phiên bản mới hơn):
- Link: https://developer.nvidia.com/cuda-12-1-0-download-archive
- Hỗ trợ tốt hơn cho các thư viện mới

### 2.2. Tải CUDA Toolkit (cho CUDA 12.1)

1. Truy cập: https://developer.nvidia.com/cuda-12-1-0-download-archive
2. Chọn:
   - **OS**: Windows
   - **Architecture**: x86_64
   - **Version**: 12.1
   - **Installer Type**: exe (local)

3. Tải file cài đặt (khoảng 3GB)

### 2.3. Cài đặt CUDA

1. Chạy file installer đã tải
2. Chọn **Express Installation** (khuyến nghị)
3. Đợi quá trình cài đặt hoàn tất (có thể mất 10-15 phút)
4. **Không cần** cài Visual Studio Integration nếu không dùng

**Lưu ý**: Nếu bạn đã có CUDA 11.8 và muốn giữ nguyên, bỏ qua bước này.

### 2.4. Kiểm tra cài đặt

```powershell
# Kiểm tra CUDA đã được cài
nvcc --version
```

Kết quả mong đợi (CUDA 12.1):
```
nvcc: NVIDIA (R) Cuda compiler driver
Copyright (c) 2005-2023 NVIDIA Corporation
Built on ...
Cuda compilation tools, release 12.1, V12.1.xx
```

Hoặc (CUDA 11.8):
```
nvcc: NVIDIA (R) Cuda compiler driver
Copyright (c) 2005-2022 NVIDIA Corporation
Built on ...
Cuda compilation tools, release 11.8, V11.8.xx
```

```powershell
# Kiểm tra PATH (cho CUDA 12.1)
$env:Path -split ';' | Select-String "CUDA\\v12.1\\bin"

# Hoặc (cho CUDA 11.8)
$env:Path -split ';' | Select-String "CUDA\\v11.8\\bin"
```

Kết quả mong đợi (CUDA 12.1):
```
C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin
```

Hoặc (CUDA 11.8):
```
C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v11.8\bin
```

Nếu không thấy, thêm thủ công vào PATH:
```powershell
# Thêm vào PATH cho session hiện tại
$env:Path = "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin;$env:Path"

# Hoặc thêm vĩnh viễn (cần quyền Admin)
[Environment]::SetEnvironmentVariable("Path", $env:Path + ";C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin", "Machine")
```

## Bước 3: Cài đặt cuDNN 8.x

### 3.1. Xác định phiên bản cuDNN cần cài

**Nếu bạn có CUDA 11.8**:
- Cần **cuDNN 8.x for CUDA 11.x**
- Ví dụ: cuDNN 8.9.x for CUDA 11.x

**Nếu bạn có CUDA 12.1**:
- Cần **cuDNN 8.x for CUDA 12.x**
- Ví dụ: cuDNN 8.9.x for CUDA 12.x

### 3.2. Tải cuDNN

1. Truy cập: https://developer.nvidia.com/cudnn
2. Đăng nhập/Đăng ký tài khoản NVIDIA (miễn phí)
3. Chọn **Download cuDNN**
4. Chọn version tương thích với CUDA của bạn:
   - **cuDNN 8.9.x for CUDA 11.x** (nếu có CUDA 11.8)
   - **cuDNN 8.9.x for CUDA 12.x** (nếu có CUDA 12.1)
   - Hoặc **cuDNN 8.8.x** tương ứng

5. Tải file ZIP (khoảng 500MB-1GB)

### 3.3. Giải nén và cài đặt

1. Giải nén file ZIP đã tải
2. Bạn sẽ thấy các thư mục: `bin`, `include`, `lib`

3. Xác định đường dẫn CUDA của bạn:
   - **CUDA 11.8**: `C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v11.8\`
   - **CUDA 12.1**: `C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\`

4. Copy các file vào thư mục CUDA:

**Cho CUDA 12.1**:
```powershell
# Tạo thư mục cuDNN
New-Item -ItemType Directory -Force "C:\tools\cudnn-8.9-cuda12"

# Copy bin files (ví dụ giải nén vào D:\Downloads\cudnn-8.9.7.29_cuda12-windows-x86_64)
Copy-Item "D:\Downloads\cudnn-8.9.7.29_cuda12-windows-x86_64\bin\*" -Destination "C:\tools\cudnn-8.9-cuda12\bin\" -Recurse
Copy-Item "D:\Downloads\cudnn-8.9.7.29_cuda12-windows-x86_64\include\*" -Destination "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\include\" -Recurse
Copy-Item "D:\Downloads\cudnn-8.9.7.29_cuda12-windows-x86_64\lib\*" -Destination "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\lib\" -Recurse
```

**Cho CUDA 11.8**:
```powershell
# Tạo thư mục cuDNN
New-Item -ItemType Directory -Force "C:\tools\cudnn-8.9-cuda11"

# Copy bin files (ví dụ giải nén vào D:\Downloads\cudnn-8.9.7.29_cuda11-windows-x86_64)
Copy-Item "D:\Downloads\cudnn-8.9.7.29_cuda11-windows-x86_64\bin\*" -Destination "C:\tools\cudnn-8.9-cuda11\bin\" -Recurse
Copy-Item "D:\Downloads\cudnn-8.9.7.29_cuda11-windows-x86_64\include\*" -Destination "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v11.8\include\" -Recurse
Copy-Item "D:\Downloads\cudnn-8.9.7.29_cuda11-windows-x86_64\lib\*" -Destination "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v11.8\lib\" -Recurse
```

**Hoặc copy thủ công**:
- Copy tất cả file trong `bin\` → Thư mục cuDNN riêng (ví dụ: `C:\tools\cudnn-8.9-cuda11\bin\` hoặc `C:\tools\cudnn-8.9-cuda12\bin\`)
- Copy tất cả file trong `include\` → Thư mục CUDA tương ứng `include\`
- Copy tất cả file trong `lib\` → Thư mục CUDA tương ứng `lib\`

### 3.4. Kiểm tra cài đặt

**Cho CUDA 12.1**:
```powershell
# Kiểm tra file cuDNN
Test-Path "C:\tools\cudnn-8.9-cuda12\bin\cudnn64_8.dll"
```

**Cho CUDA 11.8**:
```powershell
# Kiểm tra file cuDNN
Test-Path "C:\tools\cudnn-8.9-cuda11\bin\cudnn64_8.dll"
```

Kết quả mong đợi: `True`

```powershell
# Kiểm tra PATH (cho CUDA 12.1)
$env:Path = "C:\tools\cudnn-8.9-cuda12\bin;$env:Path"
where.exe cudnn64_8.dll

# Hoặc (cho CUDA 11.8)
$env:Path = "C:\tools\cudnn-8.9-cuda11\bin;$env:Path"
where.exe cudnn64_8.dll
```

Kết quả mong đợi:
```
C:\tools\cudnn-8.9-cuda12\bin\cudnn64_8.dll  # (cho CUDA 12.1)
# hoặc
C:\tools\cudnn-8.9-cuda11\bin\cudnn64_8.dll  # (cho CUDA 11.8)
```

## Bước 4: Tạo DLL Shim (Nếu cần)

Một số phiên bản PaddleOCR có thể yêu cầu CUDA 11.x DLLs (`cublas64_118.dll`, `cublas64_11.dll`) mặc dù bạn đã cài CUDA 12.1. Trong trường hợp này, cần tạo DLL shim.

### 4.1. Kiểm tra xem có cần shim không

Chạy KaraSub và xem lỗi:
```powershell
python main.py --input video.mp4 --output test.ass
```

Nếu gặp lỗi:
```
RuntimeError: (PreconditionNotMet) The third-party dynamic library 
(cublas64_118.dll;cublas64_11.dll) that Paddle depends on is not configured correctly.
```

→ Cần tạo DLL shim

### 4.2. Tạo DLL shim

```powershell
# Tạo thư mục shim
New-Item -ItemType Directory -Force "C:\tools\cuda12-shim\bin"

# Copy CUDA 12.1 DLLs với tên CUDA 11.x
Copy-Item "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin\cublas64_12.dll" -Destination "C:\tools\cuda12-shim\bin\cublas64_118.dll"
Copy-Item "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin\cublas64_12.dll" -Destination "C:\tools\cuda12-shim\bin\cublas64_11.dll"
Copy-Item "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin\cublasLt64_12.dll" -Destination "C:\tools\cuda12-shim\bin\cublasLt64_118.dll"
Copy-Item "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin\cublasLt64_12.dll" -Destination "C:\tools\cuda12-shim\bin\cublasLt64_11.dll"
```

### 4.3. Kiểm tra shim

```powershell
Test-Path "C:\tools\cuda12-shim\bin\cublas64_118.dll"
Test-Path "C:\tools\cuda12-shim\bin\cublas64_11.dll"
```

Kết quả mong đợi: `True` cho cả hai

## Bước 5: Cấu hình PATH

### 5.1. Set PATH cho session hiện tại

Mỗi lần mở PowerShell mới, chạy:

**Cho CUDA 12.1**:
```powershell
$env:Path = "C:\tools\cuda12-shim\bin;C:\tools\cudnn-8.9-cuda12\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin;$env:Path"
```

**Cho CUDA 11.8**:
```powershell
$env:Path = "C:\tools\cudnn-8.9-cuda11\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v11.8\bin;$env:Path"
```

**Lưu ý**: 
- Thứ tự quan trọng: shim (nếu có) phải đứng đầu để được load trước
- CUDA 11.8 thường không cần shim vì PaddleOCR hỗ trợ trực tiếp

### 5.2. Set PATH vĩnh viễn (Tùy chọn)

**Cho CUDA 12.1**:
```powershell
# Cần quyền Admin
$currentPath = [Environment]::GetEnvironmentVariable("Path", "Machine")
$newPath = "C:\tools\cuda12-shim\bin;C:\tools\cudnn-8.9-cuda12\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin;" + $currentPath
[Environment]::SetEnvironmentVariable("Path", $newPath, "Machine")
```

**Cho CUDA 11.8**:
```powershell
# Cần quyền Admin
$currentPath = [Environment]::GetEnvironmentVariable("Path", "Machine")
$newPath = "C:\tools\cudnn-8.9-cuda11\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v11.8\bin;" + $currentPath
[Environment]::SetEnvironmentVariable("Path", $newPath, "Machine")
```

**Lưu ý**: Sau khi set vĩnh viễn, cần **restart PowerShell** hoặc **logout/login** để áp dụng.

### 5.3. Tạo script tự động (Khuyến nghị)

Script `setup_gpu_path.ps1` đã được tạo sẵn trong thư mục KaraSub. Script này tự động phát hiện phiên bản CUDA và set PATH phù hợp.

**Cách sử dụng**:
```powershell
.\setup_gpu_path.ps1
python main.py --input video.mp4 --output subtitle.ass
```

**Nếu muốn chỉnh sửa script** (ví dụ: bạn có đường dẫn cuDNN khác):

**Cho CUDA 12.1**:
```powershell
$env:Path = "C:\tools\cuda12-shim\bin;C:\tools\cudnn-8.9-cuda12\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin;$env:Path"
```

**Cho CUDA 11.8**:
```powershell
$env:Path = "C:\tools\cudnn-8.9-cuda11\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v11.8\bin;$env:Path"
```

## Bước 6: Kiểm tra cài đặt hoàn chỉnh

### 6.1. Kiểm tra DLLs

```powershell
# Set PATH
$env:Path = "C:\tools\cuda12-shim\bin;C:\tools\cudnn-8.9-cuda12\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin;$env:Path"

# Kiểm tra các DLL quan trọng
where.exe cudnn64_8.dll
where.exe cublas64_12.dll
where.exe cublas64_118.dll  # Nếu có shim
```

### 6.2. Kiểm tra PaddlePaddle nhận GPU

```powershell
# Kích hoạt venv
venv\Scripts\activate

# Kiểm tra PaddlePaddle
python -c "import paddle; print('CUDA compiled:', paddle.is_compiled_with_cuda()); paddle.device.set_device('gpu:0'); print('Device:', paddle.get_device())"
```

Kết quả mong đợi:
```
CUDA compiled: True
Device: gpu:0
```

### 6.3. Test KaraSub với GPU

```powershell
# Set PATH
$env:Path = "C:\tools\cuda12-shim\bin;C:\tools\cudnn-8.9-cuda12\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin;$env:Path"

# Chạy KaraSub
python main.py --input video.mp4 --output test.ass --gpu
```

Nếu không có lỗi DLL và xử lý nhanh hơn → **Thành công!**

## Troubleshooting

### Lỗi: "cudnn64_8.dll not found"

**Nguyên nhân**: cuDNN chưa được thêm vào PATH hoặc chưa cài đúng.

**Giải pháp**:
```powershell
# Kiểm tra file có tồn tại không
Test-Path "C:\tools\cudnn-8.9-cuda12\bin\cudnn64_8.dll"

# Nếu False, kiểm tra lại bước cài cuDNN
# Nếu True, set lại PATH
$env:Path = "C:\tools\cudnn-8.9-cuda12\bin;$env:Path"
```

### Lỗi: "cublas64_118.dll not found"

**Nguyên nhân**: PaddleOCR yêu cầu CUDA 11.x DLLs nhưng bạn chỉ có CUDA 12.1.

**Giải pháp**: Tạo DLL shim (xem Bước 4)

### Lỗi: "CUDA out of memory"

**Nguyên nhân**: GPU không đủ VRAM hoặc batch size quá lớn.

**Giải pháp**:
1. Giảm `batch_size` trong `config.yaml`:
   ```yaml
   performance:
     batch_size: 1  # Giảm từ 2, 4, ...
   ```
2. Xử lý video ngắn hơn (chia nhỏ video)
3. Tắt GPU, dùng CPU (chậm hơn):
   ```yaml
   ocr:
     use_gpu: false
   ```

### Lỗi: "PaddlePaddle không nhận GPU"

**Kiểm tra**:
```powershell
python -c "import paddle; print(paddle.is_compiled_with_cuda())"
```

Nếu `False`:
- PaddlePaddle chưa được cài với GPU support
- Cài lại: `pip uninstall paddlepaddle paddlepaddle-gpu; pip install paddlepaddle-gpu==2.6.2`

### Lỗi: "Multiple CUDA versions conflict"

**Nguyên nhân**: Có nhiều phiên bản CUDA được cài (11.x và 12.x).

**Giải pháp**:
1. Kiểm tra các phiên bản CUDA:
   ```powershell
   Get-ChildItem "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA" | Select-Object Name
   ```
2. Đảm bảo PATH chỉ chứa CUDA 12.1:
   ```powershell
   $env:Path = ($env:Path -split ';' | Where-Object {$_ -match 'CUDA\\v12\.1\\bin'}) -join ';'
   $env:Path = "C:\tools\cuda12-shim\bin;C:\tools\cudnn-8.9-cuda12\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin;$env:Path"
   ```

## Tóm tắt các đường dẫn quan trọng

Sau khi cài đặt, bạn nên có:

```
C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\
├── bin\          # CUDA binaries (nvcc, nvidia-smi, ...)
├── include\       # CUDA headers
└── lib\          # CUDA libraries

C:\tools\cudnn-8.9-cuda12\
└── bin\
    └── cudnn64_8.dll

C:\tools\cuda12-shim\  # (Nếu cần)
└── bin\
    ├── cublas64_118.dll
    ├── cublas64_11.dll
    ├── cublasLt64_118.dll
    └── cublasLt64_11.dll
```

## Script tự động hoàn chỉnh

Tạo file `run_karasub_gpu.ps1`:

```powershell
# run_karasub_gpu.ps1
param(
    [Parameter(Mandatory=$true)]
    [string]$VideoPath,
    
    [Parameter(Mandatory=$false)]
    [string]$OutputPath = "output.ass"
)

# Set GPU PATH
$env:Path = "C:\tools\cuda12-shim\bin;C:\tools\cudnn-8.9-cuda12\bin;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin;$env:Path"

# Kích hoạt venv
if (Test-Path ".\.venv\Scripts\Activate.ps1") {
    .\.venv\Scripts\Activate.ps1
}

# Chạy KaraSub
Write-Host "Đang chạy KaraSub với GPU..." -ForegroundColor Cyan
python main.py --input $VideoPath --output $OutputPath --gpu

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Hoàn thành! File đã được lưu tại: $OutputPath" -ForegroundColor Green
} else {
    Write-Host "❌ Lỗi khi xử lý!" -ForegroundColor Red
    exit 1
}
```

Sử dụng:
```powershell
.\run_karasub_gpu.ps1 -VideoPath "video.mp4" -OutputPath "subtitle.ass"
```

## Tài liệu tham khảo

- CUDA Toolkit: https://developer.nvidia.com/cuda-toolkit
- cuDNN: https://developer.nvidia.com/cudnn
- PaddlePaddle: https://www.paddlepaddle.org.cn/
- PaddleOCR: https://github.com/PaddlePaddle/PaddleOCR


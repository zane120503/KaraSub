# Giải Quyết Xung Đột Protobuf giữa PaddleOCR và Google Cloud Vision

## Vấn Đề

Khi cài đặt cả `paddlepaddle-gpu` và `google-cloud-vision`, bạn sẽ gặp xung đột dependency:

- **paddlepaddle-gpu 2.6.2** yêu cầu: `protobuf<=3.20.2,>=3.1.0` (trên Windows)
- **google-cloud-vision 3.x** yêu cầu: `protobuf>=4.0.0` (thường là 6.x)

Đây là xung đột không thể giải quyết trực tiếp vì hai yêu cầu mâu thuẫn nhau.

## Giải Pháp

### Giải Pháp 1: Sử Dụng Virtual Environment Riêng (Khuyến Nghị)

Tạo 2 virtual environment riêng biệt:

#### Environment 1: Cho PaddleOCR (mặc định)
```bash
# Tạo venv cho PaddleOCR
python -m venv venv_paddleocr
venv_paddleocr\Scripts\activate
pip install -r requirements.txt
# Không cài google-cloud-vision
```

#### Environment 2: Cho Google Cloud Vision
```bash
# Tạo venv riêng cho Google Vision
python -m venv venv_google_vision
venv_google_vision\Scripts\activate
pip install google-cloud-vision>=3.0.0 google-auth>=2.0.0
pip install opencv-python numpy Pillow pyyaml tqdm
# KHÔNG cài paddlepaddle-gpu
```

**Sử dụng:**
- Dùng `venv_paddleocr` khi chạy với engine `paddleocr`
- Dùng `venv_google_vision` khi chạy với engine `google_vision`

### Giải Pháp 2: Sử Dụng PaddleOCR CPU (Thử Nghiệm)

Thay `paddlepaddle-gpu` bằng `paddlepaddle` (CPU version) có thể có yêu cầu protobuf khác:

```bash
pip uninstall paddlepaddle-gpu
pip install paddlepaddle  # CPU version
pip install google-cloud-vision>=3.0.0
```

**Lưu ý:** CPU version chậm hơn nhiều so với GPU version.

### Giải Pháp 3: Downgrade Google Cloud Vision (Không Khuyến Nghị)

Thử dùng version cũ hơn của google-cloud-vision:

```bash
pip install google-cloud-vision==2.7.0  # Version cũ hơn, có thể tương thích protobuf 3.20.2
```

**Lưu ý:** Version cũ có thể thiếu tính năng mới và có lỗ hổng bảo mật.

### Giải Pháp 4: Sử Dụng Docker (Nâng Cao)

Tạo 2 Docker containers riêng biệt cho mỗi engine:

```dockerfile
# Dockerfile.paddleocr
FROM python:3.10
RUN pip install paddlepaddle-gpu paddleocr opencv-python
# protobuf sẽ là 3.20.2

# Dockerfile.google_vision
FROM python:3.10
RUN pip install google-cloud-vision google-auth opencv-python
# protobuf sẽ là 6.x
```

## Khuyến Nghị

**Giải pháp tốt nhất:** Sử dụng **Giải Pháp 1** (Virtual Environment riêng) vì:
- ✅ Không ảnh hưởng đến PaddleOCR hiện tại
- ✅ Có thể sử dụng cả hai engine tùy nhu cầu
- ✅ Dễ quản lý và maintain
- ✅ Tránh xung đột dependency

## Script Helper

Tạo file `setup_google_vision_env.ps1`:

```powershell
# Tạo virtual environment riêng cho Google Vision
python -m venv venv_google_vision
.\venv_google_vision\Scripts\activate
pip install --upgrade pip
pip install google-cloud-vision>=3.0.0 google-auth>=2.0.0
pip install opencv-python numpy Pillow pyyaml tqdm scikit-image scipy pysrt ffmpeg-python
Write-Host "Google Vision environment đã được tạo!"
Write-Host "Để sử dụng: .\venv_google_vision\Scripts\activate"
```

## Workaround Tạm Thời (Không Khuyến Nghị)

Nếu bạn **bắt buộc** phải dùng cả hai trong cùng environment:

1. Cài đặt protobuf 3.20.2 (cho PaddleOCR):
```bash
pip install protobuf==3.20.2
```

2. Cài đặt google-cloud-vision:
```bash
pip install google-cloud-vision --no-deps
pip install google-api-core google-auth --no-deps
```

3. **Rủi ro:** Google Cloud Vision có thể không hoạt động đúng hoặc gặp lỗi runtime.

## Kết Luận

Xung đột này là **không thể tránh khỏi** do yêu cầu khác nhau của hai thư viện. Giải pháp tốt nhất là sử dụng virtual environment riêng cho mỗi engine OCR.


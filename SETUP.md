# Hướng dẫn Setup KaraSub

## Yêu cầu hệ thống

- Python 3.8+
- CUDA 12.1+ (cho GPU)
- cuDNN 8.x (cho GPU)
- NVIDIA GPU (khuyến nghị)

## Cài đặt

### 1. Tạo virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 2. Cài đặt dependencies

```bash
pip install -r requirements.txt
```

### 3. Setup CUDA và cuDNN (cho GPU)

Xem hướng dẫn chi tiết trong `D:\videocr-PaddleOCR\HUONG_DAN_SU_DUNG.md`

Tóm tắt:
- Cài CUDA 12.1
- Cài cuDNN 8.9 cho CUDA 12.x
- Tạo DLL shim (cublas64_118.dll, cublas64_11.dll)
- Set PATH

### 4. Cấu hình

Chỉnh sửa `config.yaml` theo nhu cầu:

```yaml
video:
  target_fps: 30  # FPS mục tiêu (25-30 khuyến nghị)
  text_region_method: "auto"  # auto, fixed, bottom, ocr

ocr:
  lang: "ch"  # Ngôn ngữ
  use_gpu: true
```

## Sử dụng

```bash
python main.py --input video.mp4 --output subtitle.ass
```

## Pipeline xử lý

1. **Frame Extraction**: Extract frames với FPS cao (25-30 FPS)
2. **Text Region Detection**: Tự động phát hiện vùng chữ
   - `auto`: Tự động (heuristics hoặc OCR)
   - `fixed`: Vùng cố định từ config
   - `bottom`: Phần dưới 30% (karaoke VN)
   - `ocr`: Dùng OCR detection (chữ di chuyển)
3. **OCR**: Nhận diện text từ frames đã crop
4. **Color Tracking**: Theo dõi thay đổi màu chữ
5. **Timestamp Detection**: Xác định timestamp cho từng chữ
6. **ASS Generation**: Tạo file .ass với karaoke highlight

## Troubleshooting

### Lỗi GPU/DLL
→ Xem `D:\videocr-PaddleOCR\HUONG_DAN_SU_DUNG.md`

### Text region không chính xác
→ Thử các method khác trong config:
- `bottom`: Cho karaoke VN (chữ cố định ở dưới)
- `ocr`: Cho chữ di chuyển
- `fixed`: Chỉ định vùng cụ thể

### FPS quá thấp
→ Tăng `target_fps` trong config (25-30)


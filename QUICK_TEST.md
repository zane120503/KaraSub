# Hướng Dẫn Test Nhanh

## Vấn Đề Hiện Tại

PaddleOCR gặp lỗi GPU (CUDNN không tìm thấy). Đã thêm tự động fallback về CPU.

## Giải Pháp

### Cách 1: Tắt GPU trong config (KHUYẾN NGHỊ)

Đã tắt GPU trong `config.yaml`:
```yaml
ocr:
  use_gpu: false  # Tạm thời tắt GPU
```

Bây giờ bạn có thể chạy lại GUI hoặc test script.

### Cách 2: Sửa CUDNN (Nếu muốn dùng GPU)

1. Tìm file `cudnn64_8.dll` trong thư mục CUDNN
2. Thêm vào PATH:
   ```powershell
   $env:PATH += ";C:\Program Files\NVIDIA\CUDNN\v9.15\bin\13.0"
   ```
3. Hoặc copy vào thư mục PaddlePaddle

### Cách 3: Chạy Test Script

```bash
python test_ocr_debug.py
```

Nhập đường dẫn video khi được hỏi.

## Kết Quả Mong Đợi

- OCR sẽ chạy với CPU (chậm hơn nhưng ổn định)
- File `raw_log.json` sẽ có dữ liệu nếu video có text
- Log sẽ hiển thị chi tiết về số frames được xử lý


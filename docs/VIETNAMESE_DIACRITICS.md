# Hướng dẫn nhận diện dấu tiếng Việt

## Vấn đề

File ASS và LRC xuất ra không có dấu tiếng Việt. Đây là vấn đề phổ biến khi sử dụng OCR để nhận diện text từ video.

## Nguyên nhân

1. **PaddleOCR model không hỗ trợ tốt dấu tiếng Việt**: 
   - PaddleOCR không có model "vietnamese" trực tiếp
   - Model "ch" (Chinese) không nhận diện tốt dấu tiếng Việt
   - Model "latin" có thể tốt hơn nhưng vẫn không hoàn hảo

2. **Chất lượng video**: 
   - Video chất lượng thấp có thể làm OCR khó nhận diện dấu
   - Font chữ trong video không rõ ràng
   - Độ phân giải thấp

3. **Model OCR không phù hợp**: 
   - Cần model chuyên biệt cho tiếng Việt

## Giải pháp

### Giải pháp 1: Sử dụng VietOCR (KHUYẾN NGHỊ)

VietOCR là OCR engine chuyên biệt cho tiếng Việt, nhận diện dấu tốt nhất.

#### Cài đặt VietOCR

```bash
# Cài đặt VietOCR và dependencies
pip install vietocr torch torchvision

# Nếu dùng GPU (khuyến nghị)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

#### Cấu hình để dùng VietOCR

Sửa file `config.yaml`:

```yaml
ocr:
  engine: "vietocr"  # Đổi từ "paddleocr" sang "vietocr"
  lang: "vi"
  use_gpu: true  # Khuyến nghị dùng GPU để tăng tốc
```

#### Chạy lại

```bash
python main.py --input video.mp4 --output subtitle.ass --format ass
```

### Giải pháp 2: Sử dụng PaddleOCR với model "latin"

Model "latin" có thể tốt hơn model "ch" cho tiếng Việt (đã được cập nhật trong code).

#### Cấu hình

File `config.yaml`:

```yaml
ocr:
  engine: "paddleocr"
  lang: "vi"  # Sẽ tự động dùng model "latin"
  use_gpu: true
```

### Giải pháp 3: Post-processing với dictionary (NÂNG CAO)

Có thể cải thiện kết quả bằng cách sử dụng dictionary để khôi phục dấu, nhưng phương pháp này phức tạp và không chính xác 100%.

## So sánh các giải pháp

| Giải pháp | Độ chính xác dấu | Tốc độ | Độ khó |
|-----------|------------------|--------|--------|
| VietOCR   | ⭐⭐⭐⭐⭐ (Tốt nhất) | Trung bình | Dễ |
| PaddleOCR (latin) | ⭐⭐⭐ (Trung bình) | Nhanh | Dễ |
| PaddleOCR (ch) | ⭐ (Kém) | Nhanh | Dễ |
| Dictionary post-processing | ⭐⭐⭐⭐ | Nhanh | Khó |

## Khuyến nghị

1. **Sử dụng VietOCR** nếu muốn kết quả tốt nhất cho tiếng Việt
2. **Sử dụng PaddleOCR với model "latin"** nếu không thể cài VietOCR
3. **Kiểm tra chất lượng video** - video chất lượng cao sẽ cho kết quả tốt hơn

## Lưu ý

- File ASS và LRC đã được lưu với encoding UTF-8, không phải vấn đề encoding
- Vấn đề thực sự là OCR model không nhận diện được dấu từ video
- Cần model tốt hơn cho tiếng Việt (VietOCR là lựa chọn tốt nhất)

## Troubleshooting

### VietOCR không hoạt động

1. Kiểm tra cài đặt:
```bash
python -c "import vietocr; print('VietOCR installed')"
```

2. Kiểm tra GPU (nếu dùng GPU):
```bash
python -c "import torch; print(torch.cuda.is_available())"
```

3. Kiểm tra log để xem lỗi chi tiết

### PaddleOCR vẫn không nhận diện dấu

1. Thử model "latin" (đã được cập nhật trong code)
2. Kiểm tra chất lượng video - video chất lượng cao sẽ cho kết quả tốt hơn
3. Xem xét sử dụng VietOCR thay vì PaddleOCR

## Tham khảo

- [VietOCR GitHub](https://github.com/pbcquoc/vietocr)
- [PaddleOCR Documentation](https://github.com/PaddlePaddle/PaddleOCR)


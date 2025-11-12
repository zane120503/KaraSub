# Hướng dẫn OCR cho tiếng Việt

## So sánh OCR Engines

| OCR Engine | Độ chính xác | Tốc độ | GPU Support | Ghi chú |
|------------|--------------|--------|-------------|---------|
| **PaddleOCR** (khuyến nghị) | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ✅ | Có model tiếng Việt sẵn, dễ dùng |
| **VietOCR** | ⭐⭐⭐⭐ | ⭐⭐⭐ | ✅ | Chuyên cho tiếng Việt, có thể training |
| **Tesseract** | ⭐⭐⭐ | ⭐⭐⭐⭐ | ❌ | Không khuyến nghị cho karaoke |

## Cấu hình PaddleOCR cho tiếng Việt

### 1. Cấu hình cơ bản

```yaml
ocr:
  engine: "paddleocr"
  lang: "vi"  # hoặc "vietnamese"
  use_gpu: true
  conf_threshold: 50
```

### 2. Tối ưu cho karaoke

```yaml
ocr:
  engine: "paddleocr"
  lang: "vi"
  use_gpu: true
  conf_threshold: 60  # Tăng lên để lọc text kém chất lượng
  normalize_vietnamese: true
  remove_extra_spaces: true
  fix_common_errors: true
```

### 3. Sử dụng model tùy chỉnh

```yaml
ocr:
  engine: "paddleocr"
  lang: "vi"
  det_model_dir: "path/to/det/model"
  rec_model_dir: "path/to/rec/model"
```

## Cấu hình VietOCR (Optional)

### 1. Cài đặt

```bash
pip install vietocr
```

### 2. Cấu hình

```yaml
ocr:
  engine: "vietocr"
  lang: "vi"
  use_gpu: true
```

**Lưu ý**: VietOCR cần text detection trước (có thể dùng PaddleOCR detection + VietOCR recognition)

## Text Post-processing

Hệ thống tự động xử lý text sau OCR:

1. **Normalize Vietnamese**: Chuẩn hóa ký tự tiếng Việt (dấu, encoding)
2. **Remove Extra Spaces**: Xóa khoảng trắng thừa
3. **Fix Common Errors**: Sửa lỗi OCR phổ biến

## Tips để cải thiện độ chính xác

1. **Crop vùng chữ**: Dùng `text_region_method: "bottom"` cho karaoke VN
2. **Tăng FPS**: `target_fps: 30` để có nhiều frame hơn
3. **Tăng confidence**: `conf_threshold: 60-70` để lọc text kém
4. **Pre-process frame**: Có thể thêm contrast/brightness adjustment

## Troubleshooting

### Text tiếng Việt bị sai dấu
→ Bật `normalize_vietnamese: true` trong config

### OCR quá chậm
→ Dùng GPU: `use_gpu: true`
→ Giảm `target_fps` xuống 25
→ Crop vùng chữ thay vì xử lý toàn frame

### Độ chính xác thấp
→ Tăng `conf_threshold`
→ Kiểm tra chất lượng video (resolution, contrast)
→ Thử model khác hoặc fine-tune


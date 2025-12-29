# Hướng dẫn Xử lý Lỗi Chính Tả PaddleOCR cho Tiếng Việt

## Vấn đề

PaddleOCR không hỗ trợ tốt tiếng Việt, dẫn đến nhiều lỗi chính tả:
- **Thiếu dấu**: "anh nho ra" → "anh nhớ ra"
- **Sai dấu**: "nho" → "nhớ", "nho" → "nhỡ"
- **Nhầm ký tự**: "d" → "đ", "o" → "0"
- **Nhầm từ**: "nho" → "nhớ", "nho" → "nhỏ"

## Các Giải pháp

### Giải pháp 1: Sử dụng File Lyrics (KHUYẾN NGHỊ) ⭐⭐⭐⭐⭐

**Độ chính xác:** ⭐⭐⭐⭐⭐ (Tốt nhất)  
**Độ khó:** ⭐ (Dễ)  
**Tốc độ:** ⭐⭐⭐⭐ (Nhanh)

#### Cách hoạt động:

1. **Chuẩn bị file lyrics đúng** (có dấu đầy đủ)
2. **So sánh** text từ OCR với lyrics
3. **Thay thế** text OCR bằng text từ lyrics nếu similarity cao

#### Cách sử dụng:

**Bước 1: Tạo file lyrics**

Tạo file `.txt` trong thư mục `lyrics/`:

```txt
Anh nhớ ra những ngày xưa
Khi em còn ở bên anh
Những kỷ niệm đẹp đẽ
```

**Bước 2: Chạy với file lyrics**

```bash
python main.py --input video.mp4 --output subtitle.ass --lyrics "lyrics/anh nho ra.txt"
```

Hoặc cấu hình trong `config.yaml`:

```yaml
lyrics_correction:
  enabled: true
  lyrics_file: "lyrics/anh nho ra.txt"
  similarity_threshold: 0.7  # 70% giống nhau
  context_window: 5
```

#### Ưu điểm:

✅ **Chính xác nhất** - Dựa trên lyrics đúng  
✅ **Dễ sử dụng** - Chỉ cần file lyrics  
✅ **Nhanh** - So sánh đơn giản  
✅ **Tự động** - Không cần can thiệp thủ công  

#### Nhược điểm:

❌ **Cần file lyrics** - Phải có sẵn lyrics đúng  
❌ **Phụ thuộc vào lyrics** - Nếu lyrics sai thì kết quả sai  

#### Ví dụ:

```
OCR: "anh nho ra nhung ngay xua"
Lyrics: "Anh nhớ ra những ngày xưa"
→ Kết quả: "Anh nhớ ra những ngày xưa" ✅
```

---

### Giải pháp 2: Sử dụng VietOCR ⭐⭐⭐⭐

**Độ chính xác:** ⭐⭐⭐⭐ (Tốt)  
**Độ khó:** ⭐⭐ (Trung bình)  
**Tốc độ:** ⭐⭐⭐ (Trung bình)

#### Cách hoạt động:

VietOCR là OCR engine chuyên biệt cho tiếng Việt, nhận diện dấu tốt hơn PaddleOCR.

#### Cách sử dụng:

**Bước 1: Cài đặt VietOCR**

```bash
pip install vietocr torch torchvision
```

**Bước 2: Cấu hình**

Sửa `config.yaml`:

```yaml
ocr:
  engine: "vietocr"  # Đổi từ "paddleocr" sang "vietocr"
  lang: "vi"
  use_gpu: true  # Khuyến nghị dùng GPU
```

**Bước 3: Chạy**

```bash
python main.py --input video.mp4 --output subtitle.ass
```

#### Ưu điểm:

✅ **Nhận diện dấu tốt** - Chuyên biệt cho tiếng Việt  
✅ **Không cần file lyrics** - Tự động nhận diện  
✅ **Tích hợp sẵn** - Đã có trong code  

#### Nhược điểm:

❌ **Chậm hơn PaddleOCR** - Cần thời gian xử lý  
❌ **Cần GPU** - Chạy chậm trên CPU  
❌ **Vẫn có lỗi** - Không hoàn hảo 100%  

---

### Giải pháp 3: Post-processing với Dictionary ⭐⭐⭐

**Độ chính xác:** ⭐⭐⭐ (Trung bình)  
**Độ khó:** ⭐⭐⭐ (Khó)  
**Tốc độ:** ⭐⭐⭐⭐ (Nhanh)

#### Cách hoạt động:

Sử dụng dictionary tiếng Việt để sửa lỗi phổ biến.

#### Cách triển khai:

Có thể mở rộng `_fix_common_errors()` trong `ocr_engine.py`:

```python
def _fix_common_errors(self, text: str) -> str:
    """Fix common OCR errors với dictionary"""
    # Dictionary các lỗi phổ biến
    common_fixes = {
        # Thiếu dấu
        'nho': 'nhớ',
        'nho ra': 'nhớ ra',
        'ngay': 'ngày',
        'xua': 'xưa',
        # Nhầm ký tự
        'd': 'đ',  # Context-dependent
        # ... thêm các fix khác
    }
    
    # Thay thế
    for wrong, correct in common_fixes.items():
        text = text.replace(wrong, correct)
    
    return text
```

#### Ưu điểm:

✅ **Nhanh** - Xử lý đơn giản  
✅ **Không cần file lyrics** - Tự động  

#### Nhược điểm:

❌ **Không chính xác** - Dictionary hạn chế  
❌ **Cần maintain** - Phải cập nhật dictionary  
❌ **Context-dependent** - Có thể sửa sai  

---

### Giải pháp 4: Kết hợp Nhiều Phương pháp ⭐⭐⭐⭐⭐

**Độ chính xác:** ⭐⭐⭐⭐⭐ (Tốt nhất)  
**Độ khó:** ⭐⭐ (Trung bình)  
**Tốc độ:** ⭐⭐⭐ (Trung bình)

#### Cách hoạt động:

Kết hợp nhiều phương pháp để có kết quả tốt nhất:

1. **Post-processing cơ bản** (normalize, fix common errors)
2. **LyricsCorrector** (nếu có file lyrics)
3. **VietOCR** (nếu cần độ chính xác cao)

#### Cách sử dụng:

**Bước 1: Cấu hình**

```yaml
ocr:
  engine: "paddleocr"  # Hoặc "vietocr"
  lang: "vi"
  normalize_vietnamese: true
  remove_extra_spaces: true
  fix_common_errors: true

lyrics_correction:
  enabled: true
  lyrics_file: "lyrics/bai_hat.txt"
  similarity_threshold: 0.7
  context_window: 5
```

**Bước 2: Chạy**

```bash
python main.py --input video.mp4 --output subtitle.ass --lyrics "lyrics/bai_hat.txt"
```

#### Ưu điểm:

✅ **Chính xác nhất** - Kết hợp nhiều phương pháp  
✅ **Linh hoạt** - Có thể bật/tắt từng tính năng  
✅ **Tự động** - Xử lý theo thứ tự  

#### Nhược điểm:

❌ **Phức tạp hơn** - Cần cấu hình nhiều  
❌ **Chậm hơn** - Nhiều bước xử lý  

---

## So sánh Các Giải pháp

| Giải pháp | Độ chính xác | Tốc độ | Độ khó | Cần file lyrics |
|-----------|--------------|--------|--------|-----------------|
| File Lyrics | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐ | Có |
| VietOCR | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐ | Không |
| Dictionary | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ | Không |
| Kết hợp | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐ | Tùy chọn |

## Khuyến nghị

### Nếu có file lyrics:

**Sử dụng File Lyrics** (Giải pháp 1):
```bash
python main.py --input video.mp4 --output subtitle.ass --lyrics "lyrics/bai_hat.txt"
```

### Nếu không có file lyrics:

**Sử dụng VietOCR** (Giải pháp 2):
```yaml
ocr:
  engine: "vietocr"
  lang: "vi"
```

### Để có kết quả tốt nhất:

**Kết hợp cả hai** (Giải pháp 4):
- Dùng VietOCR để nhận diện
- Dùng LyricsCorrector để sửa lỗi còn lại

## Ví dụ Cụ thể

### Ví dụ 1: Sử dụng File Lyrics

**Input OCR:**
```
"anh nho ra nhung ngay xua"
```

**File lyrics:**
```
Anh nhớ ra những ngày xưa
```

**Output:**
```
"Anh nhớ ra những ngày xưa" ✅
```

### Ví dụ 2: Sử dụng VietOCR

**Input (video):**
```
Frame có text: "Anh nhớ ra"
```

**PaddleOCR:**
```
"anh nho ra" ❌
```

**VietOCR:**
```
"Anh nhớ ra" ✅
```

### Ví dụ 3: Kết hợp

**Input OCR (PaddleOCR):**
```
"anh nho ra nhung ngay xua"
```

**Sau LyricsCorrector:**
```
"Anh nhớ ra những ngày xưa" ✅
```

## Troubleshooting

### File lyrics không sửa được lỗi

1. **Kiểm tra encoding:** File phải là UTF-8
2. **Kiểm tra similarity_threshold:** Giảm xuống 0.6 nếu quá nhiều lỗi không được sửa
3. **Kiểm tra file lyrics:** Đảm bảo lyrics đúng và có dấu đầy đủ

### VietOCR không hoạt động

1. **Kiểm tra cài đặt:**
   ```bash
   python -c "import vietocr; print('OK')"
   ```

2. **Kiểm tra GPU:**
   ```bash
   python -c "import torch; print(torch.cuda.is_available())"
   ```

3. **Kiểm tra log:** Xem lỗi chi tiết

### Vẫn còn nhiều lỗi chính tả

1. **Kết hợp nhiều phương pháp:**
   - Dùng VietOCR + LyricsCorrector
   - Bật tất cả post-processing

2. **Điều chỉnh threshold:**
   ```yaml
   similarity_threshold: 0.6  # Giảm từ 0.7 xuống 0.6
   ```

3. **Kiểm tra chất lượng video:**
   - Video chất lượng cao = OCR tốt hơn
   - Đảm bảo text rõ ràng

## Best Practices

1. **Luôn sử dụng file lyrics nếu có** - Đây là cách tốt nhất
2. **Kết hợp nhiều phương pháp** - Để có kết quả tốt nhất
3. **Kiểm tra kết quả** - Với `--verbose` để xem chi tiết
4. **Điều chỉnh threshold** - Theo video cụ thể
5. **Sử dụng VietOCR** - Nếu không có file lyrics

## Tham khảo

- `docs/SPELLING_CORRECTION_GUIDE.md`: Hướng dẫn chi tiết
- `docs/VIETNAMESE_DIACRITICS.md`: Hướng dẫn nhận diện dấu
- `src/lyrics_corrector.py`: Implementation LyricsCorrector
- `src/ocr_engine.py`: Implementation OCR post-processing
- `config.yaml`: File cấu hình đầy đủ


# Hướng dẫn sửa lỗi chính tả và loại bỏ lặp từ

## Tổng quan

KaraSub đã được cải thiện với các tính năng mới để giải quyết các vấn đề:
1. **Lỗi chính tả** do PaddleOCR không hỗ trợ tốt tiếng Việt
2. **Lặp từ/dòng** do OCR nhận diện lại cùng một text nhiều lần

## Giải pháp 1: Sửa lỗi chính tả bằng file Lyrics

### Cách sử dụng

#### Bước 1: Chuẩn bị file lyrics

Tạo file `.txt` chứa lời bài hát đúng (có thể lấy từ thư mục `lyrics/`):

```
Anh nhớ ra những ngày xưa
Khi em còn ở bên anh
Những kỷ niệm đẹp đẽ
```

#### Bước 2: Chạy với file lyrics

**Cách 1: Dùng command line argument**
```bash
python main.py --input video.mp4 --output subtitle.ass --lyrics "lyrics/anh nho ra.txt"
```

**Cách 2: Cấu hình trong config.yaml**
```yaml
lyrics_correction:
  enabled: true
  lyrics_file: "lyrics/anh nho ra.txt"
  similarity_threshold: 0.7
  context_window: 5
```

Sau đó chạy:
```bash
python main.py --input video.mp4 --output subtitle.ass
```

### Cách hoạt động

1. **Load file lyrics**: Hệ thống đọc file lyrics và tạo danh sách từ/cụm từ
2. **So sánh với OCR result**: Với mỗi text từ OCR, tìm từ/cụm từ gần giống nhất trong lyrics
3. **Thay thế**: Nếu similarity >= threshold, thay thế text OCR bằng text từ lyrics

### Tham số cấu hình

- `similarity_threshold` (0-1): Ngưỡng similarity để coi là match
  - 0.7 = 70% giống nhau (mặc định, phù hợp cho hầu hết trường hợp)
  - 0.8-0.9 = Chặt chẽ hơn, ít lỗi nhưng có thể bỏ sót
  - 0.6-0.7 = Lỏng hơn, sửa nhiều hơn nhưng có thể sửa sai

- `context_window`: Số từ xung quanh để xem xét khi sửa (mặc định: 5)

## Giải pháp 2: Loại bỏ text trùng lặp (Deduplication)

### Tự động bật

Tính năng deduplication được **bật mặc định** trong config:

```yaml
ocr:
  enable_deduplication: true
  dedup_similarity_threshold: 0.95
```

### Cách hoạt động

1. **Trong cùng frame**: Loại bỏ text trùng lặp trong cùng một frame
2. **Giữa các frame**: Loại bỏ frame có text giống hệt hoặc tương tự frame trước đó
3. **Lặp từ**: Loại bỏ từ lặp lại liên tiếp (ví dụ: "anh anh em" → "anh em")

### Ví dụ

**Trước khi deduplication:**
```
Frame 1: "Anh nhớ ra"
Frame 2: "Anh nhớ ra"  # Trùng lặp
Frame 3: "những ngày xưa"
Frame 4: "những ngày xưa"  # Trùng lặp
```

**Sau khi deduplication:**
```
Frame 1: "Anh nhớ ra"
Frame 3: "những ngày xưa"
```

### Tùy chỉnh

Điều chỉnh `dedup_similarity_threshold` trong config:
- `0.95` (mặc định): Chỉ loại bỏ text giống nhau 95% trở lên
- `0.90`: Loại bỏ text giống nhau 90% trở lên (loại bỏ nhiều hơn)
- `0.99`: Chỉ loại bỏ text gần như giống hệt (ít loại bỏ hơn)

## Giải pháp 3: Cải thiện OCR Post-processing

### Text Normalization

Tự động chuẩn hóa ký tự tiếng Việt:
- Normalize Unicode (NFC)
- Loại bỏ ký tự không hợp lệ
- Giữ lại các ký tự tiếng Việt và dấu câu

### Loại bỏ lặp từ

Tự động loại bỏ từ lặp lại liên tiếp:
- "anh anh em" → "anh em"
- "những những ngày" → "những ngày"

## Kết hợp các giải pháp

Để có kết quả tốt nhất, nên sử dụng **cả 3 giải pháp**:

```bash
# Sử dụng file lyrics + deduplication tự động
python main.py --input video.mp4 --output subtitle.ass --lyrics "lyrics/bai_hat.txt" --verbose
```

Hoặc cấu hình trong `config.yaml`:
```yaml
ocr:
  enable_deduplication: true
  dedup_similarity_threshold: 0.95
  normalize_vietnamese: true
  remove_extra_spaces: true
  fix_common_errors: true

lyrics_correction:
  enabled: true
  lyrics_file: "lyrics/bai_hat.txt"
  similarity_threshold: 0.7
  context_window: 5
```

## So sánh kết quả

### Trước khi cải thiện:
```
Frame 1: "Anh nho ra"  # Lỗi chính tả
Frame 2: "Anh nho ra"  # Lặp lại
Frame 3: "Anh nho ra"  # Lặp lại
Frame 4: "nhung ngay xua"  # Lỗi chính tả
```

### Sau khi cải thiện:
```
Frame 1: "Anh nhớ ra"
Frame 4: "những ngày xưa"
```

## Troubleshooting

### LyricsCorrector không sửa được lỗi

1. **Kiểm tra file lyrics có đúng encoding UTF-8**
2. **Giảm similarity_threshold** nếu quá nhiều lỗi không được sửa
3. **Kiểm tra log** với `--verbose` để xem các thay đổi

### Deduplication loại bỏ quá nhiều

1. **Tăng dedup_similarity_threshold** lên 0.98-0.99
2. **Tắt deduplication** nếu cần: `enable_deduplication: false`

### Vẫn còn lỗi chính tả

1. **Sử dụng VietOCR** thay vì PaddleOCR (xem `VIETNAMESE_DIACRITICS.md`)
2. **Kiểm tra file lyrics** có đúng không
3. **Điều chỉnh similarity_threshold** trong lyrics_correction

## Khuyến nghị

1. **Luôn sử dụng file lyrics** nếu có sẵn - đây là cách tốt nhất để sửa lỗi chính tả
2. **Bật deduplication** để loại bỏ text trùng lặp
3. **Sử dụng VietOCR** nếu PaddleOCR không đủ tốt (xem `VIETNAMESE_DIACRITICS.md`)
4. **Kiểm tra kết quả** với `--verbose` để xem các thay đổi

## Tham khảo

- `VIETNAMESE_DIACRITICS.md`: Hướng dẫn sử dụng VietOCR
- `config.yaml`: File cấu hình đầy đủ
- `lyrics/`: Thư mục chứa file lyrics mẫu


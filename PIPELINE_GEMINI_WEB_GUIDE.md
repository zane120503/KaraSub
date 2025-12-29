# Hướng Dẫn Sử Dụng Pipeline với Gemini Web

Pipeline này cho phép bạn dùng PaddleOCR để tạo JSON, sau đó xử lý bằng Gemini web interface (thay vì API).

## Quy Trình 3 Bước

### Bước 1: Tạo raw_log.json từ PaddleOCR

Chạy script để tạo file JSON thô:

```bash
python generate_raw_log.py --input video.mp4 --output raw_log.json
```

**Các tùy chọn:**
- `--input, -i`: File video input (bắt buộc)
- `--output, -o`: File JSON output (mặc định: `raw_log.json`)
- `--config, -c`: File config (mặc định: `config.yaml`)
- `--lang`: Ngôn ngữ OCR (vi, ch, en, ...)
- `--gpu`: Sử dụng GPU
- `--no-gpu`: Không dùng GPU
- `--fps`: FPS mục tiêu khi extract frames (mặc định: 2.5, tức 2-3 hình/giây)
- `--verbose, -v`: Hiển thị log chi tiết

**Ví dụ:**
```bash
# Cơ bản
python generate_raw_log.py -i video.mp4 -o raw_log.json

# Với GPU và tiếng Việt
python generate_raw_log.py -i video.mp4 -o raw_log.json --lang vi --gpu

# Tùy chỉnh FPS
python generate_raw_log.py -i video.mp4 -o raw_log.json --fps 3.0
```

**Output:** File `raw_log.json` với format:
```json
[
  {"text": "Mãi sou nảy anh mơi biet", "start": "00:14.50", "end": "00:14.90"},
  {"text": "Mãi sau này anh mới biết", "start": "00:15.00", "end": "00:18.50"},
  {"text": "Bông haa đó khong phai của anh", "start": "00:19.00", "end": "00:22.80"}
]
```

### Bước 2: Xử lý bằng Gemini Web

1. Mở file `raw_log.json` đã tạo
2. Copy toàn bộ nội dung JSON
3. Truy cập [Gemini Web](https://gemini.google.com/)
4. Dán JSON và prompt sau:

```
Bạn là một AI chuyên xử lý hậu kỳ cho dữ liệu OCR.

INPUT: Tôi cung cấp cho bạn một danh sách JSON chứa các dòng lyrics thô được quét từ video karaoke. Dữ liệu này chứa nhiều lỗi:
1. Lỗi sai chính tả (do OCR tiếng Việt kém, ví dụ: "sou" thay vì "sau", "nảy" thay vì "này")
2. Lỗi lặp dòng (duplicate) - các dòng liên tiếp có nội dung tương tự nhau do OCR quét nhiều lần 1 câu
3. Lỗi ngắt dòng sai

TASK:
1. Sửa lỗi chính tả: Dựa vào ngữ cảnh bài hát tiếng Việt, hãy sửa lại các từ bị sai dấu hoặc sai ký tự.
2. Merge (Gộp dòng): Nếu thấy các dòng liên tiếp có nội dung tương tự nhau (do OCR quét nhiều lần 1 câu), hãy gộp chúng lại thành 1 dòng duy nhất.
   - Start_time = Start_time của dòng đầu tiên trong nhóm
   - End_time = End_time của dòng cuối cùng trong nhóm đó
3. Giữ nguyên format JSON và các key (text, start, end)

OUTPUT: Trả về định dạng JSON đã làm sạch. Chỉ trả về JSON, không có giải thích hay markdown.

[Dán JSON ở đây]
```

5. Copy kết quả JSON từ Gemini
6. Lưu vào file mới (ví dụ: `cleaned.json`)

### Bước 3: Convert JSON sang file .ass

Chạy script để convert JSON đã xử lý sang file .ass:

```bash
python json_to_ass_standalone.py --input cleaned.json --output output.ass
```

**Các tùy chọn:**
- `--input, -i`: File JSON đã xử lý (bắt buộc)
- `--output, -o`: File .ass output (mặc định: `output.ass`)
- `--config, -c`: File config (mặc định: `config.yaml`)
- `--verbose, -v`: Hiển thị log chi tiết

**Ví dụ:**
```bash
python json_to_ass_standalone.py -i cleaned.json -o output.ass
```

## Workflow Hoàn Chỉnh

```bash
# Bước 1: Tạo raw_log.json
python generate_raw_log.py -i video.mp4 -o raw_log.json

# Bước 2: Xử lý bằng Gemini web (thủ công)
# - Copy raw_log.json
# - Dán vào Gemini web với prompt
# - Copy kết quả và lưu thành cleaned.json

# Bước 3: Convert sang .ass
python json_to_ass_standalone.py -i cleaned.json -o output.ass
```

## Lợi Ích

✅ **Không cần Gemini API key** - Dùng Gemini web miễn phí  
✅ **Kiểm soát tốt hơn** - Bạn có thể chỉnh sửa prompt và kết quả  
✅ **Tiết kiệm chi phí** - Không tốn token API  
✅ **Dễ debug** - Có thể xem và chỉnh sửa JSON ở mỗi bước  

## Lưu Ý

- File JSON từ Gemini web có thể có markdown code blocks (```json ... ```). Script sẽ tự động loại bỏ.
- Nếu Gemini trả về format khác, bạn có thể chỉnh sửa JSON thủ công trước khi convert.
- Đảm bảo JSON có đúng format: `[{"text": "...", "start": "MM:SS.mm", "end": "MM:SS.mm"}, ...]`

## Troubleshooting

**Lỗi: "File không tồn tại"**
- Kiểm tra đường dẫn file input có đúng không
- Dùng đường dẫn tuyệt đối nếu cần

**Lỗi: "JSON phải là một list"**
- Đảm bảo JSON bắt đầu bằng `[` và kết thúc bằng `]`
- Loại bỏ markdown code blocks nếu có

**Lỗi: "Timestamp format không hợp lệ"**
- Đảm bảo timestamp có format `MM:SS.mm` hoặc `H:MM:SS.mm`
- Ví dụ: `"00:14.50"` hoặc `"0:00:14.50"`


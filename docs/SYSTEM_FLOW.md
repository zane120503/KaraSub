# Hệ thống KaraSub - Luồng xử lý

## Tổng quan

KaraSub là hệ thống tự động tạo phụ đề karaoke từ video bằng cách:
1. Trích xuất frames từ video
2. Nhận diện text bằng OCR
3. Theo dõi sự thay đổi màu chữ
4. Tính timestamp cho từng chữ
5. Tạo file ASS/LRC với hiệu ứng karaoke

## Luồng xử lý chi tiết

### 1. Khởi tạo (main.py)

```
User Input (CLI)
    ↓
Load Config (config.yaml)
    ↓
Initialize Components:
  - VideoProcessor
  - OCREngine
  - TextRegionDetector
  - ColorTracker
  - TimestampDetector
  - ASSGenerator / LRCGenerator
```

### 2. Xử lý Video (VideoProcessor)

**Input**: File video (mp4, avi, ...)

**Process**:
```
1. Load video với OpenCV
2. Lấy metadata:
   - FPS gốc
   - Tổng số frames
   - Độ phân giải (width, height)
   - Thời lượng (duration)
3. Extract frames:
   - Nếu target_fps được set: extract theo FPS mục tiêu (25-30 FPS)
   - Nếu không: extract tất cả frames (có thể skip với frames_to_skip)
4. Mỗi frame được lưu với:
   - frame_num: Số thứ tự frame
   - timestamp: Thời gian (giây) = frame_num / fps
   - image: Numpy array (BGR format)
```

**Output**: `frames_data` dict:
```python
{
    "frames": [
        {"frame_num": 0, "timestamp": 0.0, "image": np.array(...)},
        {"frame_num": 1, "timestamp": 0.033, "image": np.array(...)},
        ...
    ],
    "fps": 30.0,
    "actual_processing_fps": 30.0,
    "total_frames": 9000,
    "width": 1920,
    "height": 1080,
    "duration": 300.0
}
```

### 3. Phát hiện Vùng Chữ (TextRegionDetector)

**Input**: `frames_data["frames"]`

**Process**:
```
Phương pháp (text_region_method):
1. "auto": Tự động detect (heuristics hoặc OCR)
2. "fixed": Dùng crop_region cố định từ config
3. "bottom": Lấy phần dưới frame (mặc định 30%)
4. "ocr": Dùng OCR để detect vùng chữ
```

**Output**: `text_region` dict:
```python
{
    "x": 0,
    "y": 756,  # 70% từ trên xuống
    "width": 1920,
    "height": 324  # 30% chiều cao
}
```

**Apply Crop**: Cắt frames theo vùng chữ để tối ưu OCR

### 4. Nhận diện Text (OCREngine)

**Input**: `frames_data` (đã crop)

**Process**:
```
Với mỗi frame:
1. Chọn engine:
   - PaddleOCR (khuyến nghị): Hỗ trợ tốt tiếng Việt
   - VietOCR (optional): Chuyên cho tiếng Việt
2. Chạy OCR:
   - Detection: Tìm vùng chữ (bounding boxes)
   - Recognition: Nhận diện text trong mỗi box
3. Post-processing (cho tiếng Việt):
   - normalize_vietnamese: Chuẩn hóa ký tự (NFC)
   - remove_extra_spaces: Xóa khoảng trắng thừa
   - fix_common_errors: Sửa lỗi OCR phổ biến
```

**Output**: `ocr_results` list:
```python
[
    {
        "frame_num": 0,
        "timestamp": 0.0,
        "text": "Hoa đẹp nhất",
        "boxes": [[[x1,y1], [x2,y2], [x3,y3], [x4,y4]], ...],
        "confidences": [0.95, 0.92, ...],
        "char_positions": [(x, y), ...]  # Vị trí từng ký tự
    },
    ...
]
```

### 5. Theo dõi Màu Chữ (ColorTracker)

**Input**: `frames_data`, `ocr_results`

**Process**:
```
Với mỗi frame:
1. Convert frame sang HSV color space (chính xác hơn RGB)
2. Với mỗi ký tự:
   - Lấy bounding box của ký tự
   - Tính màu trung bình trong box (hoặc tại vị trí char_position)
   - So sánh với highlight_color trong HSV space:
     * Hue: Kiểm tra độ lệch (hue_threshold)
     * Saturation: Phải >= saturation_threshold
     * Value: Phải >= value_threshold
3. Xác định is_highlighted cho từng ký tự
```

**Output**: `color_timeline` list:
```python
[
    {
        "frame_num": 0,
        "timestamp": 0.0,
        "text": "Hoa đẹp nhất",
        "char_colors": [[255,255,255], ...],  # RGB
        "char_colors_hsv": [[0,0,255], ...],   # HSV
        "is_highlighted": [False, False, True, ...],  # Cho từng ký tự
        "char_boxes": [box1, box2, ...]
    },
    ...
]
```

**Color Transitions**: Phát hiện sự thay đổi trạng thái highlight giữa các frame

### 6. Tính Timestamp (TimestampDetector)

**Input**: `ocr_results`, `color_timeline`, `fps`

**Process**:
```
Với mỗi ký tự trong text:
1. Tìm các frame mà ký tự được highlight:
   - first_frame_highlight: Frame đầu tiên highlight
   - last_frame_highlight: Frame cuối cùng highlight
2. Tính timestamp theo công thức:
   start_time = first_frame_highlight / fps
   end_time = last_frame_highlight / fps
   duration = end_time - start_time
3. Đảm bảo duration trong khoảng:
   min_char_duration <= duration <= max_char_duration
4. Smooth timestamps để tránh nhảy nhót
```

**Output**: `char_timestamps` list:
```python
[
    {
        "char": "H",
        "start_time": 0.0,
        "end_time": 0.1,
        "duration": 0.1,
        "confidence": 0.95,
        "frame_start": 0,
        "frame_end": 3
    },
    {
        "char": "o",
        "start_time": 0.1,
        "end_time": 0.2,
        "duration": 0.1,
        "confidence": 0.92,
        "frame_start": 3,
        "frame_end": 6
    },
    ...
]
```

### 7. Tạo File Output (ASSGenerator / LRCGenerator)

**Input**: `char_timestamps`

#### ASS Format (ASSGenerator)

**Process**:
```
1. Tạo ASS header:
   - Script Info
   - V4+ Styles (font, color, alignment, ...)
   - Events format
2. Group characters thành words/lines
3. Với mỗi word/line:
   - Tạo dialogue với karaoke tags:
     Format: {\K<duration_cs>}char
     Ví dụ: {\K50}H{\K30}o{\K40}a
   - duration_cs = duration * 100 (centiseconds)
```

**Output**: File `.ass`:
```ass
[Script Info]
Title: KaraSub Generated Subtitle
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, ...
Style: Karaoke,Arial,24,&H00FFFFFF,&H0000FFFF,...

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:01.00,Karaoke,,0,0,0,,{\K50}H{\K30}o{\K40}a
```

#### LRC Format (LRCGenerator)

**Process**:
```
1. Tạo LRC header (optional):
   - [ti:Title]
   - [ar:Artist]
2. Group characters thành words/lines
3. Với mỗi word/line:
   - Format: [mm:ss.xx] lyric
   - mm:ss.xx = timestamp ở đầu dòng
```

**Output**: File `.lrc`:
```lrc
[ti:KaraSub Generated]
[ar:Auto Generated]

[00:00.00]Hoa đẹp nhất
[00:01.50]Trong đời tôi
```

## Ví dụ Flow hoàn chỉnh

```
Video: karaoke.mp4 (30 FPS, 300 giây)

1. VideoProcessor:
   - Extract 9000 frames (30 FPS × 300s)
   - Mỗi frame cách nhau 0.033 giây

2. TextRegionDetector:
   - Detect vùng chữ ở bottom 30%
   - Crop frames: 1920×1080 → 1920×324

3. OCREngine (PaddleOCR):
   - Frame 0: "Hoa đẹp nhất"
   - Frame 1: "Hoa đẹp nhất"
   - Frame 2: "Hoa đẹp nhất"
   - ...

4. ColorTracker:
   - Frame 0: "H" = white (not highlighted)
   - Frame 3: "H" = cyan (highlighted) ← first_frame_highlight
   - Frame 6: "H" = cyan (highlighted)
   - Frame 9: "H" = white (not highlighted) ← last_frame_highlight

5. TimestampDetector:
   - "H": start_time = 3/30 = 0.1s, end_time = 9/30 = 0.3s
   - "o": start_time = 0.3s, end_time = 0.5s
   - ...

6. ASSGenerator:
   - {\K20}H{\K20}o{\K20}a đẹp nhất
```

## Cấu hình quan trọng

### FPS (Frames Per Second)
- **target_fps**: 25-30 FPS khuyến nghị
- FPS cao hơn → timestamp chính xác hơn nhưng xử lý chậm hơn
- FPS thấp hơn → nhanh hơn nhưng có thể bỏ sót highlight

### Color Tracking
- **highlight_color**: Màu khi chữ được highlight (cyan, yellow, red, ...)
- **use_hsv**: true (khuyến nghị) - chính xác hơn RGB
- **hue_threshold**: 15 (nhỏ hơn = chính xác hơn)

### Timestamp
- **min_char_duration**: 0.1s (tối thiểu)
- **max_char_duration**: 2.0s (tối đa)
- **min_highlight_frames**: 2 (số frame tối thiểu để xác nhận)

## Tối ưu hiệu suất

1. **GPU**: Bật `use_gpu: true` để tăng tốc OCR
2. **Text Region**: Crop vùng chữ để giảm kích thước frame
3. **Target FPS**: 25-30 FPS là đủ, không cần quá cao
4. **Batch Processing**: Có thể xử lý nhiều frame cùng lúc (tương lai)

## Xử lý lỗi

- **OCR không nhận diện được**: Giảm `conf_threshold`, kiểm tra `text_region`
- **Timestamp không chính xác**: Tăng `target_fps`, kiểm tra `highlight_color`
- **Màu không detect được**: Điều chỉnh `hue_threshold`, `saturation_threshold`
- **File output rỗng**: Kiểm tra `min_highlight_frames`, `min_char_duration`


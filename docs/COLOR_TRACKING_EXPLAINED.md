# Giải thích chi tiết: Color Tracking và Timestamp Detection

## Tổng quan

Hệ thống sử dụng **color tracking** để theo dõi sự thay đổi màu sắc của chữ trong video karaoke, từ đó xác định **timestamp** (thời gian bắt đầu/kết thúc) cho từng ký tự/từ.

## Quy trình tổng thể

```
Video → Extract Frames → OCR → Color Tracking → Timestamp Detection → ASS File
```

## Bước 1: Extract Frames từ Video

**Mục đích:** Lấy từng frame (ảnh) từ video để xử lý

**Cách hoạt động:**
- Video được chia thành các frame theo FPS (ví dụ: 30 FPS = 30 frame/giây)
- Mỗi frame là một ảnh tĩnh tại một thời điểm cụ thể
- Frame số 0 = thời điểm 0s, Frame số 30 = thời điểm 1s, v.v.

**Ví dụ:**
```
Frame 0  → 0.00s
Frame 30 → 1.00s
Frame 60 → 2.00s
```

## Bước 2: OCR - Nhận diện Text

**Mục đích:** Nhận diện text trong mỗi frame

**Cách hoạt động:**
- PaddleOCR/VietOCR quét từng frame
- Phát hiện vùng có chữ (bounding boxes)
- Nhận diện text trong mỗi vùng
- Trả về: text, bounding boxes, confidence scores

**Ví dụ Frame 0:**
```
Text: "Anh nhớ ra"
Boxes: [
  [[x1,y1], [x2,y2], [x3,y3], [x4,y4]],  # Box cho "Anh"
  [[x1,y1], [x2,y2], [x3,y3], [x4,y4]],  # Box cho "nhớ"
  [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]   # Box cho "ra"
]
```

## Bước 3: Color Tracking - Theo dõi Màu Sắc

**Mục đích:** Xác định khi nào mỗi ký tự được highlight (đổi màu)

### 3.1. Map Ký tự với Bounding Boxes

**Vấn đề:** OCR trả về boxes cho từng từ, nhưng ta cần track từng ký tự

**Giải pháp:**
- Sắp xếp boxes theo vị trí X (từ trái sang phải)
- Map mỗi ký tự với box tương ứng
- Ví dụ: "Anh" → 3 ký tự (A, n, h) → map với box của "Anh"

**Code:**
```python
char_to_box_map = self._map_chars_to_boxes(text, boxes)
# Kết quả: {0: box_A, 1: box_n, 2: box_h, 3: box_nhớ, ...}
```

### 3.2. Tính Màu Trung Bình trong Box

**Mục đích:** Xác định màu của mỗi ký tự

**Cách hoạt động:**
- Với mỗi ký tự, lấy bounding box tương ứng
- Tính màu trung bình (RGB và HSV) trong vùng box đó
- Chuyển đổi sang HSV color space (chính xác hơn RGB)

**Ví dụ:**
```python
# Frame 0, ký tự "A" (char_idx=0)
box = char_to_box_map[0]  # Box của "Anh"
avg_color_rgb = [255, 255, 255]  # Trắng (chưa highlight)
avg_color_hsv = [0, 0, 255]      # HSV tương ứng
```

### 3.3. Kiểm tra Highlight

**Mục đích:** Xác định ký tự có đang được highlight không

**Cách hoạt động:**
- So sánh màu hiện tại với màu highlight (từ config)
- Sử dụng HSV color space để so sánh chính xác hơn
- Kiểm tra:
  1. **Hue** (màu sắc): Gần với highlight hue không?
  2. **Saturation** (độ bão hòa): Đủ cao không? (tránh màu xám)
  3. **Value** (độ sáng): Đủ sáng không? (tránh màu đen)

**Ví dụ:**
```python
# Config: highlight_color = [0, 255, 255] (cyan)
# Frame 0: màu = [255, 255, 255] (trắng)
# → is_highlighted = False

# Frame 5: màu = [0, 255, 255] (cyan)
# → is_highlighted = True
```

**Code logic:**
```python
def _is_highlight_color(color_hsv, highlight_color_hsv):
    hue_diff = |color_hue - highlight_hue|
    if hue_diff <= threshold AND saturation >= threshold AND value >= threshold:
        return True  # Đang highlight
    else:
        return False  # Chưa highlight
```

### 3.4. Tạo Color Timeline

**Kết quả:** Một danh sách các frame với thông tin màu của từng ký tự

**Cấu trúc dữ liệu:**
```python
color_timeline = [
    {
        "frame_num": 0,
        "timestamp": 0.0,
        "text": "Anh nhớ ra",
        "is_highlighted": [False, False, False, False, False, False, False, False, False]
        #              A   n   h   [space]  n   h   ớ   [space]  r   a
    },
    {
        "frame_num": 1,
        "timestamp": 0.033,
        "text": "Anh nhớ ra",
        "is_highlighted": [False, False, False, False, False, False, False, False, False]
    },
    {
        "frame_num": 5,
        "timestamp": 0.167,
        "text": "Anh nhớ ra",
        "is_highlighted": [True, False, False, False, False, False, False, False, False]
        #              A được highlight
    },
    {
        "frame_num": 10,
        "timestamp": 0.333,
        "is_highlighted": [True, True, True, False, False, False, False, False, False]
        #              A, n, h đều được highlight
    },
    # ...
]
```

### 3.5. Smoothing (Làm mượt)

**Vấn đề:** Highlight detection có thể nhảy nhót giữa các frame

**Giải pháp:**
- Xác nhận highlight qua nhiều frame liên tiếp
- Chỉ thay đổi trạng thái nếu có đủ frame xác nhận
- Giảm false positive/negative

**Ví dụ:**
```
Frame 5:  highlight = True   (có thể là noise)
Frame 6:  highlight = False  (nhảy nhót)
Frame 7:  highlight = True   (có thể là noise)

Sau smoothing:
Frame 5:  highlight = False  (không đủ xác nhận)
Frame 6:  highlight = False
Frame 7:  highlight = False
```

## Bước 4: Timestamp Detection - Xác định Thời gian

**Mục đích:** Tính timestamp (start_time, end_time) cho từng ký tự

### 4.1. Group Text Segments

**Mục đích:** Nhóm các frame có cùng text thành một segment

**Cách hoạt động:**
- Quét qua tất cả frames
- Khi text thay đổi → kết thúc segment cũ, bắt đầu segment mới
- Mỗi segment đại diện cho một dòng/câu trong video

**Ví dụ:**
```python
text_segments = [
    {
        "text": "Anh nhớ ra",
        "frames": [0, 1, 2, ..., 50],  # Frame 0-50 có text "Anh nhớ ra"
        "start": 0.0,
        "end": 1.67
    },
    {
        "text": "những ngày xưa",
        "frames": [51, 52, ..., 100],
        "start": 1.67,
        "end": 3.33
    }
]
```

### 4.2. Phân tích từng Ký tự

**Với mỗi ký tự trong segment:**

#### Bước 1: Tìm các Frame Highlight

```python
# Với ký tự "A" (char_idx=0) trong segment "Anh nhớ ra"
highlight_frames = []
for frame_data in segment_colors:
    if frame_data["is_highlighted"][0] == True:  # Ký tự "A" được highlight
        highlight_frames.append(frame_data)

# Kết quả:
# highlight_frames = [
#     {frame_num: 5, timestamp: 0.167, ...},  # Frame đầu tiên highlight
#     {frame_num: 6, timestamp: 0.200, ...},
#     ...
#     {frame_num: 15, timestamp: 0.500, ...}  # Frame cuối cùng highlight
# ]
```

#### Bước 2: Interpolation (Nội suy)

**Mục đích:** Tìm start/end chính xác hơn

**Cách hoạt động:**
- Kiểm tra frame trước frame đầu tiên highlight
- Nếu frame trước cũng highlight → dùng frame trước làm start
- Tương tự với end: kiểm tra frame sau frame cuối cùng

**Ví dụ:**
```
Frame 4:  highlight = False
Frame 5:  highlight = True   ← Frame đầu tiên highlight
Frame 6:  highlight = True

Sau interpolation (kiểm tra frame 4):
→ Start = Frame 5 (vì frame 4 không highlight)
```

#### Bước 3: Tính Timestamp

**Công thức:**
```python
# Cách 1: Từ frame number và FPS
start_time = start_frame_num / fps
end_time = end_frame_num / fps

# Cách 2: Từ timestamp trực tiếp (fallback)
start_time = first_frame["timestamp"]
end_time = last_frame["timestamp"]
```

**Ví dụ:**
```python
# FPS = 30
# start_frame_num = 5
# end_frame_num = 15

start_time = 5 / 30 = 0.167 giây
end_time = 15 / 30 = 0.500 giây
duration = 0.500 - 0.167 = 0.333 giây
```

#### Bước 4: Điều chỉnh Duration

**Mục đích:** Đảm bảo duration hợp lý

**Cách hoạt động:**
- Kiểm tra duration có trong khoảng [min_char_duration, max_char_duration]
- Nếu quá ngắn → tăng lên min_char_duration
- Nếu quá dài → giảm xuống max_char_duration

**Ví dụ:**
```python
# duration = 0.333 giây
# min_char_duration = 0.1 giây
# max_char_duration = 2.0 giây

# → duration hợp lệ, giữ nguyên
```

#### Bước 5: Tính Confidence

**Mục đích:** Đánh giá độ tin cậy của timestamp

**Công thức:**
```python
highlight_ratio = số_frame_highlight / tổng_số_frame_trong_segment
confidence = min(1.0, highlight_ratio * 1.2)
```

**Ví dụ:**
```python
# Segment có 50 frames
# Ký tự "A" được highlight trong 10 frames
highlight_ratio = 10 / 50 = 0.2
confidence = min(1.0, 0.2 * 1.2) = 0.24
```

### 4.3. Xử lý Ký tự không Highlight

**Vấn đề:** Một số ký tự không được highlight (do lỗi tracking hoặc video)

**Giải pháp:**
- Chia đều thời gian segment cho các ký tự
- Confidence thấp (0.3) để đánh dấu là ước tính

**Ví dụ:**
```python
# Segment: "Anh nhớ ra" (9 ký tự), duration = 1.67 giây
# Ký tự "ớ" (char_idx=6) không được highlight

char_duration = 1.67 / 9 = 0.186 giây
char_start = segment_start + (6 * 0.186) = 0.0 + 1.116 = 1.116 giây
char_end = 1.116 + 0.186 = 1.302 giây
confidence = 0.3  # Thấp vì không có highlight
```

### 4.4. Kết quả: Char Timestamps

**Cấu trúc dữ liệu:**
```python
char_timestamps = [
    {
        "char": "A",
        "start_time": 0.167,
        "end_time": 0.500,
        "duration": 0.333,
        "confidence": 0.8,
        "frame_start": 5,
        "frame_end": 15
    },
    {
        "char": "n",
        "start_time": 0.500,
        "end_time": 0.700,
        "duration": 0.200,
        "confidence": 0.75,
        "frame_start": 15,
        "frame_end": 21
    },
    # ...
]
```

## Bước 5: Smooth Timestamps

**Mục đích:** Làm mượt timestamps để tránh overlap và nhảy nhót

**Cách hoạt động:**
- Đảm bảo start_time của ký tự sau >= end_time của ký tự trước
- Điều chỉnh duration nếu cần

**Ví dụ:**
```
Trước smoothing:
  "A": start=0.167, end=0.500
  "n": start=0.450, end=0.700  ← Overlap!

Sau smoothing:
  "A": start=0.167, end=0.500
  "n": start=0.550, end=0.750  ← Đã fix overlap
```

## Bước 6: Tạo ASS File

**Mục đích:** Xuất file ASS với karaoke effect

**Format ASS karaoke:**
```
Dialogue: 0,0:00:00.17,0:00:00.50,Karaoke,,0,0,0,,{\K33}A
Dialogue: 0,0:00:00.50,0:00:00.70,Karaoke,,0,0,0,,{\K20}n
```

**Giải thích:**
- `{\K33}`: Duration trong centiseconds (33 cs = 0.33s)
- `A`: Ký tự được highlight trong thời gian đó

## Tóm tắt Flow

```
1. Video → Frames (30 FPS)
   ↓
2. Mỗi Frame → OCR → Text + Boxes
   ↓
3. Mỗi Frame → Color Tracking
   - Map ký tự với boxes
   - Tính màu trung bình
   - Kiểm tra highlight
   - Tạo color_timeline
   ↓
4. Color Timeline → Timestamp Detection
   - Group segments
   - Tìm highlight frames cho mỗi ký tự
   - Interpolation
   - Tính start_time, end_time
   - Smooth timestamps
   ↓
5. Char Timestamps → ASS File
   - Format: {\K<duration>}char
   - Xuất file .ass
```

## Ví dụ cụ thể

### Video: "Anh nhớ ra" (1.67 giây)

**Frame 0-4:** Text "Anh nhớ ra", tất cả ký tự màu trắng (chưa highlight)

**Frame 5:** Ký tự "A" đổi sang màu cyan (highlight)

**Frame 10:** Ký tự "A", "n", "h" đều highlight

**Frame 20:** Ký tự "n" (của "nhớ") bắt đầu highlight

**Kết quả:**
```
"A": start=0.167s (frame 5), end=0.500s (frame 15)
"n": start=0.500s (frame 15), end=0.700s (frame 21)
"h": start=0.700s (frame 21), end=0.900s (frame 27)
...
```

## Các tham số quan trọng

### Color Tracking:
- `hue_threshold`: Độ lệch Hue cho phép (15 = linh hoạt, 10 = chặt chẽ)
- `saturation_threshold`: Min saturation (50 = tránh màu xám)
- `value_threshold`: Min brightness (100 = tránh màu đen)
- `smoothing_confirm_frames`: Số frame cần xác nhận (2 = ổn định)

### Timestamp:
- `min_highlight_frames`: Số frame tối thiểu để xác nhận (2)
- `min_char_duration`: Duration tối thiểu (0.1s)
- `max_char_duration`: Duration tối đa (2.0s)
- `interpolation_lookahead`: Số frame để interpolation (1)

## Troubleshooting

### Timestamp không chính xác

1. **Kiểm tra FPS:** FPS cao hơn = chính xác hơn
2. **Kiểm tra highlight detection:** Có phát hiện đúng màu không?
3. **Điều chỉnh threshold:** Giảm hue_threshold nếu không phát hiện được

### Highlight bị nhảy nhót

1. **Tăng smoothing_confirm_frames:** Từ 2 lên 3-4
2. **Kiểm tra màu highlight trong config:** Có đúng không?

### Timestamp quá ngắn/dài

1. **Điều chỉnh min/max_char_duration:** Theo tốc độ hát
2. **Kiểm tra FPS:** FPS thấp có thể gây sai lệch


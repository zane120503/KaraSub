# Hướng dẫn Color Tracking

## Tổng quan

Color tracking là phần quan trọng nhất của hệ thống, xác định chữ nào đang được hát dựa trên sự thay đổi màu.

## Nguyên lý hoạt động

1. **Tách chữ thành ký tự**: Mỗi ký tự được map với bounding box từ OCR
2. **Tính màu trung bình**: Tính màu pixel trung bình trong bounding box (không chỉ điểm trung tâm)
3. **HSV Color Space**: Convert sang HSV để tracking chính xác hơn
4. **Mask theo Hue**: Sử dụng Hue để phát hiện highlight color
5. **Theo dõi transitions**: Phát hiện sự thay đổi liên tục giữa frame N → frame N+1

## Cấu hình

### Cấu hình cơ bản

```yaml
color_tracking:
  default_color: [255, 255, 255]  # Màu chữ mặc định (trắng)
  highlight_color: [0, 255, 255]  # Màu highlight (cyan)
  use_hsv: true  # Sử dụng HSV (khuyến nghị)
  use_box_average: true  # Tính trung bình theo box
```

### Tùy chỉnh cho video cụ thể

**Video có highlight màu xanh:**
```yaml
highlight_color: [0, 255, 255]  # Cyan
hue_threshold: 15
```

**Video có highlight màu vàng:**
```yaml
highlight_color: [255, 255, 0]  # Yellow
hue_threshold: 20
```

**Video có highlight màu đỏ:**
```yaml
highlight_color: [255, 0, 0]  # Red
hue_threshold: 15
```

## HSV Color Space

### Tại sao dùng HSV?

- **Hue (Sắc màu)**: Quan trọng nhất, xác định màu cơ bản
- **Saturation (Độ bão hòa)**: Độ đậm nhạt của màu
- **Value (Độ sáng)**: Độ sáng tối

HSV tốt hơn RGB vì:
- Ít bị ảnh hưởng bởi ánh sáng
- Dễ dàng mask theo Hue
- Phát hiện highlight chính xác hơn

### Ngưỡng HSV

```yaml
hue_threshold: 15  # Độ lệch Hue cho phép (0-90)
  # Nhỏ hơn = chính xác hơn nhưng có thể bỏ sót
  # Lớn hơn = bắt được nhiều hơn nhưng có thể nhầm

saturation_threshold: 50  # Min saturation (0-255)
  # Lọc màu xám/trắng (saturation thấp)

value_threshold: 100  # Min brightness (0-255)
  # Lọc màu đen/tối (value thấp)
```

## Quy trình xử lý

### 1. Tách chữ thành ký tự

```
Text: "Hoa đẹp nhất"
→ ['H', 'o', 'a', ' ', 'đ', 'ẹ', 'p', ' ', 'n', 'h', 'ấ', 't']
```

Mỗi ký tự được map với bounding box từ OCR.

### 2. Tính màu trung bình trong box

```python
# Thay vì lấy màu tại 1 điểm:
color = frame[y, x]  # ❌ Không chính xác

# Tính trung bình trong toàn bộ box:
mask = create_mask_from_box(box)
avg_color = cv2.mean(frame, mask=mask)  # ✅ Chính xác hơn
```

### 3. Convert sang HSV

```python
frame_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
color_hsv = frame_hsv[y, x]  # [H, S, V]
```

### 4. Mask theo Hue

```python
highlight_hue = 120  # Cyan
hue_diff = abs(current_hue - highlight_hue)
is_highlight = hue_diff < hue_threshold
```

### 5. Theo dõi transitions

```
Frame N:   ['H', 'o', 'a'] → [False, False, False]
Frame N+1: ['H', 'o', 'a'] → [True, False, False]  ← 'H' bắt đầu highlight
Frame N+2: ['H', 'o', 'a'] → [True, True, False]   ← 'o' bắt đầu highlight
```

## Timestamp Detection

Dựa trên color transitions:

1. **Tìm frame bắt đầu highlight**: Ký tự chuyển từ False → True
2. **Tìm frame kết thúc highlight**: Ký tự chuyển từ True → False
3. **Tính duration**: `end_time - start_time`
4. **Smooth**: Làm mượt để tránh nhảy nhót

## Tips để cải thiện độ chính xác

### 1. Xác định đúng highlight color

```python
# Xem frame mẫu để xác định màu highlight
import cv2
frame = cv2.imread("sample_frame.png")
frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
# Click vào vùng chữ highlight để lấy màu
```

### 2. Điều chỉnh ngưỡng

- **Hue threshold quá nhỏ**: Bỏ sót highlight
- **Hue threshold quá lớn**: Nhầm màu khác
- **Saturation threshold**: Lọc màu xám/trắng
- **Value threshold**: Lọc màu đen/tối

### 3. Tăng FPS

```yaml
video:
  target_fps: 30  # FPS cao hơn = timestamp chính xác hơn
```

### 4. Crop vùng chữ

```yaml
video:
  text_region_method: "bottom"  # Chỉ xử lý vùng chữ
```

## Troubleshooting

### Không phát hiện highlight

1. Kiểm tra `highlight_color` có đúng không
2. Giảm `hue_threshold`
3. Giảm `saturation_threshold` và `value_threshold`
4. Kiểm tra video có đủ sáng không

### Phát hiện nhầm

1. Tăng `hue_threshold` (nhưng không quá lớn)
2. Tăng `saturation_threshold` để lọc màu xám
3. Tăng `min_highlight_frames` để yêu cầu nhiều frame hơn

### Timestamp không chính xác

1. Tăng `target_fps` lên 30
2. Bật `smooth_transitions`
3. Điều chỉnh `min_char_duration` và `max_char_duration`


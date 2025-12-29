# Cải thiện Color Tracking và Timestamp Detection

## Tổng quan

Đã cải thiện hệ thống tracking màu sắc và xác định timestamp để tăng độ chính xác khi tạo phụ đề karaoke.

## Các cải thiện chính

### 1. Cải thiện Mapping Ký tự với Bounding Boxes

**Vấn đề cũ:**
- Chia đều text cho các boxes không dựa trên vị trí thực tế
- Không xét đến thứ tự từ trái sang phải

**Giải pháp:**
- Sắp xếp boxes theo vị trí X (từ trái sang phải)
- Map text với boxes dựa trên vị trí thực tế
- Ưu tiên chia theo từ nếu số từ khớp với số boxes

**Kết quả:**
- Mỗi ký tự được map chính xác với box tương ứng
- Tracking màu chính xác hơn cho từng ký tự

### 2. Smoothing cho Highlight Detection

**Vấn đề cũ:**
- Highlight detection nhảy nhót giữa các frame
- Không xác nhận qua nhiều frame

**Giải pháp:**
- Thêm smoothing: xác nhận highlight qua nhiều frame
- Chỉ thay đổi trạng thái nếu có đủ frame xác nhận
- Giảm false positive và false negative

**Cấu hình:**
```yaml
color_tracking:
  enable_smoothing: true
  smoothing_confirm_frames: 2  # Số frame cần xác nhận
```

**Kết quả:**
- Highlight detection ổn định hơn
- Giảm nhảy nhót giữa các frame

### 3. Adaptive Color Detection

**Vấn đề cũ:**
- Threshold cố định, không linh hoạt
- Khó phát hiện màu sáng hoặc tối

**Giải pháp:**
- Adaptive threshold: điều chỉnh theo độ sáng của màu
- Cho phép linh hoạt hơn với Saturation và Value
- Xét cả độ tương đồng tổng thể (Hue, Saturation, Value)

**Kết quả:**
- Phát hiện highlight tốt hơn với nhiều loại màu
- Tự động điều chỉnh theo điều kiện ánh sáng

### 4. Cải thiện Timestamp Detection

**Vấn đề cũ:**
- Timestamp không chính xác, đặc biệt ở đầu và cuối highlight
- Không xét đến frame trước/sau

**Giải pháp:**
- Interpolation: kiểm tra frame trước/sau để tìm start/end chính xác
- Tăng confidence dựa trên tỷ lệ highlight frames
- Xử lý tốt hơn các edge cases

**Cấu hình:**
```yaml
timestamp:
  use_interpolation: true
  interpolation_lookahead: 1  # Số frame để kiểm tra
```

**Kết quả:**
- Timestamp chính xác hơn, đặc biệt ở đầu và cuối từ
- Confidence score phản ánh đúng độ tin cậy

### 5. Cải thiện Smoothing cho Highlight States

**Vấn đề cũ:**
- Highlight states có thể nhảy nhót giữa các frame

**Giải pháp:**
- Smoothing cuối cùng: xác nhận thay đổi qua nhiều frame
- Chỉ giữ trạng thái nếu có đủ xác nhận từ các frame xung quanh

**Kết quả:**
- Highlight states ổn định và mượt mà hơn

## Cách sử dụng

### Cấu hình cơ bản

File `config.yaml` đã được cập nhật với các tùy chọn mới:

```yaml
color_tracking:
  enable_smoothing: true
  smoothing_confirm_frames: 2

timestamp:
  use_interpolation: true
  interpolation_lookahead: 1
```

### Tùy chỉnh

#### Điều chỉnh độ nhạy highlight detection:

```yaml
color_tracking:
  hue_threshold: 15  # Giảm = chặt chẽ hơn, tăng = lỏng hơn
  saturation_threshold: 50  # Giảm = nhạy hơn
  value_threshold: 100  # Giảm = nhạy hơn
```

#### Điều chỉnh smoothing:

```yaml
color_tracking:
  smoothing_confirm_frames: 2  # Tăng = ổn định hơn nhưng phản ứng chậm hơn
```

#### Điều chỉnh timestamp:

```yaml
timestamp:
  min_highlight_frames: 2  # Số frame tối thiểu để xác nhận highlight
  interpolation_lookahead: 1  # Số frame để kiểm tra khi interpolation
```

## So sánh trước và sau

### Trước khi cải thiện:
- Highlight detection nhảy nhót
- Timestamp không chính xác, đặc biệt ở đầu/cuối từ
- Mapping ký tự với boxes không chính xác
- Threshold cố định, không linh hoạt

### Sau khi cải thiện:
- Highlight detection ổn định và mượt mà
- Timestamp chính xác hơn với interpolation
- Mapping chính xác dựa trên vị trí thực tế
- Adaptive threshold tự động điều chỉnh

## Troubleshooting

### Highlight không được phát hiện

1. **Kiểm tra màu highlight trong config:**
   ```yaml
   highlight_color: [0, 255, 255]  # RGB format
   ```

2. **Giảm threshold:**
   ```yaml
   hue_threshold: 20  # Tăng từ 15 lên 20
   saturation_threshold: 40  # Giảm từ 50 xuống 40
   ```

3. **Tắt smoothing tạm thời để debug:**
   ```yaml
   enable_smoothing: false
   ```

### Timestamp vẫn không chính xác

1. **Tăng interpolation_lookahead:**
   ```yaml
   interpolation_lookahead: 2  # Tăng từ 1 lên 2
   ```

2. **Giảm min_highlight_frames:**
   ```yaml
   min_highlight_frames: 1  # Giảm từ 2 xuống 1
   ```

3. **Kiểm tra FPS:**
   - FPS cao hơn = timestamp chính xác hơn
   - Đảm bảo `target_fps: 30` trong config

### Highlight bị nhảy nhót

1. **Tăng smoothing_confirm_frames:**
   ```yaml
   smoothing_confirm_frames: 3  # Tăng từ 2 lên 3
   ```

2. **Kiểm tra chất lượng video:**
   - Video chất lượng cao = tracking tốt hơn
   - Đảm bảo video không bị mờ hoặc nhiễu

## Khuyến nghị

1. **Luôn bật smoothing** để có kết quả ổn định
2. **Sử dụng interpolation** để timestamp chính xác hơn
3. **Điều chỉnh threshold** dựa trên video cụ thể
4. **Kiểm tra kết quả** với `--verbose` để xem chi tiết

## Tham khảo

- `config.yaml`: File cấu hình đầy đủ
- `src/color_tracker.py`: Implementation chi tiết
- `src/timestamp_detector.py`: Timestamp detection logic


# Xử lý Lặp Từ/Dòng với 30 FPS

## Vấn đề

Khi sử dụng **30 FPS** để tracking timestamp chính xác, sẽ xảy ra hiện tượng:
- **Nhiều frame liên tiếp có cùng text** (do video karaoke text không thay đổi nhanh)
- PaddleOCR nhận diện lại cùng một text nhiều lần
- Dẫn đến **lặp từ/dòng** trong kết quả

**Ví dụ:**
```
Frame 0:  "Anh nhớ ra"
Frame 1:  "Anh nhớ ra"  ← Trùng lặp
Frame 2:  "Anh nhớ ra"  ← Trùng lặp
Frame 3:  "Anh nhớ ra"  ← Trùng lặp
...
Frame 30: "những ngày xưa"
Frame 31: "những ngày xưa"  ← Trùng lặp
```

## Giải pháp

Hệ thống đã được cải thiện với **2 lớp xử lý**:

### 1. Deduplication ở OCR Level

**Mục đích:** Loại bỏ frame trùng lặp ngay từ đầu

**Cách hoạt động:**
- Quét qua tất cả frames
- Với mỗi đoạn text giống nhau liên tiếp:
  - **Giữ lại frame đầu tiên** (để có start_time)
  - **Giữ lại frame cuối cùng** (để có end_time)
  - **Bỏ qua các frame ở giữa**

**Ví dụ:**
```
Trước deduplication:
  Frame 0:  "Anh nhớ ra"
  Frame 1:  "Anh nhớ ra"  ← Bỏ qua
  Frame 2:  "Anh nhớ ra"  ← Bỏ qua
  Frame 3:  "Anh nhớ ra"  ← Bỏ qua
  Frame 4:  "Anh nhớ ra"  ← Giữ lại (frame cuối)

Sau deduplication:
  Frame 0:  "Anh nhớ ra"  ← Giữ lại (frame đầu)
  Frame 4:  "Anh nhớ ra"  ← Giữ lại (frame cuối)
```

**Lợi ích:**
- Giảm số lượng frame cần xử lý
- Vẫn giữ lại thông tin timestamp (start và end)
- Giảm lặp từ/dòng

**Cấu hình:**
```yaml
ocr:
  enable_deduplication: true
  dedup_similarity_threshold: 0.95  # 95% giống nhau = trùng lặp
```

### 2. Merge Segments ở Timestamp Level

**Mục đích:** Merge các segment có text giống nhau nếu chúng gần nhau

**Cách hoạt động:**
- Sau khi group frames thành segments
- Tìm các segment có text giống nhau
- Nếu chúng gần nhau (cách nhau ≤ 5 frames):
  - **Merge thành một segment duy nhất**
  - Mở rộng frames và end_time

**Ví dụ:**
```
Trước merge:
  Segment 1: "Anh nhớ ra", frames=[0-4]
  Segment 2: "Anh nhớ ra", frames=[6-8]  ← Gần nhau, text giống
  Segment 3: "những ngày xưa", frames=[10-15]

Sau merge:
  Segment 1: "Anh nhớ ra", frames=[0-8]  ← Đã merge
  Segment 2: "những ngày xưa", frames=[10-15]
```

**Lợi ích:**
- Xử lý trường hợp có frame rỗng giữa các segment giống nhau
- Đảm bảo mỗi text chỉ xuất hiện một lần
- Vẫn giữ timestamp chính xác

**Cấu hình:**
```yaml
timestamp:
  merge_segments: true
  segment_merge_similarity: 0.95  # 95% giống nhau = merge
  segment_merge_max_gap: 5  # Cách nhau ≤ 5 frames = gần nhau
```

## So sánh Trước và Sau

### Trước khi cải thiện:

**Input (30 FPS):**
```
Frame 0-29:  "Anh nhớ ra"  (30 frames giống nhau)
Frame 30-59: "những ngày xưa"  (30 frames giống nhau)
```

**Output (có lặp):**
```
Segment 1: "Anh nhớ ra", frames=[0-29]
Segment 2: "Anh nhớ ra", frames=[30]  ← Lặp lại
Segment 3: "những ngày xưa", frames=[31-59]
```

**File ASS (có lặp):**
```
Dialogue: 0,0:00:00.00,0:00:01.00,Karaoke,,0,0,0,,{\K100}Anh nhớ ra
Dialogue: 0,0:00:01.00,0:00:01.03,Karaoke,,0,0,0,,{\K3}Anh nhớ ra  ← Lặp lại
Dialogue: 0,0:00:01.03,0:00:02.00,Karaoke,,0,0,0,,{\K97}những ngày xưa
```

### Sau khi cải thiện:

**Input (30 FPS):**
```
Frame 0-29:  "Anh nhớ ra"  (30 frames giống nhau)
Frame 30-59: "những ngày xưa"  (30 frames giống nhau)
```

**Sau deduplication:**
```
Frame 0:  "Anh nhớ ra"  ← Giữ lại (đầu)
Frame 29: "Anh nhớ ra"  ← Giữ lại (cuối)
Frame 30: "những ngày xưa"  ← Giữ lại (đầu)
Frame 59: "những ngày xưa"  ← Giữ lại (cuối)
```

**Sau merge segments:**
```
Segment 1: "Anh nhớ ra", frames=[0, 29]  ← Đã merge
Segment 2: "những ngày xưa", frames=[30, 59]  ← Đã merge
```

**File ASS (không lặp):**
```
Dialogue: 0,0:00:00.00,0:00:01.00,Karaoke,,0,0,0,,{\K100}Anh nhớ ra
Dialogue: 0,0:00:01.00,0:00:02.00,Karaoke,,0,0,0,,{\K100}những ngày xưa
```

## Cấu hình Tối ưu cho 30 FPS

### Cấu hình Khuyến nghị:

```yaml
# Video Processing
video:
  target_fps: 30  # 30 FPS để timestamp chính xác

# OCR Settings
ocr:
  enable_deduplication: true
  dedup_similarity_threshold: 0.95  # 95% giống nhau = trùng lặp
  
# Timestamp Detection
timestamp:
  merge_segments: true
  segment_merge_similarity: 0.95
  segment_merge_max_gap: 5  # Cho phép gap nhỏ (do deduplication)
```

### Điều chỉnh theo Video:

#### Nếu vẫn còn lặp từ:

1. **Tăng dedup_similarity_threshold:**
   ```yaml
   dedup_similarity_threshold: 0.98  # Từ 0.95 lên 0.98 (chặt chẽ hơn)
   ```

2. **Giảm segment_merge_max_gap:**
   ```yaml
   segment_merge_max_gap: 3  # Từ 5 xuống 3 (chặt chẽ hơn)
   ```

#### Nếu mất mất text (bỏ sót):

1. **Giảm dedup_similarity_threshold:**
   ```yaml
   dedup_similarity_threshold: 0.90  # Từ 0.95 xuống 0.90 (lỏng hơn)
   ```

2. **Tăng segment_merge_max_gap:**
   ```yaml
   segment_merge_max_gap: 10  # Từ 5 lên 10 (lỏng hơn)
   ```

## Kết quả

### Lợi ích:

✅ **Giảm lặp từ/dòng** - Mỗi text chỉ xuất hiện một lần  
✅ **Giữ timestamp chính xác** - Vẫn có start_time và end_time chính xác  
✅ **Giảm số lượng frame** - Xử lý nhanh hơn  
✅ **Tương thích với 30 FPS** - Có thể dùng 30 FPS mà không lo lặp  

### Trade-off:

⚠️ **Có thể mất một số frame** - Nhưng không ảnh hưởng đến timestamp vì đã giữ frame đầu và cuối  
⚠️ **Cần điều chỉnh threshold** - Tùy theo video cụ thể  

## Troubleshooting

### Vẫn còn lặp từ/dòng

1. **Kiểm tra log:**
   ```bash
   python main.py --input video.mp4 --output subtitle.ass --verbose
   ```
   Xem số frame trước và sau deduplication

2. **Tăng threshold:**
   ```yaml
   dedup_similarity_threshold: 0.98
   segment_merge_similarity: 0.98
   ```

3. **Kiểm tra text có thực sự giống nhau không:**
   - Có thể có khoảng trắng thừa
   - Có thể có ký tự đặc biệt khác nhau

### Mất mất text (bỏ sót)

1. **Giảm threshold:**
   ```yaml
   dedup_similarity_threshold: 0.90
   segment_merge_similarity: 0.90
   ```

2. **Tắt merge segments tạm thời:**
   ```yaml
   merge_segments: false
   ```

3. **Kiểm tra xem text có thay đổi nhỏ không:**
   - Có thể OCR nhận diện hơi khác nhau giữa các frame
   - Cần điều chỉnh threshold phù hợp

### Timestamp không chính xác

1. **Đảm bảo giữ lại frame đầu và cuối:**
   - Deduplication đã được thiết kế để giữ frame đầu và cuối
   - Kiểm tra log để xác nhận

2. **Kiểm tra FPS:**
   ```yaml
   target_fps: 30  # Đảm bảo đúng FPS
   ```

## Khuyến nghị

1. **Luôn bật deduplication** khi dùng 30 FPS
2. **Bật merge segments** để xử lý tốt hơn
3. **Điều chỉnh threshold** dựa trên video cụ thể
4. **Kiểm tra kết quả** với `--verbose` để debug

## Tham khảo

- `docs/COLOR_TRACKING_EXPLAINED.md`: Giải thích chi tiết color tracking
- `docs/SPELLING_CORRECTION_GUIDE.md`: Hướng dẫn sửa lỗi chính tả
- `config.yaml`: File cấu hình đầy đủ


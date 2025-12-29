# Tối ưu Bộ nhớ cho Video Lớn

## Vấn đề

Khi xử lý video lớn hoặc dài, có thể gặp lỗi **Out of Memory**:
```
OpenCV error: Failed to allocate 6220800 bytes
```

## Nguyên nhân

1. **Video quá lớn**: Độ phân giải cao (4K, 1080p)
2. **Video quá dài**: Nhiều frame cần xử lý
3. **FPS cao**: 30 FPS = nhiều frame hơn
4. **Load tất cả frames**: Tất cả frames được load vào memory cùng lúc

## Giải pháp

### 1. Giảm Độ phân giải (Resize)

**Cách 1: Sử dụng resize_ratio**

```yaml
video:
  resize_ratio: 0.7  # Giảm 30% (0.7 = 70% kích thước gốc)
```

**Cách 2: Giới hạn kích thước tối đa**

```yaml
video:
  max_width: 1920   # Giới hạn chiều rộng 1920px
  max_height: 1080  # Giới hạn chiều cao 1080px
```

**Ví dụ:**
```
Video gốc: 3840x2160 (4K)
Sau resize: 1920x1080 (Full HD)
→ Giảm 75% memory!
```

### 2. Giảm FPS

```yaml
video:
  target_fps: 20  # Giảm từ 30 xuống 20
```

**Lợi ích:**
- Giảm số lượng frame cần xử lý
- Vẫn đủ để tracking timestamp chính xác
- Giảm memory đáng kể

### 3. Kết hợp Cả hai

```yaml
video:
  target_fps: 20
  max_width: 1920
  max_height: 1080
  # Hoặc
  resize_ratio: 0.7
```

## Cấu hình Khuyến nghị

### Video 4K (3840x2160):

```yaml
video:
  target_fps: 25
  max_width: 1920
  max_height: 1080
  # Hoặc
  resize_ratio: 0.5  # Giảm 50%
```

### Video Full HD (1920x1080):

```yaml
video:
  target_fps: 25
  resize_ratio: 0.8  # Giảm 20% (vẫn đủ rõ)
```

### Video HD (1280x720):

```yaml
video:
  target_fps: 30
  # Không cần resize
```

## Trade-off

### Resize:

✅ **Giảm memory** - Có thể xử lý video lớn hơn  
⚠️ **Giảm chất lượng** - OCR có thể kém chính xác hơn  
✅ **Vẫn đủ rõ** - 70-80% kích thước gốc thường đủ  

### Giảm FPS:

✅ **Giảm memory** - Ít frame hơn  
⚠️ **Timestamp ít chính xác** - Nhưng vẫn đủ tốt với 20-25 FPS  
✅ **Nhanh hơn** - Xử lý nhanh hơn  

## Ví dụ Cụ thể

### Trước khi tối ưu:

```yaml
video:
  target_fps: 30
  # Không resize
```

**Memory sử dụng:**
- Video 4K, 5 phút, 30 FPS
- Frames: 5 * 60 * 30 = 9,000 frames
- Memory: 9,000 * 3840 * 2160 * 3 bytes ≈ 223 GB ❌

### Sau khi tối ưu:

```yaml
video:
  target_fps: 25
  resize_ratio: 0.5
```

**Memory sử dụng:**
- Video 4K → 1920x1080 (resize 0.5)
- Frames: 5 * 60 * 25 = 7,500 frames
- Memory: 7,500 * 1920 * 1080 * 3 bytes ≈ 46 GB ✅

## Troubleshooting

### Vẫn gặp Out of Memory

1. **Giảm resize_ratio:**
   ```yaml
   resize_ratio: 0.5  # Giảm 50%
   ```

2. **Giảm target_fps:**
   ```yaml
   target_fps: 20  # Hoặc 15
   ```

3. **Kết hợp cả hai:**
   ```yaml
   target_fps: 20
   resize_ratio: 0.5
   ```

4. **Kiểm tra RAM:**
   - Đảm bảo có đủ RAM
   - Đóng các ứng dụng khác

### OCR kém chính xác sau resize

1. **Tăng resize_ratio:**
   ```yaml
   resize_ratio: 0.8  # Từ 0.5 lên 0.8
   ```

2. **Chỉ resize nếu cần:**
   - Video HD (1280x720) không cần resize
   - Video Full HD có thể resize nhẹ (0.8-0.9)

## Best Practices

1. **Bắt đầu với resize nhẹ:**
   - `resize_ratio: 0.8` hoặc `max_width: 1920`
   - Tăng dần nếu cần

2. **Giảm FPS vừa phải:**
   - 20-25 FPS thường đủ
   - Không giảm xuống dưới 15 FPS

3. **Kiểm tra kết quả:**
   - So sánh kết quả trước và sau
   - Điều chỉnh nếu cần

4. **Sử dụng lyrics correction:**
   - Bù đắp cho độ chính xác OCR giảm
   - Vẫn có kết quả tốt

## Tham khảo

- `config.yaml`: File cấu hình đầy đủ
- `src/video_processor.py`: Implementation chi tiết


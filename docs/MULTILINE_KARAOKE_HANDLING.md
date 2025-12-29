# Xử lý Karaoke Nhiều Dòng

## Vấn đề

Trong video karaoke thường có **2 dòng** (dòng trên và dòng dưới):
- Khi dòng trên chạy hết → dòng dưới bắt đầu chạy
- Dòng trên thay đổi text mới
- PaddleOCR có thể nhận diện **cả 2 dòng cùng lúc**

**Ví dụ:**
```
Frame 1: "Dòng trên" + "Dòng dưới"  (cả 2 dòng)
Frame 2: "Dòng trên" + "Dòng dưới"  (cả 2 dòng) - lặp lại
Frame 3: "Dòng trên mới" + "Dòng dưới"  (dòng trên thay đổi)
```

**Vấn đề:**
- Nếu join tất cả text lại: "Dòng trên Dòng dưới"
- Khi dòng trên thay đổi: "Dòng trên mới Dòng dưới"
- So sánh: "Dòng trên Dòng dưới" vs "Dòng trên mới Dòng dưới" → Không giống nhau
- Nhưng nếu cả 2 dòng không thay đổi → **Lặp lại**

## Giải pháp

Hệ thống đã được cải thiện để **xử lý riêng từng dòng**:

### 1. Tách Text theo Dòng

**Cách hoạt động:**
- PaddleOCR trả về từng dòng riêng biệt (mỗi box là một dòng)
- Sắp xếp các dòng theo vị trí Y (từ trên xuống dưới)
- Lưu từng dòng riêng biệt trong `text_lines`

**Code:**
```python
# Sắp xếp các dòng theo vị trí Y
text_lines.sort(key=lambda x: x["center_y"])

# Lưu từng dòng riêng biệt
text_lines = ["Dòng trên", "Dòng dưới"]
```

### 2. So sánh theo Từng Dòng

**Cách hoạt động:**
- Khi so sánh 2 frame, so sánh **từng dòng riêng biệt**
- Chỉ coi là giống nhau nếu **tất cả các dòng đều giống nhau**

**Ví dụ:**
```
Frame 1: ["Dòng trên", "Dòng dưới"]
Frame 2: ["Dòng trên", "Dòng dưới"]  → Giống nhau (cả 2 dòng giống)

Frame 3: ["Dòng trên mới", "Dòng dưới"]
Frame 4: ["Dòng trên mới", "Dòng dưới"]  → Giống nhau

So sánh Frame 2 vs Frame 3:
  Dòng 1: "Dòng trên" vs "Dòng trên mới" → Khác nhau
  → Không giống nhau → Không bị deduplication
```

### 3. Deduplication Thông minh

**Cách hoạt động:**
- So sánh từng dòng riêng biệt
- Chỉ giữ frame đầu và frame cuối của mỗi đoạn text giống nhau
- Tránh lặp dòng khi cả 2 dòng không thay đổi

**Ví dụ:**
```
Frame 0-29: ["Dòng trên", "Dòng dưới"]  (30 frames giống nhau)
→ Giữ lại: Frame 0 (đầu) và Frame 29 (cuối)

Frame 30-59: ["Dòng trên mới", "Dòng dưới"]  (30 frames giống nhau)
→ Giữ lại: Frame 30 (đầu) và Frame 59 (cuối)
```

## So sánh Trước và Sau

### Trước khi cải thiện:

**Input:**
```
Frame 0: "Dòng trên" + "Dòng dưới"
Frame 1: "Dòng trên" + "Dòng dưới"  ← Lặp lại
Frame 2: "Dòng trên" + "Dòng dưới"  ← Lặp lại
Frame 3: "Dòng trên mới" + "Dòng dưới"
```

**Xử lý:**
- Join tất cả: "Dòng trên Dòng dưới"
- So sánh full text → Có thể bỏ sót hoặc lặp lại

**Output (có lặp):**
```
Segment 1: "Dòng trên Dòng dưới"
Segment 2: "Dòng trên Dòng dưới"  ← Lặp lại
Segment 3: "Dòng trên mới Dòng dưới"
```

### Sau khi cải thiện:

**Input:**
```
Frame 0: ["Dòng trên", "Dòng dưới"]
Frame 1: ["Dòng trên", "Dòng dưới"]  ← Lặp lại
Frame 2: ["Dòng trên", "Dòng dưới"]  ← Lặp lại
Frame 3: ["Dòng trên mới", "Dòng dưới"]
```

**Xử lý:**
- Tách riêng từng dòng: `["Dòng trên", "Dòng dưới"]`
- So sánh từng dòng riêng biệt
- Deduplication: Giữ Frame 0 và Frame 2

**Output (không lặp):**
```
Segment 1: "Dòng trên Dòng dưới" (frames 0-2)
Segment 2: "Dòng trên mới Dòng dưới" (frame 3)
```

## Cấu trúc Dữ liệu

### OCR Result:

```python
{
    "frame_num": 0,
    "timestamp": 0.0,
    "text": "Dòng trên Dòng dưới",  # Full text (join các dòng)
    "text_lines": ["Dòng trên", "Dòng dưới"],  # Từng dòng riêng biệt
    "boxes": [box1, box2],  # Boxes cho từng dòng
    "line_boxes": [box1, box2],  # Boxes theo từng dòng
    "confidences": [0.95, 0.92],
    "char_positions": [(x1, y1), (x2, y2)]
}
```

### So sánh Frames:

```python
def compare_frames(frame1, frame2):
    lines1 = frame1.get("text_lines", [])
    lines2 = frame2.get("text_lines", [])
    
    # So sánh từng dòng
    for line1, line2 in zip(lines1, lines2):
        if similarity(line1, line2) < threshold:
            return False  # Khác nhau
    return True  # Giống nhau
```

## Lợi ích

✅ **Tránh lặp dòng** - Xử lý riêng từng dòng  
✅ **Phát hiện thay đổi chính xác** - Biết được dòng nào thay đổi  
✅ **Giữ timestamp chính xác** - Vẫn có start_time và end_time đúng  
✅ **Tương thích với nhiều dòng** - Hỗ trợ 2 dòng hoặc nhiều hơn  

## Cấu hình

Không cần cấu hình thêm, tính năng tự động bật khi có nhiều dòng:

```yaml
ocr:
  enable_deduplication: true
  dedup_similarity_threshold: 0.95  # Áp dụng cho từng dòng
```

## Ví dụ Cụ thể

### Video có 2 dòng:

**Frame 0-29:**
```
Dòng trên: "Anh nhớ ra"
Dòng dưới: "những ngày xưa"
```

**Frame 30-59:**
```
Dòng trên: "Khi em còn ở bên"  ← Thay đổi
Dòng dưới: "những ngày xưa"  ← Giữ nguyên
```

**Xử lý:**
1. Frame 0-29: `["Anh nhớ ra", "những ngày xưa"]` → Giữ Frame 0 và 29
2. Frame 30-59: `["Khi em còn ở bên", "những ngày xưa"]` → Giữ Frame 30 và 59
3. So sánh Frame 29 vs Frame 30:
   - Dòng 1: "Anh nhớ ra" vs "Khi em còn ở bên" → Khác nhau ✅
   - Dòng 2: "những ngày xưa" vs "những ngày xưa" → Giống nhau
   - → Không giống nhau → Không bị deduplication ✅

**Kết quả:**
- Không lặp dòng
- Phát hiện đúng khi dòng trên thay đổi
- Timestamp chính xác cho từng segment

## Troubleshooting

### Vẫn còn lặp dòng

1. **Kiểm tra xem có tách đúng dòng không:**
   ```python
   # Xem log với --verbose
   # Kiểm tra text_lines có đúng không
   ```

2. **Kiểm tra threshold:**
   ```yaml
   dedup_similarity_threshold: 0.98  # Tăng từ 0.95 lên 0.98
   ```

3. **Kiểm tra xem PaddleOCR có trả về đúng từng dòng không:**
   - Có thể cần điều chỉnh text_region để chỉ lấy vùng có text

### Mất mất dòng

1. **Kiểm tra xem có bị join nhầm không:**
   - Kiểm tra `text_lines` có đúng không
   - Có thể cần điều chỉnh logic sắp xếp theo Y

2. **Giảm threshold:**
   ```yaml
   dedup_similarity_threshold: 0.90  # Giảm từ 0.95 xuống 0.90
   ```

### Timestamp không chính xác

1. **Đảm bảo giữ lại frame đầu và cuối:**
   - Deduplication đã được thiết kế để giữ frame đầu và cuối
   - Kiểm tra log để xác nhận

2. **Kiểm tra FPS:**
   ```yaml
   target_fps: 30  # Đảm bảo đúng FPS
   ```

## Khuyến nghị

1. **Luôn bật deduplication** khi có nhiều dòng
2. **Kiểm tra kết quả** với `--verbose` để xem từng dòng
3. **Điều chỉnh threshold** nếu cần
4. **Kiểm tra text_region** để đảm bảo chỉ lấy vùng có text

## Tham khảo

- `docs/HIGH_FPS_DEDUPLICATION.md`: Xử lý lặp với 30 FPS
- `docs/COLOR_TRACKING_EXPLAINED.md`: Giải thích color tracking
- `config.yaml`: File cấu hình đầy đủ


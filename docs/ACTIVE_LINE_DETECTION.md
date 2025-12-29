# Xử lý Dòng Active trong Karaoke Nhiều Dòng

## Vấn đề

Trong video karaoke có nhiều dòng, **PaddleOCR detect cả 2 dòng cùng lúc** dù chỉ có 1 dòng đang chạy màu:

**Ví dụ:**
```
Frame 0-29: 
  - Dòng trên: Đang chạy màu (active) ✅
  - Dòng dưới: Chưa chạy màu (không active) ❌
  - PaddleOCR detect: ["Dòng trên", "Dòng dưới"] → "Dòng dưới" xuất hiện dù chưa chạy màu!

Frame 30-59:
  - Dòng trên: Thay đổi text mới, không chạy màu ❌
  - Dòng dưới: Bắt đầu chạy màu (active) ✅
  - PaddleOCR detect: ["Dòng trên mới", "Dòng dưới"] → "Dòng dưới" lại xuất hiện!
```

**Vấn đề:**
- Frame 0-29: "Dòng dưới" xuất hiện trong OCR result (dù chưa chạy màu)
- Frame 30-59: "Dòng dưới" lại xuất hiện trong OCR result (khi đang chạy màu)
- Khi tạo output, "Dòng dưới" sẽ xuất hiện **2 lần**:
  - Lần 1: Trong segment Frame 0-29 (dù chưa chạy màu!)
  - Lần 2: Trong segment Frame 30-59 (khi đang chạy màu)
- → **Lặp dòng dưới!**

## Giải pháp

Hệ thống đã được cải thiện để **chỉ xuất dòng đang active** (đang highlight):

### 1. Xác định Dòng Active (Đang Chạy Màu)

**Cách hoạt động:**
- Với mỗi dòng, đếm số ký tự được highlight (đang chạy màu)
- Dòng được coi là **active** nếu có ít nhất **30% ký tự được highlight**
- **QUAN TRỌNG:** Chỉ xuất dòng active, **BỎ QUA** dòng không active (dù có trong OCR result)

**Ví dụ:**
```
Frame 0-29:
  Dòng trên: "Anh nhớ ra" → 80% ký tự highlight → Active ✅ → XUẤT
  Dòng dưới: "những ngày xưa" → 0% ký tự highlight → Không active ❌ → KHÔNG XUẤT
→ Chỉ xuất: "Anh nhớ ra" (bỏ qua "những ngày xưa" dù có trong OCR)

Frame 30-59:
  Dòng trên: "Khi em còn ở bên" → 0% ký tự highlight → Không active ❌ → KHÔNG XUẤT
  Dòng dưới: "những ngày xưa" → 70% ký tự highlight → Active ✅ → XUẤT
→ Chỉ xuất: "những ngày xưa" (bỏ qua "Khi em còn ở bên" dù có trong OCR)
```

### 2. Xử lý Từng Dòng Riêng Biệt

**Cách hoạt động:**
- Tách riêng từng dòng và xử lý độc lập
- Mỗi dòng có segments riêng
- Chỉ merge segments của cùng một dòng

**Ví dụ:**
```
Dòng 1 (trên):
  Segment 1: "Anh nhớ ra" (frames 0-29)
  Segment 2: "Khi em còn ở bên" (frames 30-59)

Dòng 2 (dưới):
  Segment 1: "những ngày xưa" (frames 0-59)  ← Không bị lặp!
```

### 3. Tránh Lặp Dòng

**Cách hoạt động:**
- Chỉ xuất dòng khi nó đang active
- Khi dòng không active, không xuất (tránh lặp)
- Khi dòng chuyển từ không active sang active, tạo segment mới

**Ví dụ:**
```
Frame 0-29:
  Dòng trên: Active → Xuất "Anh nhớ ra"
  Dòng dưới: Không active → Không xuất

Frame 30-59:
  Dòng trên: Không active → Không xuất
  Dòng dưới: Active → Xuất "những ngày xưa"

Kết quả:
  - "Anh nhớ ra" chỉ xuất 1 lần ✅
  - "những ngày xưa" chỉ xuất 1 lần ✅
  - Không lặp dòng! ✅
```

## So sánh Trước và Sau

### Trước khi cải thiện:

**Input:**
```
Frame 0: ["Anh nhớ ra", "những ngày xưa"]
Frame 1: ["Anh nhớ ra", "những ngày xưa"]
Frame 2: ["Khi em còn ở bên", "những ngày xưa"]
```

**Xử lý:**
- Join tất cả: "Anh nhớ ra những ngày xưa"
- So sánh full text

**Output (có lặp):**
```
Segment 1: "Anh nhớ ra những ngày xưa"  ← Có "những ngày xưa"
Segment 2: "Khi em còn ở bên những ngày xưa"  ← Có "những ngày xưa" (lặp!)
```

### Sau khi cải thiện:

**Input:**
```
Frame 0: ["Anh nhớ ra", "những ngày xưa"]
  - Dòng trên: Active (highlight)
  - Dòng dưới: Không active
Frame 1: ["Anh nhớ ra", "những ngày xưa"]
  - Dòng trên: Active
  - Dòng dưới: Không active
Frame 2: ["Khi em còn ở bên", "những ngày xưa"]
  - Dòng trên: Không active
  - Dòng dưới: Active (highlight)
```

**Xử lý:**
- Chỉ xuất dòng active
- Tách riêng từng dòng

**Output (không lặp):**
```
Dòng trên:
  Segment 1: "Anh nhớ ra" (frames 0-1)

Dòng dưới:
  Segment 1: "những ngày xưa" (frames 2-59)  ← Chỉ xuất khi active
```

## Cấu hình

Tính năng tự động bật khi phát hiện nhiều dòng:

```yaml
timestamp:
  merge_segments: true
  segment_merge_similarity: 0.95
  segment_merge_max_gap: 5
```

**Ngưỡng highlight để coi là active:**
- Mặc định: **30%** ký tự được highlight
- Có thể điều chỉnh trong code nếu cần

## Ví dụ Cụ thể

### Video có 2 dòng:

**Frame 0-29:**
```
Dòng trên: "Anh nhớ ra" → 80% highlight → Active ✅
Dòng dưới: "những ngày xưa" → 0% highlight → Không active ❌
→ Xuất: "Anh nhớ ra"
```

**Frame 30-59:**
```
Dòng trên: "Khi em còn ở bên" → 0% highlight → Không active ❌
Dòng dưới: "những ngày xưa" → 70% highlight → Active ✅
→ Xuất: "những ngày xưa"
```

**Kết quả:**
- "Anh nhớ ra" chỉ xuất 1 lần (frames 0-29) ✅
- "những ngày xưa" chỉ xuất 1 lần (frames 30-59) ✅
- Không lặp dòng! ✅

## Lợi ích

✅ **Tránh lặp dòng** - Chỉ xuất dòng đang active  
✅ **Tự động phát hiện** - Không cần cấu hình  
✅ **Timestamp chính xác** - Mỗi dòng có timestamp riêng  
✅ **Tương thích với nhiều dòng** - Hỗ trợ 2 dòng hoặc nhiều hơn  

## Troubleshooting

### Vẫn còn lặp dòng

1. **Kiểm tra ngưỡng highlight:**
   - Mặc định: 30% ký tự highlight
   - Có thể cần giảm xuống 20% nếu highlight không rõ

2. **Kiểm tra color tracking:**
   - Đảm bảo highlight detection hoạt động đúng
   - Kiểm tra config `highlight_color`

3. **Kiểm tra log:**
   ```bash
   python main.py --input video.mp4 --output subtitle.ass --verbose
   ```
   Xem có phát hiện đúng dòng active không

### Mất mất dòng

1. **Kiểm tra ngưỡng highlight:**
   - Có thể quá cao (30%)
   - Thử giảm xuống 20% hoặc 10%

2. **Kiểm tra color tracking:**
   - Đảm bảo highlight detection hoạt động
   - Kiểm tra `hue_threshold`, `saturation_threshold`

### Dòng không được xuất

1. **Kiểm tra xem dòng có active không:**
   - Xem log với `--verbose`
   - Kiểm tra `is_highlighted` cho từng dòng

2. **Kiểm tra text_lines:**
   - Đảm bảo `text_lines` có đúng không
   - Kiểm tra OCR có nhận diện đúng từng dòng không

## Khuyến nghị

1. **Luôn bật merge_segments** để xử lý tốt hơn
2. **Kiểm tra kết quả** với `--verbose` để debug
3. **Điều chỉnh ngưỡng highlight** nếu cần (trong code)
4. **Kiểm tra color tracking** để đảm bảo highlight detection chính xác

## Tham khảo

- `docs/MULTILINE_KARAOKE_HANDLING.md`: Xử lý nhiều dòng
- `docs/COLOR_TRACKING_EXPLAINED.md`: Giải thích color tracking
- `docs/HIGH_FPS_DEDUPLICATION.md`: Xử lý lặp với 30 FPS
- `config.yaml`: File cấu hình đầy đủ


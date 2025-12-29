# Sửa Lỗi Lặp Lời Khi Chỉ Một Dòng Thay Đổi

## Vấn Đề

Khi karaoke có nhiều dòng, có thể xảy ra trường hợp:
- **Dòng trên** thay đổi: "Nỗi buồn là giọt sương" → "Hàng mi cong lung linh"
- **Dòng dưới** vẫn giữ nguyên: "đang rơi trên mắt em và anh" (vì chưa chạy hết màu)

**Vấn đề**: Cả 2 frame đều được giữ lại:
- Frame 1: "Nỗi buồn là giọt sương" + "đang rơi trên mắt em và anh" → Giữ lại
- Frame 2: "Hàng mi cong lung linh" + "đang rơi trên mắt em và anh" → Giữ lại (vì dòng trên khác)

→ **Kết quả**: Lời "đang rơi trên mắt em và anh" bị lặp lại 2 lần trong output.

## Giải Pháp

### Logic Mới: Loại Bỏ Frame Cũ Khi Có Dòng Giữ Nguyên

Khi một dòng thay đổi nhưng có dòng khác giữ nguyên:
1. **Loại bỏ frame trước đó** (frame cũ)
2. **Chỉ giữ lại frame mới** (frame hiện tại)

Điều này đảm bảo mỗi dòng chỉ xuất hiện 1 lần trong output.

### Ví Dụ

**Frame 1:**
- Dòng trên: "Nỗi buồn là giọt sương"
- Dòng dưới: "đang rơi trên mắt em và anh"
→ **Giữ lại** (frame đầu tiên)

**Frame 2:**
- Dòng trên: "Hàng mi cong lung linh" (KHÁC frame 1)
- Dòng dưới: "đang rơi trên mắt em và anh" (GIỐNG frame 1)
→ **Loại bỏ Frame 1, chỉ giữ Frame 2** (có dòng giữ nguyên)

**Frame 3:**
- Dòng trên: "Hàng mi cong lung linh" (GIỐNG frame 2)
- Dòng dưới: "đang rơi trên mắt em và anh" (GIỐNG frame 2)
→ **BỎ QUA** (tất cả dòng đều giống frame 2)

**Kết quả**: Chỉ còn Frame 2 trong output → Không còn lặp lời!

## Cải Thiện Code

### Logic So Sánh Theo Dòng

```python
# So sánh từng dòng
lines_changed = []  # True = dòng thay đổi, False = dòng giữ nguyên
for line1, line2 in zip(current_lines, prev_lines):
    similarity = SequenceMatcher(None, line1, line2).ratio()
    lines_changed.append(similarity < threshold)

any_line_changed = any(lines_changed)  # Có dòng nào thay đổi?
has_unchanged_line = any(not changed for changed in lines_changed)  # Có dòng nào giữ nguyên?

if any_line_changed and has_unchanged_line:
    # Có dòng thay đổi VÀ có dòng giữ nguyên
    # → Loại bỏ frame trước, chỉ giữ frame mới
    deduplicated.pop()  # Loại bỏ frame cũ
    deduplicated.append(current_frame)  # Giữ frame mới
```

### Điều Kiện Xử Lý

1. **Tất cả dòng đều giống** → Bỏ qua frame hiện tại (trùng lặp hoàn toàn)
2. **Có dòng thay đổi VÀ có dòng giữ nguyên** → Loại bỏ frame trước, chỉ giữ frame mới
3. **Có dòng thay đổi nhưng KHÔNG có dòng giữ nguyên** → Giữ cả 2 frame (cả 2 dòng đều thay đổi)

## Kết Quả

✅ **Trước**: 
- Frame 1: "Nỗi buồn là giọt sương" + "đang rơi trên mắt em và anh"
- Frame 2: "Hàng mi cong lung linh" + "đang rơi trên mắt em và anh"
- → Lời "đang rơi trên mắt em và anh" bị lặp lại 2 lần

✅ **Sau**: 
- Frame 2: "Hàng mi cong lung linh" + "đang rơi trên mắt em và anh"
- → Chỉ có 1 lần, không còn lặp lại

## Lưu Ý

1. **Threshold**: Sử dụng `dedup_similarity_threshold` (mặc định 0.95) để so sánh từng dòng
2. **Fallback**: Nếu không có thông tin về từng dòng (`text_lines`), sẽ so sánh full text như cũ
3. **Timestamp**: Frame mới sẽ có timestamp từ frame hiện tại, đảm bảo timestamp chính xác

## Testing

Để kiểm tra xem fix có hoạt động:

1. Chạy processing với video có nhiều dòng:
```bash
python main.py --input video.mp4 --output subtitle.ass
```

2. Kiểm tra log:
```
Deduplication: 1000 -> 120 frames (giảm 880 frame trùng lặp, 88%)
```

3. Kiểm tra file ASS output:
- Không còn lời bị lặp lại khi chỉ một dòng thay đổi
- Mỗi dòng chỉ xuất hiện 1 lần trong output
- Timestamp chính xác cho từng đoạn text

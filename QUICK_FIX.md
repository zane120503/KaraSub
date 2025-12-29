# Quick Fix - Giải Quyết Nhanh Các Vấn Đề

Hướng dẫn nhanh để giải quyết 2 vấn đề chính.

## ⚡ Giải Pháp Nhanh

### Vấn Đề 1: Sai Chính Tả và Lặp Lời

**Cách 1: Sử dụng file lyrics (Khuyến nghị)**

```bash
# 1. Chuẩn bị file lyrics.txt với lời chính xác
# 2. Chạy với --lyrics
python main.py --input video.mp4 --output subtitle.ass --lyrics lyrics.txt
```

**Cách 2: Cải thiện config tự động**

```bash
python fix_common_issues.py
```

Hoặc chỉnh thủ công trong `config.yaml`:

```yaml
ocr:
  dedup_similarity_threshold: 0.85  # Giảm từ 0.90 để loại bỏ nhiều frame trùng lặp

lyrics_correction:
  similarity_threshold: 0.65  # Giảm để match nhiều hơn
  context_window: 10  # Tăng để xem xét context lớn hơn
```

### Vấn Đề 2: Color Tracking Không Hoạt Động (0 transitions)

**Bước 1: Xác định màu highlight trong video**

```bash
# Chế độ tự động
python check_colors.py video.mp4 100

# Hoặc chế độ tương tác (khuyến nghị)
python check_colors.py video.mp4 --interactive
```

**Bước 2: Debug color tracking**

```bash
python debug_color_tracking.py video.mp4 100
```

**Bước 3: Cập nhật config.yaml**

Sau khi biết màu highlight, cập nhật:

```yaml
color_tracking:
  highlight_color: [255, 255, 0]  # Thay bằng màu RGB bạn tìm được
  hue_threshold: 25  # Tăng từ 15
  saturation_threshold: 30  # Giảm từ 50
  value_threshold: 80  # Giảm từ 100
```

**Bước 4: Chạy lại processing**

```bash
python main.py --input video.mp4 --output subtitle.ass
```

## 📋 Checklist

- [ ] Đã chạy `python fix_common_issues.py`?
- [ ] Đã xác định đúng màu highlight (chạy `check_colors.py`)?
- [ ] Đã cập nhật `highlight_color` trong config.yaml?
- [ ] Đã có file lyrics.txt để sửa lỗi chính tả?
- [ ] Đã chạy lại processing?

## 🔍 Kiểm Tra Kết Quả

Sau khi chạy, kiểm tra log:

✅ **Tốt**: 
```
Phát hiện 100+ lần thay đổi màu
Deduplication: 1000 -> 150 frames (giảm 850 frame, 85%)
```

❌ **Còn vấn đề**:
```
Phát hiện 0 lần thay đổi màu  # → Cần fix color tracking
Deduplication: 1000 -> 900 frames (giảm 100 frame, 10%)  # → Cần giảm threshold
```

## 📚 Xem Chi Tiết

Xem file `TROUBLESHOOTING_GUIDE.md` để biết giải pháp chi tiết hơn.


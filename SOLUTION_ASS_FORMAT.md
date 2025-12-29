# Giải Pháp: Cải Thiện Format ASS Output

## Vấn Đề

File output hiện tại không giống format file mẫu:
- File mẫu: Tách dòng trên/dưới thành dialogue riêng với style riêng
- File output: Gộp tất cả vào 1-2 dialogue dài

## Giải Pháp

Cần thực hiện 2 bước:

### Bước 1: Thêm `line_idx` vào char_timestamps

Trong `timestamp_detector.py`, khi tạo char_timestamps từ segments có `line_idx`, cần truyền `line_idx` vào:

```python
# Trong _detect_with_color_transitions hoặc _detect_simple
char_timestamps.append({
    "char": char,
    "start_time": start_time,
    "end_time": end_time,
    "duration": duration,
    "confidence": confidence,
    "line_idx": segment.get("line_idx", 0)  # Thêm line_idx
})
```

### Bước 2: Cải Thiện ASS Generator

ASS generator cần:
1. Nhóm char_timestamps theo `line_idx`
2. Tạo dialogue riêng cho mỗi dòng
3. Sử dụng style khác nhau cho dòng trên (line_idx=0) và dòng dưới (line_idx=1)

## Cách Thực Hiện

### 1. Cập nhật Config

Thêm vào `config.yaml`:
```yaml
ass:
  # Style cho dòng trên
  style_top_name: "Dòng trên"
  style_top_font: "UTM Alexander Icon"
  style_top_size: 75
  style_top_color: "&H000000FF"
  style_top_alignment: 1
  
  # Style cho dòng dưới
  style_bottom_name: "Dòng dưới"
  style_bottom_font: "UTM Alexander Icon"
  style_bottom_size: 75
  style_bottom_color: "&H000000FF"
  style_bottom_alignment: 3
```

### 2. Cập nhật Timestamp Detector

Thêm `line_idx` vào char_timestamps khi tạo từ segments.

### 3. Cập nhật ASS Generator

- Nhóm char_timestamps theo `line_idx`
- Tạo dialogue riêng cho mỗi dòng
- Sử dụng style tương ứng

## Kết Quả

Output sẽ có format:
```
Dialogue: 0,0:00:11.32,0:00:16.02,Dòng trên,,0,0,0,,{\K500} {\K52}Anh...
Dialogue: 0,0:00:19.39,0:00:24.35,Dòng dưới,,0,0,0,,{\K100} {\K49}Em...
```

Giống file mẫu!


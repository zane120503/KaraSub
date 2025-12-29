# Cải Thiện Format ASS Output

## Vấn Đề

File output hiện tại (`Karaoke-Anh-Nho-Ra.ass`) không giống format file mẫu (`subtitle.ass`):

**File mẫu:**
- Có nhiều style: "Dòng trên", "Dòng dưới", "t1", "t2", "t3"
- Mỗi dòng được tách riêng thành dialogue riêng với style riêng
- Format rõ ràng, dễ đọc

**File output hiện tại:**
- Chỉ có 1 style "Karaoke"
- Tất cả text gộp vào 1-2 dialogue dài
- Không tách dòng trên/dưới

## Giải Pháp

Cần cải thiện ASS generator để:
1. **Tách dòng trên/dưới** thành dialogue riêng
2. **Sử dụng style khác nhau** cho dòng trên/dưới
3. **Format giống file mẫu**

## Cách Thực Hiện

### 1. Thêm Styles Cho Dòng Trên/Dưới

Trong config.yaml, thêm:
```yaml
ass:
  # Style cho dòng trên
  style_top_name: "Dòng trên"
  style_top_font: "UTM Alexander Icon"
  style_top_size: 75
  style_top_color: "&H000000FF"  # Đỏ
  style_top_alignment: 1  # Top center
  
  # Style cho dòng dưới
  style_bottom_name: "Dòng dưới"
  style_bottom_font: "UTM Alexander Icon"
  style_bottom_size: 75
  style_bottom_color: "&H000000FF"  # Đỏ
  style_bottom_alignment: 3  # Bottom center
```

### 2. Cải Thiện ASS Generator

- Nhận thông tin về dòng từ char_timestamps (nếu có `line_idx`)
- Hoặc tự động phát hiện dòng dựa vào text_lines từ OCR
- Tách dialogue riêng cho mỗi dòng
- Sử dụng style tương ứng

### 3. Format Output

Mỗi dòng sẽ có dialogue riêng:
```
Dialogue: 0,0:00:11.32,0:00:16.02,Dòng trên,,0,0,0,,{\K500} {\K52}Anh {\K59}xa...
Dialogue: 0,0:00:19.39,0:00:24.35,Dòng dưới,,0,0,0,,{\K100} {\K49}Em {\K50}lâu...
```

## Lưu Ý

- Cần đảm bảo timestamp detector truyền `line_idx` vào char_timestamps
- Hoặc ASS generator tự động phát hiện dòng dựa vào text_lines từ OCR results


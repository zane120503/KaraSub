# Hướng Dẫn Giải Quyết Vấn Đề - KaraSub

Tài liệu này giúp bạn giải quyết các vấn đề phổ biến khi sử dụng KaraSub.

## 📋 Mục Lục

1. [Vấn Đề 1: Sai Chính Tả và Lặp Lời](#vấn-đề-1-sai-chính-tả-và-lặp-lời)
2. [Vấn Đề 2: Color Tracking Không Hoạt Động](#vấn-đề-2-color-tracking-không-hoạt-động)
3. [Các Vấn Đề Khác](#các-vấn-đề-khác)

---

## Vấn Đề 1: Sai Chính Tả và Lặp Lời

### Triệu Chứng

- Output có nhiều lỗi chính tả: "cham" thay vì "chạm", "dói" thay vì "đôi", "mói" thay vì "môi"
- Lời bị lặp lại nhiều lần trong file ASS
- LyricsCorrector không sửa được nhiều lỗi

### Nguyên Nhân

1. **OCR Model chưa đủ tốt**: PaddleOCR đang dùng model "latin" cho tiếng Việt, không phải model chuyên biệt
2. **Deduplication chưa hiệu quả**: Vẫn còn nhiều frame trùng lặp
3. **LyricsCorrector chưa đủ mạnh**: Cần file lyrics chính xác và thuật toán tốt hơn

### Giải Pháp

#### Giải Pháp 1: Sử Dụng File Lyrics (Khuyến Nghị)

**Bước 1**: Chuẩn bị file lyrics chính xác (file `.txt`)

```
Đôi tay chạm vào đôi mắt xa nhau là khi không còn
Đôi tay chạm vào đôi môi ngọt ngào
Đôi tay chạm vào ký ức đôi môi ngọt ngào
Đôi tay chạm vào ký ức đưa đường ngày nào
Đôi lúc anh cần hơi ấm đưa đường ngày nào
Đôi lúc anh cần hơi ấm chia đôi vòng tay êm đềm
Như vậy thôi chia đôi vòng tay êm đềm
...
```

**Bước 2**: Chạy với file lyrics

```bash
python main.py --input video.mp4 --output subtitle.ass --lyrics lyrics.txt
```

**Bước 3**: Điều chỉnh threshold trong config.yaml

```yaml
lyrics_correction:
  enabled: true
  lyrics_file: "lyrics.txt"
  similarity_threshold: 0.65  # Giảm từ 0.7 để match nhiều hơn
  context_window: 10  # Tăng từ 5 để xem xét context lớn hơn
```

#### Giải Pháp 2: Train Model OCR Tiếng Việt (Lâu Dài)

Đây là giải pháp tốt nhất nhưng mất nhiều thời gian. Xem hướng dẫn trong `../PaddleOCR/HUONG_DAN_TRAIN_TIENG_VIET.md`

#### Giải Pháp 3: Cải Thiện Deduplication

**Bước 1**: Điều chỉnh threshold trong config.yaml

```yaml
ocr:
  enable_deduplication: true
  dedup_similarity_threshold: 0.85  # Giảm từ 0.90 để loại bỏ nhiều frame trùng lặp hơn
```

**Bước 2**: Kiểm tra log để xem bao nhiêu frame bị loại bỏ

```
Deduplication: 1000 -> 100 frames (giảm 900 frame trùng lặp, 90.0%)
```

Nếu tỷ lệ thấp (< 50%), cần giảm threshold thêm.

#### Giải Pháp 4: Sử Dụng OCR Engine Khác

Thử VietOCR (chuyên cho tiếng Việt):

```yaml
ocr:
  engine: "vietocr"  # Thay vì "paddleocr"
  lang: "vi"
```

**Lưu ý**: Cần cài đặt VietOCR:
```bash
pip install vietocr torch torchvision
```

#### Giải Pháp 5: Post-Processing Thủ Công

Sau khi có file ASS, dùng text editor để sửa:
- Sử dụng Find & Replace
- Hoặc dùng script Python để sửa tự động

---

## Vấn Đề 2: Color Tracking Không Hoạt Động

### Triệu Chứng

- Log hiển thị: `"Phát hiện 0 lần thay đổi màu"`
- Timestamp bị sai hoặc không có timestamp chính xác
- File ASS không có hiệu ứng karaoke highlight

### Nguyên Nhân

1. **Màu highlight trong config không khớp với video**: 
   - Config mặc định: `highlight_color: [0, 255, 255]` (cyan)
   - Video có thể dùng màu khác (vàng, đỏ, xanh lá...)

2. **Threshold quá strict**: Ngưỡng phát hiện màu quá chặt
3. **Sau deduplication**: Các frame không liên tiếp nên không phát hiện transition

### Giải Pháp

#### Giải Pháp 1: Xác Định Màu Highlight Trong Video (QUAN TRỌNG NHẤT)

**Bước 1**: Dùng script để xem màu trong video

Tạo file `check_colors.py`:

```python
import cv2
import numpy as np
from pathlib import Path

def get_highlight_color_from_video(video_path, frame_num=100):
    """Lấy màu highlight từ một frame cụ thể"""
    cap = cv2.VideoCapture(video_path)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
    ret, frame = cap.read()
    
    if not ret:
        print("Không đọc được frame")
        return None
    
    # Chuyển BGR sang RGB
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    # Lấy màu tại một điểm (ví dụ: giữa màn hình, dưới cùng)
    h, w = frame.shape[:2]
    
    # Vùng chữ thường ở dưới cùng (bottom 30%)
    y = int(h * 0.85)
    x = int(w / 2)
    
    # Lấy màu tại điểm đó
    color_rgb = frame_rgb[y, x]
    
    print(f"Màu tại vị trí ({x}, {y}): RGB = {color_rgb}")
    print(f"Bạn có thể dùng màu này trong config.yaml:")
    print(f"  highlight_color: [{color_rgb[0]}, {color_rgb[1]}, {color_rgb[2]}]")
    
    cap.release()
    return color_rgb.tolist()

if __name__ == "__main__":
    import sys
    video_path = sys.argv[1] if len(sys.argv) > 1 else "video.mp4"
    frame_num = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    get_highlight_color_from_video(video_path, frame_num)
```

Chạy script:
```bash
python check_colors.py video.mp4 100
```

**Bước 2**: Cập nhật config.yaml với màu tìm được

```yaml
color_tracking:
  # Màu chữ mặc định (chưa highlight) - RGB format
  default_color: [255, 255, 255]  # Trắng
  # Màu chữ khi highlight (đang hát) - RGB format
  # THAY ĐỔI màu này theo màu trong video của bạn!
  highlight_color: [255, 255, 0]  # Vàng (ví dụ)
  # highlight_color: [255, 0, 0]  # Đỏ
  # highlight_color: [0, 255, 0]  # Xanh lá
  # highlight_color: [0, 255, 255]  # Cyan (mặc định)
```

#### Giải Pháp 2: Điều Chỉnh Threshold

Nếu đã xác định đúng màu nhưng vẫn không phát hiện, điều chỉnh threshold:

```yaml
color_tracking:
  # Giảm threshold để dễ phát hiện hơn
  hue_threshold: 25  # Tăng từ 15 lên 25 (cho phép độ lệch lớn hơn)
  saturation_threshold: 30  # Giảm từ 50 xuống 30 (màu nhạt hơn vẫn detect được)
  value_threshold: 80  # Giảm từ 100 xuống 80 (màu tối hơn vẫn detect được)
  
  # Hoặc dùng RGB thay vì HSV
  use_hsv: false  # Tắt HSV, dùng RGB
  color_threshold: 50  # Tăng từ 30 lên 50
```

#### Giải Pháp 3: Debug Color Tracking

Tạo script để xem color tracking hoạt động như thế nào:

```python
import cv2
import numpy as np
import sys
from src.color_tracker import ColorTracker
from src.utils import load_config

def debug_color_tracking(video_path, frame_num=100):
    """Debug color tracking trên một frame"""
    config = load_config("config.yaml")
    color_tracker = ColorTracker(config)
    
    cap = cv2.VideoCapture(video_path)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
    ret, frame = cap.read()
    
    if not ret:
        print("Không đọc được frame")
        return
    
    # Chuyển sang HSV
    frame_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    # Lấy một điểm ở vùng chữ
    h, w = frame.shape[:2]
    y = int(h * 0.85)
    x = int(w / 2)
    
    color_hsv = frame_hsv[y, x]
    color_rgb = frame_rgb[y, x]
    
    print(f"Frame {frame_num}, vị trí ({x}, {y}):")
    print(f"  RGB: {color_rgb}")
    print(f"  HSV: {color_hsv}")
    print(f"  Config highlight_color: {config['color_tracking']['highlight_color']}")
    
    # Kiểm tra xem có phải highlight không
    is_highlight = color_tracker._is_highlight_color(
        color_hsv.astype(np.uint8),
        color_rgb.astype(np.uint8)
    )
    
    print(f"  Is highlight: {is_highlight}")
    
    if not is_highlight:
        print("\n⚠️  Màu này KHÔNG được phát hiện là highlight!")
        print("💡 Thử điều chỉnh threshold hoặc highlight_color trong config.yaml")
    
    cap.release()

if __name__ == "__main__":
    video_path = sys.argv[1] if len(sys.argv) > 1 else "video.mp4"
    frame_num = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    debug_color_tracking(video_path, frame_num)
```

#### Giải Pháp 4: Sử Dụng Nhiều Màu Highlight

Nếu video dùng nhiều màu khác nhau cho highlight, cần cải thiện code để hỗ trợ nhiều màu (hiện tại chỉ hỗ trợ 1 màu).

Tạm thời, chọn màu phổ biến nhất và config nó.

#### Giải Pháp 5: Kiểm Tra Sau Deduplication

Sau khi deduplicate, các frame không còn liên tiếp nữa. Cần đảm bảo color_timeline vẫn đầy đủ.

**Kiểm tra**: Xem log có thông báo gì về color timeline không?

---

## Các Vấn Đề Khác

### Timestamp Bị Sai

**Nguyên nhân**: 
- FPS không đúng
- Color tracking không hoạt động → dùng fallback (chia đều)

**Giải pháp**:
1. Kiểm tra FPS trong video
2. Sửa FPS trong config nếu cần: `video.fps: 30`
3. Đảm bảo color tracking hoạt động đúng

### File ASS Không Hiển Thị Đúng

**Nguyên nhân**: 
- Font không có
- Màu không hiển thị đúng
- Format không đúng

**Giải pháp**:
1. Kiểm tra font trong config: `ass.font_name: "Arial"`
2. Kiểm tra màu: `ass.primary_color`, `ass.secondary_color`
3. Thử với video player khác (MPC-HC, VLC, PotPlayer)

### Out of Memory

**Nguyên nhân**: Video quá lớn

**Giải pháp**:
1. Giảm FPS: `video.target_fps: 10` (từ 15)
2. Giảm kích thước: `video.resize_ratio: 0.3` (từ 0.5)
3. Xử lý từng đoạn video nhỏ

---

## Checklist Khi Gặp Vấn Đề

- [ ] Đã xác định đúng màu highlight trong video?
- [ ] Config đúng màu highlight?
- [ ] Threshold không quá strict?
- [ ] Có file lyrics chính xác?
- [ ] LyricsCorrector đã được bật?
- [ ] Deduplication đã loại bỏ đủ frame?
- [ ] FPS được detect đúng?
- [ ] Color timeline có đủ frame?

---

## Liên Hệ và Hỗ Trợ

Nếu vẫn gặp vấn đề sau khi thử các giải pháp trên:
1. Kiểm tra log file để xem chi tiết lỗi
2. Cung cấp thông tin: video sample, config, log output
3. Tạo issue trên GitHub (nếu có)


# KaraSub - Hệ thống tự động tạo phụ đề karaoke từ video

## Mô tả

KaraSub là hệ thống tự động tạo file phụ đề `.ass` từ video karaoke có chạy chữ. Hệ thống phân tích video theo từng frame, nhận diện text và theo dõi sự thay đổi màu chữ để xác định timestamp chính xác cho từng chữ, sau đó xuất file `.ass` với hiệu ứng karaoke highlight.

## Tính năng

- ✅ Nhận diện text từ video karaoke bằng OCR
  - **PaddleOCR** (khuyến nghị): Hỗ trợ tốt tiếng Việt, có model sẵn
  - **VietOCR** (optional): Chuyên cho tiếng Việt
- ✅ Text post-processing cho tiếng Việt (normalize, fix errors)
- ✅ Tự động phát hiện vùng chữ (auto/fixed/bottom/ocr)
- ✅ Extract frames với FPS cao (25-30 FPS) để timestamp chính xác
- ✅ Theo dõi sự thay đổi màu chữ theo thời gian
- ✅ Xác định timestamp bắt đầu/kết thúc cho từng chữ
  - Công thức: `start_time = first_frame_highlight / fps`
  - Công thức: `end_time = last_frame_highlight / fps`
- ✅ Tự động tạo file `.ass` với karaoke highlight
  - Format: `{\K<duration_cs>}từ` (duration trong centiseconds)
- ✅ Hỗ trợ export file `.lrc` (Lyrics format)
  - Format: `[mm:ss.xx] lyric`
- ✅ Hỗ trợ GPU để tăng tốc xử lý

## Cài đặt

```bash
# Tạo virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Cài đặt dependencies
pip install -r requirements.txt
```

## Sử dụng

### 🖥️ Sử Dụng GUI (Khuyến Nghị)

Cách đơn giản nhất để sử dụng KaraSub:

**Windows:**
```cmd
run_gui.bat
```

**Hoặc chạy trực tiếp:**
```cmd
python gui.py
```

Xem [Hướng Dẫn Sử Dụng GUI](GUI_GUIDE.md) để biết chi tiết.

### 💻 Sử Dụng Command Line

#### Tạo file ASS (karaoke highlight)

```bash
python main.py --input video.mp4 --output subtitle.ass --format ass
```

#### Tạo file LRC

```bash
python main.py --input video.mp4 --output subtitle.lrc --format lrc
```

#### Tạo cả hai format

```bash
python main.py --input video.mp4 --output subtitle --format both
```

#### Tham số

- `--input, -i`: Đường dẫn file video (bắt buộc)
- `--output, -o`: Đường dẫn file output (mặc định: `output.ass`)
- `--format`: Format output - `ass`, `lrc`, hoặc `both` (mặc định: `ass`)
- `--config, -c`: Đường dẫn file config (mặc định: `config.yaml`)
- `--lyrics, -l`: Đường dẫn file lyrics để sửa lỗi chính tả (tùy chọn)
- `--lang`: Ngôn ngữ OCR (vi, en, ch)
- `--gpu`: Sử dụng GPU
- `--no-gpu`: Không sử dụng GPU

## Cấu trúc dự án

```
KaraSub/
├── src/                      # Source code chính
│   ├── video_processor.py    # Xử lý video, extract frames
│   ├── ocr_engine.py         # OCR engine (PaddleOCR/VietOCR)
│   ├── text_region_detector.py  # Phát hiện vùng chữ
│   ├── color_tracker.py      # Theo dõi thay đổi màu
│   ├── timestamp_detector.py # Tính timestamp cho từng chữ
│   ├── ass_generator.py      # Tạo file ASS
│   ├── lrc_generator.py      # Tạo file LRC
│   └── utils.py              # Utility functions
├── tests/                    # Unit tests
├── output/                   # Thư mục chứa file output
├── examples/                 # Video mẫu
└── config.yaml               # File cấu hình
```

## Công thức tính timestamp

Hệ thống tính timestamp cho từng chữ dựa trên frame number và FPS:

```
start_time(word) = first_frame_highlight / fps
end_time(word)   = last_frame_highlight / fps
duration = end_time - start_time
```

Sau đó chuyển đổi sang format:

- **ASS karaoke**: `{\K<duration_cs>}từ` (duration trong centiseconds, 1/100 giây)
- **LRC**: `[mm:ss.xx] lyric` (timestamp ở đầu dòng)

## Yêu cầu hệ thống

- Python 3.8+
- CUDA 12.1+ (cho GPU)
- cuDNN 8.x (cho GPU)
- NVIDIA GPU (khuyến nghị)

## License

MIT


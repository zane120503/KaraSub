# Hướng Dẫn Sử Dụng KaraSub GUI

## Giới Thiệu

KaraSub GUI là giao diện đồ họa đơn giản và trực quan để sử dụng hệ thống KaraSub mà không cần sử dụng command line.

## Cách Chạy GUI

### Windows

**Cách 1: Sử dụng Batch Script**
```cmd
run_gui.bat
```

**Cách 2: Sử dụng PowerShell**
```powershell
.\run_gui.ps1
```

**Cách 3: Chạy trực tiếp**
```cmd
python gui.py
```

### Linux/Mac

```bash
python gui.py
```

## Hướng Dẫn Sử Dụng

### 1. Chọn File Video

- Nhấn nút **"Chọn File..."** bên cạnh "Video Input"
- Chọn file video của bạn (hỗ trợ: .mp4, .avi, .mkv, .mov, .flv, .wmv)
- Đường dẫn file sẽ hiển thị trong ô input

### 2. Chọn File Lyrics (Tùy Chọn)

- **Bước 1**: Tích vào checkbox **"Sử dụng lyrics để sửa lỗi chính tả"**
- **Bước 2**: Nhấn nút **"Chọn File..."** để chọn file lyrics (.txt)
- File lyrics sẽ được sử dụng để tự động sửa lỗi chính tả trong quá trình OCR

**Lưu ý**: File lyrics phải là file text thuần (.txt) chứa lời bài hát, mỗi dòng một câu.

### 3. Chọn Thư Mục Output

- Nhấn nút **"Chọn Thư Mục..."** bên cạnh "Thư mục Output"
- Chọn thư mục nơi bạn muốn lưu file phụ đề
- Mặc định: thư mục `output` trong thư mục dự án

### 4. Cấu Hình Tùy Chọn

#### Format Output
- **ASS**: Chỉ tạo file .ass (khuyến nghị cho karaoke)
- **LRC**: Chỉ tạo file .lrc
- **Cả Hai**: Tạo cả file .ass và .lrc

#### Ngôn Ngữ OCR
- **Tiếng Việt**: Nhận diện tiếng Việt (khuyến nghị)
- **Tiếng Anh**: Nhận diện tiếng Anh
- **Tiếng Trung**: Nhận diện tiếng Trung

#### Sử dụng GPU
- Tích vào checkbox **"Sử dụng GPU"** để tăng tốc xử lý (khuyến nghị nếu có GPU NVIDIA)
- Bỏ tích nếu muốn sử dụng CPU (chậm hơn nhưng không cần GPU)

#### File Config
- Mặc định: `config.yaml`
- Có thể chọn file config khác bằng nút **"Chọn File..."**

### 5. Bắt Đầu Xử Lý

- Nhấn nút **"Bắt Đầu Xử Lý"** để bắt đầu
- Thanh progress bar sẽ hiển thị tiến trình
- Log output sẽ hiển thị chi tiết quá trình xử lý

## Theo Dõi Quá Trình Xử Lý

Trong cửa sổ **"Log Output"**, bạn sẽ thấy các thông tin:

- **Thông tin (màu đen)**: Các bước xử lý bình thường
- **Thành công (màu xanh)**: Các bước hoàn thành thành công
- **Cảnh báo (màu cam)**: Các cảnh báo không nghiêm trọng
- **Lỗi (màu đỏ)**: Các lỗi xảy ra

### Các Bước Xử Lý

1. **Khởi tạo các component**: Load OCR engine, video processor, etc.
2. **Xử lý video (extract frames)**: Trích xuất frames từ video
3. **Phát hiện vùng chữ**: Tự động phát hiện vùng có chữ trong video
4. **Nhận diện text (OCR)**: Nhận diện text từ các frames
5. **Sửa lỗi chính tả** (nếu có file lyrics): Sửa lỗi dựa trên file lyrics
6. **Theo dõi thay đổi màu chữ**: Theo dõi màu sắc để xác định timestamp
7. **Xác định timestamp**: Tính toán timestamp cho từng từ/chữ
8. **Tạo file output**: Tạo file .ass hoặc .lrc

## Kết Quả

Sau khi hoàn thành, bạn sẽ thấy:
- Thông báo **"Hoàn thành!"** trên thanh progress
- File phụ đề được lưu tại thư mục output đã chọn
- Tên file sẽ giống với tên file video (với extension .ass hoặc .lrc)

## Lưu Ý

- ⚠️ Quá trình xử lý có thể mất vài phút đến vài chục phút tùy vào độ dài video
- ⚠️ Không đóng cửa sổ GUI trong khi đang xử lý
- ⚠️ Đảm bảo có đủ dung lượng ổ đĩa cho file output
- 💡 Sử dụng GPU sẽ nhanh hơn đáng kể
- 💡 File lyrics giúp cải thiện độ chính xác OCR

## Troubleshooting

### GUI không mở được
- Kiểm tra Python đã được cài đặt: `python --version`
- Kiểm tra các thư viện đã được cài: `pip install -r requirements.txt`

### Lỗi "File video không tồn tại"
- Kiểm tra đường dẫn file video có đúng không
- Đảm bảo file video không bị hỏng

### Lỗi "File config không tồn tại"
- Đảm bảo file `config.yaml` tồn tại trong thư mục dự án
- Hoặc chọn file config khác bằng nút "Chọn File..."

### Lỗi OCR
- Kiểm tra GPU có được cài đặt đúng không
- Thử bỏ tích "Sử dụng GPU" để dùng CPU

### Process chạy quá chậm
- Sử dụng GPU nếu có
- Giảm FPS trong config.yaml (target_fps: 15)
- Giảm kích thước video trong config.yaml (resize_ratio: 0.5)


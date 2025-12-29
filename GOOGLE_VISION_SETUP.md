# Hướng Dẫn Sử Dụng Google Cloud Vision với KaraSub

## ⚠️ QUAN TRỌNG: Xung Đột Dependency

**Google Cloud Vision và PaddleOCR-GPU KHÔNG THỂ cài đặt cùng nhau** do xung đột protobuf:
- `paddlepaddle-gpu` yêu cầu `protobuf<=3.20.2`
- `google-cloud-vision` yêu cầu `protobuf>=4.0.0`

**Giải pháp:** Sử dụng **virtual environment riêng** cho Google Cloud Vision.

Xem chi tiết trong file `FIX_PROTOBUF_CONFLICT.md`.

## Tổng Quan

Google Cloud Vision là một OCR engine chất lượng cao, đặc biệt tốt cho tiếng Việt. Tuy nhiên, nó yêu cầu kết nối internet và có chi phí theo số lượng request.

## Cài Đặt

### 1. Tạo Virtual Environment Riêng (Khuyến Nghị)

**Windows (PowerShell):**
```powershell
.\setup_google_vision_env.ps1
```

**Hoặc thủ công:**
```bash
# Tạo venv riêng
python -m venv venv_google_vision
venv_google_vision\Scripts\activate

# Cài đặt Google Cloud Vision (KHÔNG cài paddlepaddle-gpu)
pip install google-cloud-vision>=3.0.0
pip install google-auth>=2.0.0
pip install opencv-python numpy Pillow pyyaml tqdm scikit-image scipy pysrt ffmpeg-python
```

### 2. Cài đặt thư viện (Nếu không dùng venv riêng - KHÔNG KHUYẾN NGHỊ)

⚠️ **Cảnh báo:** Sẽ gây xung đột với paddlepaddle-gpu!

```bash
pip install google-cloud-vision>=3.0.0
pip install google-auth>=2.0.0
```

Hoặc uncomment trong `requirements.txt`:
```txt
google-cloud-vision>=3.0.0
google-auth>=2.0.0
```

### 3. Tạo Google Cloud Project và bật API

1. Truy cập [Google Cloud Console](https://console.cloud.google.com/)
2. Tạo một project mới (hoặc chọn project hiện có)
3. Bật **Cloud Vision API**:
   - Vào **APIs & Services** > **Library**
   - Tìm "Cloud Vision API"
   - Click **Enable**

### 4. Tạo Service Account và Credentials

1. Vào **APIs & Services** > **Credentials**
2. Click **Create Credentials** > **Service Account**
3. Điền thông tin và tạo service account
4. Click vào service account vừa tạo
5. Vào tab **Keys** > **Add Key** > **Create new key**
6. Chọn **JSON** và download file credentials

### 5. Cấu hình Credentials

Có 2 cách:

#### Cách 1: Sử dụng Environment Variable (Khuyến nghị)

```bash
# Windows (PowerShell)
$env:GOOGLE_APPLICATION_CREDENTIALS="C:\path\to\credentials.json"

# Windows (CMD)
set GOOGLE_APPLICATION_CREDENTIALS=C:\path\to\credentials.json

# Linux/Mac
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/credentials.json"
```

#### Cách 2: Chỉ định trong config.yaml

```yaml
ocr:
  engine: "google_vision"
  google_credentials_path: "C:/path/to/credentials.json"
  google_batch_size: 16
```

## Sử Dụng

### 1. Activate Virtual Environment (Nếu dùng venv riêng)

```powershell
# Windows
.\venv_google_vision\Scripts\Activate.ps1

# Linux/Mac
source venv_google_vision/bin/activate
```

### 2. Cập nhật config.yaml

```yaml
ocr:
  engine: "google_vision"  # Thay đổi từ "paddleocr" sang "google_vision"
  lang: "vi"  # Tiếng Việt
  google_credentials_path: null  # null = dùng GOOGLE_APPLICATION_CREDENTIALS
  google_batch_size: 16  # Số frames mỗi batch (tối đa 16)
```

### 3. Chạy KaraSub

```bash
python main.py --input video.mp4 --output subtitle.ass
```

Hoặc qua GUI:
```bash
python gui.py
```

## Chi Phí

Google Cloud Vision có pricing như sau (tính đến 2024):

- **1,000 requests đầu tiên/tháng**: Miễn phí
- **Sau đó**: $1.50 cho mỗi 1,000 requests

**Ví dụ**: 
- Video 3 phút, 15 FPS = ~2,700 frames
- Chi phí: ~$4.05 (nếu vượt quá free tier)

**Lưu ý**: 
- Mỗi frame = 1 request
- Nên sử dụng `target_fps` thấp hơn (ví dụ: 10-15 FPS) để giảm chi phí
- Có thể kết hợp với PaddleOCR: dùng Google Vision cho frames khó, PaddleOCR cho frames thông thường

## So Sánh với PaddleOCR

| Tiêu chí | PaddleOCR | Google Cloud Vision |
|----------|-----------|---------------------|
| **Tốc độ** | ⚡ Nhanh (local) | 🐌 Chậm hơn (API) |
| **Chi phí** | ✅ Miễn phí | 💰 Trả phí |
| **Offline** | ✅ Có | ❌ Cần internet |
| **Chất lượng** | ✅ Tốt | ⭐⭐⭐ Rất tốt |
| **Tiếng Việt** | ✅ Hỗ trợ | ✅ Hỗ trợ tốt |

## Troubleshooting

### Lỗi: "Credentials not found"

**Giải pháp**: 
- Đảm bảo đã set `GOOGLE_APPLICATION_CREDENTIALS` environment variable
- Hoặc chỉ định `google_credentials_path` trong config.yaml
- Kiểm tra file credentials.json có tồn tại và hợp lệ

### Lỗi: "API not enabled"

**Giải pháp**: 
- Vào Google Cloud Console
- Bật Cloud Vision API cho project của bạn

### Lỗi: "Quota exceeded"

**Giải pháp**: 
- Kiểm tra quota trong Google Cloud Console
- Giảm `target_fps` trong config để xử lý ít frames hơn
- Chờ reset quota (thường là hàng tháng)

### Lỗi: "Rate limit exceeded"

**Giải pháp**: 
- Google Vision có rate limit
- Giảm `google_batch_size` trong config
- Thêm delay giữa các batch requests (cần modify code)

## Tối Ưu Chi Phí

1. **Giảm số lượng frames**:
   ```yaml
   video:
     target_fps: 10  # Thay vì 15-30
   ```

2. **Sử dụng hybrid approach** (cần modify code):
   - Dùng PaddleOCR cho frames thông thường
   - Dùng Google Vision cho frames có confidence thấp

3. **Batch processing**: 
   - Code đã tự động batch frames để tối ưu
   - `google_batch_size: 16` là tối ưu cho Google Vision API

## Kết Luận

Google Cloud Vision phù hợp khi:
- ✅ Cần chất lượng OCR cao nhất
- ✅ Có kết nối internet ổn định
- ✅ Chấp nhận chi phí và latency

Không phù hợp khi:
- ❌ Cần xử lý nhanh
- ❌ Cần offline
- ❌ Xử lý số lượng lớn videos


# Hướng Dẫn Nhanh: Test Google Cloud Vision

## Bước 1: Tạo Google Cloud Credentials

### 1.1. Truy cập Google Cloud Console
- Vào: https://console.cloud.google.com/
- Đăng nhập với tài khoản Google

### 1.2. Tạo Project (nếu chưa có)
1. Click vào dropdown project ở trên cùng
2. Click **New Project**
3. Đặt tên project (ví dụ: "karasub-ocr")
4. Click **Create**

### 1.3. Bật Cloud Vision API
1. Vào **APIs & Services** > **Library**
2. Tìm "Cloud Vision API"
3. Click **Enable**

### 1.4. Tạo Service Account và Download Credentials
1. Vào **APIs & Services** > **Credentials**
2. Click **Create Credentials** > **Service Account**
3. Điền thông tin:
   - **Service account name**: `karasub-ocr` (hoặc tên bạn muốn)
   - **Service account ID**: tự động tạo
4. Click **Create and Continue**
5. **Role**: Chọn **Cloud Vision API User** hoặc **Editor**
6. Click **Continue** > **Done**

### 1.5. Tạo Key (JSON)
1. Click vào service account vừa tạo
2. Vào tab **Keys**
3. Click **Add Key** > **Create new key**
4. Chọn **JSON**
5. Click **Create** - File JSON sẽ được download

### 1.6. Lưu File Credentials
- Di chuyển file JSON vào thư mục `d:\KaraSub\`
- Đổi tên thành `google_credentials.json` (hoặc tên khác)

## Bước 2: Cấu Hình Credentials

### Cách 1: Dùng Environment Variable (Khuyến nghị)

**Windows PowerShell:**
```powershell
$env:GOOGLE_APPLICATION_CREDENTIALS="D:\KaraSub\google_credentials.json"
```

**Windows CMD:**
```cmd
set GOOGLE_APPLICATION_CREDENTIALS=D:\KaraSub\google_credentials.json
```

**Để set vĩnh viễn (PowerShell):**
```powershell
[System.Environment]::SetEnvironmentVariable('GOOGLE_APPLICATION_CREDENTIALS', 'D:\KaraSub\google_credentials.json', 'User')
```

### Cách 2: Chỉ định trong config.yaml

```yaml
ocr:
  engine: "google_vision"
  google_credentials_path: "google_credentials.json"  # Đường dẫn tương đối hoặc tuyệt đối
```

## Bước 3: Chạy Test

```powershell
# Activate environment
.\venv_google_vision\Scripts\Activate.ps1

# Chạy test
python main.py --input "video test/karaoke bong hoa dep nhat.mp4" --output "output/bong_hoa_dep_nhat_google_vision.ass" --format ass --lyrics "lyrics/lyrics_bong_hoa_dep_nhat.txt" --verbose
```

## Lưu Ý về Chi Phí

- **1,000 requests đầu tiên/tháng**: Miễn phí
- **Sau đó**: $1.50 cho mỗi 1,000 requests
- Video 3 phút, 15 FPS ≈ 2,700 frames ≈ 2,700 requests
- Nếu vượt free tier: ~$4.05

**Tiết kiệm chi phí:**
- Giảm `target_fps` trong config (ví dụ: 10 FPS thay vì 15)
- Chỉ dùng Google Vision cho video quan trọng

## Troubleshooting

### Lỗi: "Credentials not found"
- Kiểm tra file JSON có tồn tại không
- Kiểm tra đường dẫn trong environment variable hoặc config
- Đảm bảo file JSON hợp lệ (mở bằng text editor kiểm tra)

### Lỗi: "API not enabled"
- Vào Google Cloud Console
- Kiểm tra Cloud Vision API đã được enable chưa

### Lỗi: "Permission denied"
- Kiểm tra service account có role **Cloud Vision API User** hoặc **Editor**
- Kiểm tra project đúng chưa


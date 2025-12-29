# Hướng Dẫn Nhanh: Lấy Google Cloud Credentials

## ⚡ Cách Nhanh Nhất (5 phút)

### Bước 1: Tạo Project và Bật API

1. **Truy cập**: https://console.cloud.google.com/
2. **Tạo Project mới** (hoặc chọn project có sẵn):
   - Click dropdown project ở trên cùng
   - Click **New Project**
   - Đặt tên: `karasub-ocr`
   - Click **Create**

3. **Bật Cloud Vision API**:
   - Vào **APIs & Services** > **Library** (hoặc search "APIs & Services")
   - Tìm "Cloud Vision API"
   - Click **Enable**

### Bước 2: Tạo Service Account và Download Credentials

1. **Vào Credentials**:
   - **APIs & Services** > **Credentials**
   - Click **Create Credentials** > **Service Account**

2. **Tạo Service Account**:
   - **Service account name**: `karasub-ocr` (hoặc tên bạn muốn)
   - Click **Create and Continue**

3. **Gán Role**:
   - **Role**: Chọn **Cloud Vision API User** (hoặc **Editor**)
   - Click **Continue** > **Done**

4. **Tạo Key (JSON)**:
   - Click vào service account vừa tạo
   - Tab **Keys** > **Add Key** > **Create new key**
   - Chọn **JSON**
   - Click **Create** → File JSON sẽ được download

### Bước 3: Lưu File và Setup

1. **Lưu file JSON** vào `d:\KaraSub\` với tên `google_credentials.json`

2. **Set credentials** (chọn 1 trong 2 cách):

#### Cách 1: Dùng Script Helper (Dễ nhất)
```powershell
.\set_google_credentials.ps1 "google_credentials.json"
```

#### Cách 2: Set Thủ Công
```powershell
# Cho session hiện tại
$env:GOOGLE_APPLICATION_CREDENTIALS="D:\KaraSub\google_credentials.json"

# Hoặc set vĩnh viễn
[System.Environment]::SetEnvironmentVariable('GOOGLE_APPLICATION_CREDENTIALS', 'D:\KaraSub\google_credentials.json', 'User')
```

### Bước 4: Test

```powershell
.\venv_google_vision\Scripts\Activate.ps1
python main.py --input "video test/karaoke bong hoa dep nhat.mp4" --output "output/bong_hoa_dep_nhat_google_vision.ass" --format ass --lyrics "lyrics/lyrics_bong_hoa_dep_nhat.txt" --verbose
```

## 📋 Checklist

- [ ] Đã tạo Google Cloud project
- [ ] Đã bật Cloud Vision API
- [ ] Đã tạo Service Account
- [ ] Đã download file JSON credentials
- [ ] Đã lưu file vào `d:\KaraSub\google_credentials.json`
- [ ] Đã set environment variable
- [ ] Đã test thành công

## 💰 Lưu Ý về Chi Phí

- **1,000 requests đầu tiên/tháng**: **MIỄN PHÍ** ✅
- **Sau đó**: $1.50 cho mỗi 1,000 requests

**Ví dụ**:
- Video 3 phút, 15 FPS = ~2,700 frames = ~2,700 requests
- Nếu vượt free tier: ~$4.05

**Tiết kiệm**:
- Giảm `target_fps` trong config (ví dụ: 10 FPS)
- Chỉ dùng cho video quan trọng

## 🔧 Troubleshooting

### Lỗi: "Credentials not found"
- ✅ Kiểm tra file JSON có tồn tại không
- ✅ Kiểm tra đường dẫn đúng chưa
- ✅ Thử set lại environment variable

### Lỗi: "API not enabled"
- ✅ Vào Google Cloud Console
- ✅ Kiểm tra Cloud Vision API đã enable chưa

### Lỗi: "Permission denied"
- ✅ Kiểm tra service account có role **Cloud Vision API User**
- ✅ Kiểm tra project đúng chưa

## 📞 Hỗ Trợ

Nếu gặp vấn đề, kiểm tra:
1. File JSON có format đúng không (mở bằng text editor)
2. Environment variable đã set chưa: `echo $env:GOOGLE_APPLICATION_CREDENTIALS`
3. Đã activate đúng environment chưa: `.\venv_google_vision\Scripts\Activate.ps1`


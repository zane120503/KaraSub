# Hướng Dẫn Từng Bước: Setup Google Cloud Vision

## Bạn đang ở: Google Cloud Console Welcome Page ✅

Project của bạn: **My First Project** (ID: adept-shade-442811-v5)

## Bước 1: Bật Cloud Vision API

### Cách 1: Dùng Quick Access (Nhanh nhất)
1. Tìm card **"APIs & Services"** trong phần **Quick access**
2. Click vào **"APIs & Services"**

### Cách 2: Dùng Search Bar
1. Click vào **search bar** ở trên cùng (có text "Search (/) for resources...")
2. Gõ: `Cloud Vision API`
3. Chọn **"Cloud Vision API"** từ kết quả

### Sau khi vào APIs & Services:
1. Click nút **"+ ENABLE APIS AND SERVICES"** (màu xanh, ở trên cùng)
2. Hoặc tìm **"Cloud Vision API"** trong danh sách
3. Click vào **"Cloud Vision API"**
4. Click nút **"ENABLE"** (màu xanh)

✅ **Hoàn thành**: Cloud Vision API đã được bật!

---

## Bước 2: Tạo Service Account và Credentials

### 2.1. Vào Credentials
1. Từ trang **APIs & Services**, click vào **"Credentials"** ở menu bên trái
2. Hoặc search: `Credentials` trong search bar

### 2.2. Tạo Service Account
1. Click nút **"+ CREATE CREDENTIALS"** (ở trên cùng)
2. Chọn **"Service account"**

### 2.3. Điền thông tin Service Account
1. **Service account name**: `karasub-ocr` (hoặc tên bạn muốn)
2. **Service account ID**: Sẽ tự động tạo (giống tên bạn nhập)
3. **Service account description** (optional): `Service account for KaraSub OCR`
4. Click **"CREATE AND CONTINUE"**

### 2.4. Gán Role
1. Trong phần **"Grant this service account access to project"**:
   - Click **"Select a role"** dropdown
   - Gõ: `Cloud Vision API User`
   - Chọn **"Cloud Vision API User"**
2. Click **"CONTINUE"**
3. Click **"DONE"** (có thể bỏ qua phần "Grant users access to this service account")

### 2.5. Tạo Key (JSON)
1. Bạn sẽ thấy danh sách Service Accounts
2. Click vào service account vừa tạo (`karasub-ocr`)
3. Vào tab **"KEYS"** (ở trên cùng)
4. Click **"+ ADD KEY"** > **"Create new key"**
5. Chọn **"JSON"**
6. Click **"CREATE"**
7. File JSON sẽ được **tự động download** về máy

✅ **Hoàn thành**: Bạn đã có file credentials JSON!

---

## Bước 3: Lưu File và Setup

### 3.1. Lưu File JSON
1. Tìm file vừa download (thường ở thư mục Downloads)
2. File có tên dạng: `adept-shade-442811-v5-xxxxx.json` (tên dài)
3. **Copy file** vào `d:\KaraSub\`
4. **Đổi tên** thành: `google_credentials.json`

### 3.2. Set Credentials trong PowerShell

Mở PowerShell và chạy:

```powershell
cd d:\KaraSub

# Cách 1: Dùng script helper (Dễ nhất)
.\set_google_credentials.ps1 "google_credentials.json"

# Cách 2: Set thủ công
$env:GOOGLE_APPLICATION_CREDENTIALS="D:\KaraSub\google_credentials.json"
```

### 3.3. Test

```powershell
# Activate Google Vision environment
.\venv_google_vision\Scripts\Activate.ps1

# Chạy test
python main.py --input "video test/karaoke bong hoa dep nhat.mp4" --output "output/bong_hoa_dep_nhat_google_vision.ass" --format ass --lyrics "lyrics/lyrics_bong_hoa_dep_nhat.txt" --verbose
```

---

## Checklist

- [ ] Đã bật Cloud Vision API
- [ ] Đã tạo Service Account
- [ ] Đã gán role "Cloud Vision API User"
- [ ] Đã download file JSON credentials
- [ ] Đã copy file vào `d:\KaraSub\google_credentials.json`
- [ ] Đã set environment variable
- [ ] Đã test thành công

---

## Lưu Ý

### Free Trial
- Bạn có **$300 credit miễn phí** để test
- 1,000 requests đầu tiên/tháng: **MIỄN PHÍ**
- Video test này sẽ dùng khoảng 2,000-3,000 requests (vẫn trong free tier nếu chưa dùng hết)

### Nếu Gặp Lỗi

**"API not enabled"**:
- Quay lại **APIs & Services** > **Library**
- Tìm "Cloud Vision API" và đảm bảo đã **ENABLE**

**"Permission denied"**:
- Kiểm tra Service Account có role **"Cloud Vision API User"**
- Hoặc thử role **"Editor"** (quyền cao hơn)

**"Credentials not found"**:
- Kiểm tra file JSON có tồn tại không
- Kiểm tra đường dẫn trong environment variable
- Thử set lại: `$env:GOOGLE_APPLICATION_CREDENTIALS="D:\KaraSub\google_credentials.json"`


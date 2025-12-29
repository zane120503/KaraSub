# Hướng dẫn chạy KaraSub cho "Bông hoa đẹp nhất"

## Cách 1: Sử dụng Script PowerShell (Khuyến nghị)

```powershell
cd D:\KaraSub
.\run_bong_hoa_dep_nhat.ps1
```

## Cách 2: Chạy trực tiếp với Python

```bash
cd D:\KaraSub
python main.py --input "video test/karaoke bong hoa dep nhat.mp4" --output "output/subtitle_bong_hoa_dep_nhat.ass" --lyrics "lyrics/lyrics_bong_hoa_dep_nhat.txt" --format ass --verbose
```

## Cách 3: Sử dụng PowerShell với tham số

```powershell
cd D:\KaraSub
python main.py `
    --input "video test\karaoke bong hoa dep nhat.mp4" `
    --output "output\subtitle_bong_hoa_dep_nhat.ass" `
    --lyrics "lyrics\lyrics_bong_hoa_dep_nhat.txt" `
    --format ass `
    --verbose
```

## Thông tin File

- **Video**: `video test/karaoke bong hoa dep nhat.mp4`
- **Lyrics**: `lyrics/lyrics_bong_hoa_dep_nhat.txt`
- **Output**: `output/subtitle_bong_hoa_dep_nhat.ass`

## Tính năng được sử dụng

✅ **Lyrics Correction**: Sửa lỗi chính tả dựa trên file lyrics  
✅ **Deduplication**: Loại bỏ text trùng lặp (30 FPS)  
✅ **Active Line Detection**: Chỉ xuất dòng đang chạy màu  
✅ **Color Tracking**: Tracking màu sắc để tạo timestamp chính xác  

## Kết quả mong đợi

Sau khi chạy xong, bạn sẽ có file ASS tại:
- `output/subtitle_bong_hoa_dep_nhat.ass`

File này sẽ có:
- ✅ Text đã được sửa lỗi chính tả (dựa trên lyrics)
- ✅ Timestamp chính xác cho từng từ
- ✅ Karaoke highlight effect
- ✅ Không lặp từ/dòng

## Troubleshooting

### Nếu gặp lỗi "File không tồn tại"

1. Kiểm tra đường dẫn file:
   ```powershell
   Test-Path "video test\karaoke bong hoa dep nhat.mp4"
   Test-Path "lyrics\lyrics_bong_hoa_dep_nhat.txt"
   ```

2. Đảm bảo đang ở thư mục `D:\KaraSub`

### Nếu chạy chậm

- Quá trình này có thể mất vài phút đến vài chục phút tùy độ dài video
- Sử dụng GPU sẽ nhanh hơn (xem `config.yaml`)

### Nếu kết quả không chính xác

1. Kiểm tra file lyrics có đúng không
2. Điều chỉnh threshold trong `config.yaml`:
   ```yaml
   lyrics_correction:
     similarity_threshold: 0.7  # Có thể giảm xuống 0.6
   ```

## Xem kết quả

Sau khi chạy xong, mở file ASS bằng:
- Aegisub
- VLC Media Player
- Hoặc bất kỳ player nào hỗ trợ ASS subtitle


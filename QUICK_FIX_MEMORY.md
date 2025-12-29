# Quick Fix cho Out of Memory

## Vấn đề

Khi chạy KaraSub với video lớn, có thể gặp lỗi **Out of Memory**.

## Giải pháp Nhanh

### Cách 1: Giảm FPS và Resize (Khuyến nghị)

Sửa file `config.yaml`:

```yaml
video:
  target_fps: 20  # Giảm từ 25-30 xuống 20
  resize_ratio: 0.7  # Giảm 30% kích thước
```

### Cách 2: Chỉ Resize

```yaml
video:
  target_fps: 25
  max_width: 1280  # Giới hạn 1280px
  max_height: 720  # Giới hạn 720px
```

### Cách 3: Giảm mạnh hơn

```yaml
video:
  target_fps: 15  # Giảm xuống 15 FPS
  resize_ratio: 0.5  # Giảm 50% kích thước
```

## Chạy lại

Sau khi sửa config, chạy lại:

```powershell
.\run_bong_hoa_dep_nhat.ps1
```

## Kiểm tra Log

Nếu vẫn có lỗi, xem log:

```powershell
Get-Content output\karasub_log.txt -Tail 50
```

## Lưu ý

- **Resize 0.7-0.8**: Vẫn đủ rõ cho OCR
- **FPS 20-25**: Vẫn đủ để tracking timestamp chính xác
- **Kết hợp với lyrics**: Bù đắp cho độ chính xác OCR giảm


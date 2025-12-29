# Giải Quyết Lỗi PaddleOCR Version Conflict

## Vấn Đề

PaddleOCR 3.3.2 có xung đột với PaddlePaddle version hiện tại, gây ra lỗi:
```
AttributeError: 'paddle.base.libpaddle.AnalysisConfig' object has no attribute 'set_optimization_level'
```

## Giải Pháp Nhanh Nhất ⭐

Chạy script tự động:

```powershell
.\fix_paddleocr_simple.ps1
```

Hoặc chạy thủ công:

```bash
# Gỡ cài đặt
pip uninstall paddleocr paddlepaddle paddlepaddle-gpu -y

# Cài PyMuPDF từ wheel (tránh build)
pip install PyMuPDF --only-binary :all:

# Cài PaddleOCR 2.7.0 (không tự động cài dependencies)
pip install paddleocr==2.7.0 --no-deps

# Cài dependencies thủ công
pip install shapely scikit-image pyclipper lmdb visualdl rapidfuzz opencv-python==4.6.0.66 opencv-contrib-python==4.6.0.66 cython lxml premailer openpyxl attrdict python-docx fire pdf2docx imgaug

# Fix numpy version
pip install "numpy<2.0,>=1.22" --force-reinstall

# Cài PaddlePaddle-GPU
pip install paddlepaddle-gpu==2.6.0
```

## Kiểm Tra

```bash
python -c "from paddleocr import PaddleOCR; ocr = PaddleOCR(); print('OK')"
```

## Lưu Ý

- PaddleOCR 2.7.0 là version ổn định và được khuyến nghị
- PyMuPDF có thể không tương thích version nhưng là optional dependency
- Nếu vẫn gặp lỗi, thử dùng engine khác trong config.yaml: `engine: "easyocr"`


# Fine-tuning là gì?

## Định nghĩa

**Fine-tuning** (Tinh chỉnh) là quá trình **tiếp tục train một model đã được train sẵn** trên một dataset mới hoặc nhiệm vụ cụ thể, thay vì train từ đầu.

## Ví dụ Dễ hiểu

### Training từ đầu (Training from scratch):
```
Giống như dạy một đứa trẻ học từ đầu:
- Dạy từ chữ cái A, B, C...
- Dạy từng từ
- Dạy cách đọc
- Mất rất nhiều thời gian và công sức
```

### Fine-tuning:
```
Giống như dạy một người đã biết đọc tiếng Anh học tiếng Việt:
- Người đó đã biết đọc chữ cái, từ, câu
- Chỉ cần học thêm dấu tiếng Việt (ă, â, ê, ô, ơ, ư, đ)
- Học cách phát âm khác một chút
- Nhanh hơn nhiều!
```

## So sánh Fine-tuning vs Training từ đầu

| Khía cạnh | Training từ đầu | Fine-tuning |
|-----------|------------------|-------------|
| **Bắt đầu từ** | Random weights (ngẫu nhiên) | Pretrained model (đã train sẵn) |
| **Thời gian** | Rất lâu (nhiều ngày/tuần) | Nhanh hơn (vài giờ/ngày) |
| **Cần dataset** | Rất lớn (hàng trăm nghìn ảnh) | Nhỏ hơn (vài nghìn ảnh) |
| **Cần GPU** | Bắt buộc (rất mạnh) | Khuyến nghị (có thể dùng GPU yếu hơn) |
| **Độ chính xác ban đầu** | 0% (phải học từ đầu) | Cao (đã biết nhiều) |
| **Khi nào dùng** | Tạo model hoàn toàn mới | Cải thiện model có sẵn |

## Fine-tuning trong PaddleOCR

### Model Pretrained (Đã train sẵn):

PaddleOCR cung cấp các model đã được train sẵn:
- **en_PP-OCRv3**: Model cho tiếng Anh
- **ch_PP-OCRv3**: Model cho tiếng Trung
- **latin_PP-OCRv3**: Model cho tiếng Latin

### Fine-tuning cho Tiếng Việt:

```
Model tiếng Anh (đã train sẵn)
    ↓
    + Dataset tiếng Việt
    ↓
Fine-tuning (chỉ train thêm phần tiếng Việt)
    ↓
Model tiếng Việt (cải thiện)
```

## Cách Fine-tuning hoạt động

### 1. Load Pretrained Model

```python
# Load model đã train sẵn (tiếng Anh)
pretrained_model = load_model("en_PP-OCRv3")
```

### 2. Giữ lại kiến thức cũ

Model đã biết:
- ✅ Nhận diện chữ cái (A-Z, a-z)
- ✅ Nhận diện số (0-9)
- ✅ Nhận diện dấu câu
- ✅ Cách xử lý ảnh text
- ✅ Cách phân tích cấu trúc text

### 3. Học thêm kiến thức mới

Model cần học thêm:
- 🆕 Nhận diện dấu tiếng Việt (ă, â, ê, ô, ơ, ư, đ)
- 🆕 Cách kết hợp dấu với chữ cái
- 🆕 Font/style đặc biệt trong video karaoke

### 4. Điều chỉnh Weights

```python
# Chỉ điều chỉnh một phần weights (không phải tất cả)
# Giữ lại phần đã học tốt, chỉ sửa phần cần thiết
for layer in model.layers:
    if layer.name in ['output_layer', 'vietnamese_layer']:
        layer.trainable = True  # Cho phép train
    else:
        layer.trainable = False  # Giữ nguyên (frozen)
```

## Ví dụ Cụ thể

### Scenario: Train PaddleOCR cho Video Karaoke

**Training từ đầu:**
```
1. Khởi tạo model random
2. Train trên 100,000 ảnh text tiếng Việt
3. Mất 1-2 tuần với GPU mạnh
4. Kết quả: Model mới hoàn toàn
```

**Fine-tuning:**
```
1. Load model tiếng Anh (đã train sẵn)
2. Train thêm trên 5,000 ảnh video karaoke của bạn
3. Mất 1-2 ngày với GPU
4. Kết quả: Model cải thiện, phù hợp với video của bạn
```

## Lợi ích của Fine-tuning

### 1. Tiết kiệm thời gian

- **Training từ đầu**: 1-2 tuần
- **Fine-tuning**: 1-2 ngày
- **Tiết kiệm**: 80-90% thời gian

### 2. Cần ít data hơn

- **Training từ đầu**: 100,000+ ảnh
- **Fine-tuning**: 5,000-10,000 ảnh
- **Tiết kiệm**: 90% data

### 3. Kết quả tốt hơn

- Model đã có kiến thức cơ bản
- Chỉ cần học thêm phần mới
- Thường cho kết quả tốt hơn với ít data

### 4. Tiết kiệm tài nguyên

- Cần GPU yếu hơn
- Tiết kiệm điện
- Chi phí thấp hơn

## Khi nào nên Fine-tuning?

### Nên Fine-tuning khi:

✅ **Có pretrained model phù hợp** (tiếng Anh → tiếng Việt)  
✅ **Dataset nhỏ** (vài nghìn ảnh)  
✅ **Cần nhanh** (vài ngày)  
✅ **Cải thiện model có sẵn** (không tạo mới)  
✅ **Có GPU nhưng không quá mạnh**  

### Nên Training từ đầu khi:

❌ **Không có pretrained model phù hợp**  
❌ **Dataset rất lớn** (hàng trăm nghìn ảnh)  
❌ **Có thời gian** (nhiều tuần)  
❌ **Cần model hoàn toàn mới**  
❌ **Có GPU rất mạnh**  

## Fine-tuning trong PaddleOCR

### Bước 1: Tải Pretrained Model

```bash
# Tải model tiếng Anh (làm base)
wget https://paddleocr.bj.bcebos.com/PP-OCRv3/english/en_PP-OCRv3_rec_train.tar
tar -xf en_PP-OCRv3_rec_train.tar
```

### Bước 2: Cấu hình Fine-tuning

```yaml
Global:
  pretrained_model: ./pretrain_models/en_PP-OCRv3_rec_train  # Model base
  character_dict_path: ./vi_vietnam.txt  # Từ điển tiếng Việt
  # ... các cấu hình khác
```

### Bước 3: Train với Learning Rate nhỏ

```yaml
Optimizer:
  name: Adam
  beta1: 0.9
  beta2: 0.999
  lr:
    name: Cosine
    learning_rate: 0.001  # Learning rate nhỏ hơn (fine-tuning)
    warmup_epoch: 5
```

**Lý do learning rate nhỏ:**
- Model đã học tốt rồi
- Chỉ cần điều chỉnh nhẹ
- Learning rate lớn có thể làm hỏng kiến thức cũ

### Bước 4: Train

```bash
python tools/train.py -c configs/rec/rec_vi_custom.yml
```

## Tips Fine-tuning

### 1. Learning Rate

- **Bắt đầu nhỏ**: 0.001 hoặc 0.0001
- **Giảm dần**: Sử dụng Cosine hoặc Step decay
- **Không quá lớn**: Tránh làm hỏng kiến thức cũ

### 2. Epochs

- **Ít hơn training từ đầu**: 20-50 epochs thường đủ
- **Early stopping**: Dừng khi không cải thiện

### 3. Freeze Layers

- **Freeze early layers**: Giữ nguyên phần nhận diện cơ bản
- **Train late layers**: Chỉ train phần output (tiếng Việt)

### 4. Dataset

- **Chất lượng > Số lượng**: 1000 ảnh tốt > 10000 ảnh xấu
- **Đa dạng**: Nhiều font, style, điều kiện
- **Phù hợp**: Dataset từ video karaoke của bạn

## Ví dụ Code Fine-tuning

```python
# Pseudo code minh họa
import paddle

# 1. Load pretrained model
model = load_pretrained_model("en_PP-OCRv3")

# 2. Freeze một số layers (giữ nguyên)
for layer in model.layers[:-2]:  # Tất cả trừ 2 layers cuối
    layer.trainable = False

# 3. Thay đổi output layer cho tiếng Việt
model.output_layer = VietnameseOutputLayer(
    vocab_size=len(vietnamese_chars)
)

# 4. Train với learning rate nhỏ
optimizer = paddle.optimizer.Adam(
    learning_rate=0.001,  # Nhỏ hơn training từ đầu
    parameters=model.parameters()
)

# 5. Train trên dataset tiếng Việt
for epoch in range(50):  # Ít epochs hơn
    for batch in vietnamese_dataset:
        loss = model(batch)
        loss.backward()
        optimizer.step()
```

## Kết luận

**Fine-tuning** là cách **hiệu quả nhất** để train PaddleOCR cho tiếng Việt:

✅ **Nhanh**: 1-2 ngày thay vì 1-2 tuần  
✅ **Ít data**: 5,000 ảnh thay vì 100,000 ảnh  
✅ **Tốt hơn**: Tận dụng kiến thức đã có  
✅ **Tiết kiệm**: Ít tài nguyên hơn  

**Khuyến nghị:** Luôn bắt đầu với fine-tuning trước, chỉ training từ đầu khi thực sự cần thiết.

## Tham khảo

- `docs/PADDLEOCR_TRAINING_VIETNAMESE.md`: Hướng dẫn train chi tiết
- [PaddleOCR Fine-tuning Guide](https://github.com/PaddlePaddle/PaddleOCR)
- [Transfer Learning Explained](https://en.wikipedia.org/wiki/Transfer_learning)


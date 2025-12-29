# Hướng dẫn Train PaddleOCR cho Tiếng Việt

## Tổng quan

Bạn có thể **train/fine-tune** PaddleOCR để nhận diện tiếng Việt tốt hơn bằng cách:
1. Fine-tune model recognition trên dataset tiếng Việt
2. Tạo custom model phù hợp với video karaoke của bạn
3. Cải thiện độ chính xác nhận diện dấu và chữ

## Yêu cầu

- Python 3.7+
- PaddlePaddle (GPU khuyến nghị)
- PaddleOCR source code
- Dataset tiếng Việt (ảnh + labels)
- GPU (khuyến nghị, train nhanh hơn)

## Bước 1: Cài đặt PaddleOCR

### Cài đặt PaddlePaddle

**Với GPU:**
```bash
pip install paddlepaddle-gpu
```

**Với CPU (chậm hơn):**
```bash
pip install paddlepaddle
```

### Clone PaddleOCR Repository

```bash
git clone https://github.com/PaddlePaddle/PaddleOCR.git
cd PaddleOCR
pip install -r requirements.txt
```

## Bước 2: Chuẩn bị Dataset

### Format Dataset

PaddleOCR yêu cầu dataset theo format:
```
dataset/
├── train_images/
│   ├── img_001.jpg
│   ├── img_002.jpg
│   └── ...
├── train_list.txt
├── val_images/
│   ├── img_101.jpg
│   └── ...
└── val_list.txt
```

### Format train_list.txt

Mỗi dòng có format: `image_path\tlabel`

```
train_images/img_001.jpg	Anh nhớ ra những ngày xưa
train_images/img_002.jpg	Khi em còn ở bên anh
train_images/img_003.jpg	Những kỷ niệm đẹp đẽ
```

### Tạo Dataset từ Video Karaoke

Bạn có thể tạo dataset từ video karaoke của mình:

**Script tạo dataset (ví dụ):**

```python
import cv2
from pathlib import Path

def create_dataset_from_video(video_path, lyrics_file, output_dir):
    """
    Tạo dataset từ video karaoke
    """
    # Đọc video
    cap = cv2.VideoCapture(video_path)
    
    # Đọc lyrics
    with open(lyrics_file, 'r', encoding='utf-8') as f:
        lyrics = [line.strip() for line in f.readlines() if line.strip()]
    
    # Tạo thư mục
    output_dir = Path(output_dir)
    (output_dir / "train_images").mkdir(parents=True, exist_ok=True)
    
    train_list = []
    frame_idx = 0
    lyric_idx = 0
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        # Extract frame mỗi 30 frames (1 giây với 30 FPS)
        if frame_idx % 30 == 0 and lyric_idx < len(lyrics):
            # Crop vùng text (cần điều chỉnh theo video)
            # Ví dụ: lấy phần dưới 30% của frame
            h, w = frame.shape[:2]
            text_region = frame[int(h*0.7):, :]
            
            # Lưu ảnh
            img_path = output_dir / "train_images" / f"img_{frame_idx:05d}.jpg"
            cv2.imwrite(str(img_path), text_region)
            
            # Thêm vào train_list
            train_list.append(f"{img_path.name}\t{lyrics[lyric_idx]}\n")
            lyric_idx += 1
        
        frame_idx += 1
    
    # Lưu train_list.txt
    with open(output_dir / "train_list.txt", 'w', encoding='utf-8') as f:
        f.writelines(train_list)
    
    cap.release()
    print(f"Created {len(train_list)} images")

# Sử dụng
create_dataset_from_video(
    "video.mp4",
    "lyrics/bai_hat.txt",
    "paddleocr_dataset"
)
```

## Bước 3: Tạo Từ điển Ký tự Tiếng Việt

Tạo file `vi_vietnam.txt` chứa tất cả ký tự tiếng Việt:

```python
# Tạo file vi_vietnam.txt
vietnamese_chars = [
    # Chữ cái thường
    'a', 'ă', 'â', 'b', 'c', 'd', 'đ', 'e', 'ê', 'g', 'h', 'i', 'k', 'l', 'm',
    'n', 'o', 'ô', 'ơ', 'p', 'q', 'r', 's', 't', 'u', 'ư', 'v', 'x', 'y',
    # Chữ cái hoa
    'A', 'Ă', 'Â', 'B', 'C', 'D', 'Đ', 'E', 'Ê', 'G', 'H', 'I', 'K', 'L', 'M',
    'N', 'O', 'Ô', 'Ơ', 'P', 'Q', 'R', 'S', 'T', 'U', 'Ư', 'V', 'X', 'Y',
    # Số
    '0', '1', '2', '3', '4', '5', '6', '7', '8', '9',
    # Ký tự đặc biệt
    ' ', '.', ',', '!', '?', ':', ';', '-', '(', ')', '[', ']', '{', '}'
]

with open('vi_vietnam.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(vietnamese_chars))
```

Hoặc tự động tạo từ dataset:

```python
def create_dict_from_dataset(train_list_file):
    """Tạo từ điển từ dataset"""
    chars = set()
    
    with open(train_list_file, 'r', encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) >= 2:
                label = parts[1]
                chars.update(label)
    
    # Sắp xếp và lưu
    chars = sorted(list(chars))
    with open('vi_vietnam.txt', 'w', encoding='utf-8') as f:
        f.write('\n'.join(chars))
    
    print(f"Created dictionary with {len(chars)} characters")

create_dict_from_dataset('paddleocr_dataset/train_list.txt')
```

## Bước 4: Cấu hình Training

### Tạo file config

Tạo file `configs/rec/rec_vi_custom.yml`:

```yaml
Global:
  debug: false
  use_gpu: true
  epoch_num: 100
  log_smooth_window: 20
  print_batch_step: 10
  save_model_dir: ./output/rec_vi_custom
  save_epoch_step: 10
  eval_batch_step: 500
  cal_metric_during_train: true
  pretrained_model: ./pretrain_models/en_PP-OCRv3_rec_train.tar
  checkpoints: null
  save_inference_dir: null
  use_visualdl: false
  infer_img: doc/imgs_words/en/word_1.png
  character_dict_path: ./vi_vietnam.txt
  max_text_length: 25
  infer_mode: false
  use_space_char: true
  distributed: true
  save_res_path: ./output/rec_vi_custom/predicts_vi.txt

Train:
  dataset:
    name: SimpleDataSet
    data_dir: ./train_data/
    label_file_list:
    - ./paddleocr_dataset/train_list.txt
    transforms:
    - DecodeImage:
        img_mode: BGR
        channel_first: false
    - RecConAug:
        prob: 0.5
        ext_data_num: 2
        max_text_length: 25
    - RecAug:
    - MultiLabelEncode:
    - RecResizeImg:
        image_shape: [3, 48, 320]
    - KeepKeys:
        keep_keys:
        - image
        - label
        - length
        - valid_ratio
  loader:
    shuffle: true
    batch_size_per_card: 256
    drop_last: true
    num_workers: 4

Eval:
  dataset:
    name: SimpleDataSet
    data_dir: ./train_data/
    label_file_list:
    - ./paddleocr_dataset/val_list.txt
    transforms:
    - DecodeImage:
        img_mode: BGR
        channel_first: false
    - MultiLabelEncode:
    - RecResizeImg:
        image_shape: [3, 48, 320]
    - KeepKeys:
        keep_keys:
        - image
        - label
        - length
        - valid_ratio
  loader:
    shuffle: false
    drop_last: false
    batch_size_per_card: 256
    num_workers: 4
```

### Tải Pretrained Model

```bash
# Tải pretrained model
wget https://paddleocr.bj.bcebos.com/PP-OCRv3/english/en_PP-OCRv3_rec_train.tar
tar -xf en_PP-OCRv3_rec_train.tar
```

## Bước 5: Train Model

### Chạy Training

```bash
cd PaddleOCR
python tools/train.py -c configs/rec/rec_vi_custom.yml
```

### Với GPU

```bash
# Single GPU
python tools/train.py -c configs/rec/rec_vi_custom.yml

# Multi GPU
python -m paddle.distributed.launch --gpus='0,1,2,3' tools/train.py -c configs/rec/rec_vi_custom.yml
```

### Monitor Training

Sử dụng VisualDL (nếu bật):

```bash
visualdl --logdir ./output/rec_vi_custom/vdl/
```

## Bước 6: Export Model

Sau khi train xong, export model để sử dụng:

```bash
python tools/export_model.py \
    -c configs/rec/rec_vi_custom.yml \
    -o Global.pretrained_model=./output/rec_vi_custom/best_accuracy \
    Global.save_inference_dir=./inference/rec_vi_custom
```

## Bước 7: Sử dụng Model trong KaraSub

### Cấu hình trong config.yaml

```yaml
ocr:
  engine: "paddleocr"
  lang: "vi"
  use_gpu: true
  rec_model_dir: "./inference/rec_vi_custom"  # Đường dẫn đến model đã train
  det_model_dir: null  # Có thể dùng model detection mặc định
```

### Hoặc chỉ định khi chạy

```bash
python main.py --input video.mp4 --output subtitle.ass \
    --config config.yaml
```

## Tips và Best Practices

### 1. Dataset Quality

- **Đa dạng**: Nhiều font, kích thước, màu sắc
- **Chất lượng cao**: Ảnh rõ ràng, không mờ
- **Đủ lớn**: Ít nhất 1000-5000 ảnh
- **Cân bằng**: Phân bố đều các ký tự

### 2. Training Parameters

- **Batch size**: Tùy GPU (256-512)
- **Learning rate**: Bắt đầu với 0.001
- **Epochs**: 50-100 epochs
- **Early stopping**: Dừng khi không cải thiện

### 3. Fine-tuning vs Training từ đầu

- **Fine-tuning**: Nhanh hơn, cần ít data hơn (khuyến nghị)
- **Training từ đầu**: Chậm hơn, cần nhiều data hơn

### 4. Validation

- Chia dataset: 80% train, 20% validation
- Đánh giá thường xuyên trên validation set
- Chọn model tốt nhất (best_accuracy)

## Troubleshooting

### Out of Memory

```yaml
# Giảm batch size
Train:
  loader:
    batch_size_per_card: 128  # Giảm từ 256
```

### Training quá chậm

1. **Sử dụng GPU**: Đảm bảo dùng GPU
2. **Giảm số workers**: `num_workers: 2`
3. **Giảm batch size**: Nhưng sẽ chậm hơn

### Model không cải thiện

1. **Kiểm tra dataset**: Đảm bảo labels đúng
2. **Tăng dataset**: Thêm nhiều ảnh hơn
3. **Điều chỉnh learning rate**: Thử 0.0001 hoặc 0.01
4. **Kiểm tra pretrained model**: Đảm bảo tải đúng

### Lỗi Character not in dict

1. **Kiểm tra vi_vietnam.txt**: Đảm bảo có đủ ký tự
2. **Tạo lại dict**: Từ dataset thực tế

## Tài nguyên

### Pretrained Models

- [PaddleOCR Models](https://github.com/PaddlePaddle/PaddleOCR/blob/release/2.7/doc/doc_en/models_list_en.md)
- [PaddleOCR Vietnamese](https://github.com/hungcao0402/PaddleOCR-Vietnamese)

### Dataset

- Tạo từ video karaoke của bạn
- Thu thập từ internet (cần label)
- Sử dụng synthetic data

### Tools

- [PaddleOCR Training Tools](https://github.com/PaddlePaddle/PaddleOCR/tree/release/2.7/tools)
- [LabelImg](https://github.com/tzutalin/labelImg) - Để label dataset

## Kết luận

Train PaddleOCR cho tiếng Việt có thể cải thiện đáng kể độ chính xác, đặc biệt cho:
- Video karaoke (font, style đặc biệt)
- Text với dấu tiếng Việt
- Chất lượng video thấp

**Khuyến nghị:**
1. Bắt đầu với fine-tuning (nhanh hơn)
2. Sử dụng dataset từ video karaoke của bạn
3. Kết hợp với LyricsCorrector để có kết quả tốt nhất

## Tham khảo

- [PaddleOCR Documentation](https://github.com/PaddlePaddle/PaddleOCR)
- [PaddleOCR Training Guide](https://github.com/PaddlePaddle/PaddleOCR/blob/release/2.7/doc/doc_en/recognition_en.md)
- `docs/VIETNAMESE_SPELLING_CORRECTION.md`: Các giải pháp khác


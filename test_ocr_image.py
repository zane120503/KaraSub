"""
Script test OCR trên một ảnh cụ thể
Sử dụng: python test_ocr_image.py <image_path> [--lyrics <lyrics_file>] [--crop <x,y,width,height>]
"""

import cv2
import sys
import argparse
from pathlib import Path

# Fix encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from src.utils import load_config
from src.ocr_engine import OCREngine


def test_ocr_image(image_path: str, lyrics_file: str = None, crop_region: list = None, engine: str = "paddleocr"):
    """
    Test OCR trên một ảnh
    
    Args:
        image_path: Đường dẫn ảnh
        lyrics_file: File lyrics để so sánh (optional)
        crop_region: [x, y, width, height] để crop ảnh (optional)
        engine: OCR engine ("paddleocr" hoặc "vietocr")
    """
    print("=" * 70)
    print("TEST OCR TRÊN ẢNH")
    print("=" * 70)
    
    # Load config
    config = load_config("config.yaml")
    
    # Override engine trong config
    if engine:
        config["ocr"]["engine"] = engine
        print(f"\n🔧 Sử dụng OCR engine: {engine}")
    
    # Load ảnh
    img_path = Path(image_path)
    if not img_path.exists():
        print(f"❌ ERROR: Không tìm thấy ảnh: {image_path}")
        return
    
    img = cv2.imread(str(img_path))
    if img is None:
        print(f"❌ ERROR: Không thể đọc ảnh: {image_path}")
        return
    
    h, w = img.shape[:2]
    print(f"\n📷 Ảnh gốc: {w}x{h} pixels")
    
    # Áp dụng crop nếu có
    if crop_region:
        x, y, crop_w, crop_h = crop_region
        print(f"\n✂️  Crop region: x={x}, y={y}, width={crop_w}, height={crop_h}")
        
        # Đảm bảo không vượt quá kích thước ảnh
        orig_h, orig_w = img.shape[:2]
        x = max(0, min(x, orig_w))
        y = max(0, min(y, orig_h))
        crop_w = min(crop_w, orig_w - x)
        crop_h = min(crop_h, orig_h - y)
        
        if crop_w <= 0 or crop_h <= 0:
            print(f"   ⚠️  Crop region vượt quá kích thước ảnh!")
            print(f"   Ảnh gốc: {orig_w}x{orig_h}, Crop: x={x}, y={y}, w={crop_w}, h={crop_h}")
            print(f"   Sử dụng toàn bộ ảnh thay vì crop")
        else:
            img = img[y:y+crop_h, x:x+crop_w]
            h, w = img.shape[:2]
            print(f"   Sau crop: {w}x{h} pixels")
    
    # Khởi tạo OCR engine
    print("\n🔧 Đang khởi tạo OCR engine...")
    ocr_engine = OCREngine(config, lyrics_file=lyrics_file)
    print(f"   Engine: {ocr_engine.engine_type}")
    print(f"   Language: {ocr_engine.lang}")
    print(f"   GPU: {ocr_engine.use_gpu}")
    if lyrics_file:
        print(f"   Lyrics correction: ✅ Enabled ({lyrics_file})")
    else:
        print(f"   Lyrics correction: ❌ Disabled")
    
    # Chạy OCR
    print("\n🔍 Đang chạy OCR...")
    try:
        # Xử lý khác nhau cho từng engine
        if ocr_engine.engine_type == "vietocr":
            # VietOCR cần PIL Image
            from PIL import Image
            import numpy as np
            
            # Convert BGR to RGB
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(img_rgb)
            
            # Chạy VietOCR
            text = ocr_engine.ocr.predict(pil_image)
            confidence = 0.9  # VietOCR không trả về confidence, dùng giá trị mặc định
            
            # Format giống PaddleOCR để xử lý tiếp
            ocr_result = [[[[[0, 0], [w, 0], [w, h], [0, h]], (text, confidence)]]]
        else:
            # PaddleOCR
            ocr_result = ocr_engine.ocr.ocr(img, cls=False)
        
        if ocr_result is None or len(ocr_result) == 0 or ocr_result[0] is None:
            print("❌ Không nhận diện được text nào!")
            return
        
        # Parse kết quả
        text_parts = []
        boxes = []
        confidences = []
        
        print("\n📝 Kết quả OCR (raw):")
        print("-" * 70)
        for line in ocr_result[0]:
            if line is None:
                continue
            
            box_coords = line[0]
            text, confidence = line[1]
            
            text_parts.append(text)
            boxes.append(box_coords)
            confidences.append(confidence)
            
            # Hiển thị từng dòng
            conf_percent = int(confidence * 100)
            print(f"   [{conf_percent:3d}%] {text}")
        
        # Ghép text
        raw_text = " ".join(text_parts)
        print("-" * 70)
        print(f"\n📄 Text gốc (chưa post-process):")
        print(f"   {raw_text}")
        
        # Post-process
        print("\n🔄 Đang post-process text...")
        processed_text = ocr_engine._post_process_text(raw_text)
        print(f"\n✅ Text sau post-process:")
        print(f"   {processed_text}")
        
        # So sánh với lyrics nếu có
        if lyrics_file and ocr_engine.lyrics_corrector:
            print("\n📚 So sánh với lyrics file...")
            lyrics_path = Path(lyrics_file)
            if lyrics_path.exists():
                with open(lyrics_path, "r", encoding="utf-8") as f:
                    lyrics_content = f.read()
                
                # Tìm đoạn tương tự trong lyrics
                lyrics_lines = [line.strip() for line in lyrics_content.split("\n") 
                              if line.strip() and not line.strip().startswith("#")]
                
                print("\n🎵 Lyrics gần giống nhất:")
                from difflib import SequenceMatcher
                best_match = None
                best_similarity = 0
                
                for lyrics_line in lyrics_lines:
                    similarity = SequenceMatcher(None, processed_text.lower(), lyrics_line.lower()).ratio()
                    if similarity > best_similarity:
                        best_similarity = similarity
                        best_match = lyrics_line
                
                if best_match:
                    print(f"   Similarity: {int(best_similarity * 100)}%")
                    print(f"   Lyrics: {best_match}")
                    print(f"   OCR:     {processed_text}")
                    
                    if best_similarity > 0.8:
                        print("   ✅ Kết quả khá chính xác!")
                    elif best_similarity > 0.6:
                        print("   ⚠️  Kết quả tương đối, cần cải thiện")
                    else:
                        print("   ❌ Kết quả khác biệt nhiều")
        
        # Thống kê
        print("\n📊 Thống kê:")
        print(f"   Số dòng text: {len(text_parts)}")
        print(f"   Confidence trung bình: {int(sum(confidences) / len(confidences) * 100)}%")
        print(f"   Độ dài text gốc: {len(raw_text)} ký tự")
        print(f"   Độ dài text sau xử lý: {len(processed_text)} ký tự")
        
    except Exception as e:
        print(f"\n❌ ERROR khi chạy OCR: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 70)


def main():
    parser = argparse.ArgumentParser(
        description="Test OCR trên một ảnh cụ thể"
    )
    parser.add_argument(
        "image",
        type=str,
        help="Đường dẫn file ảnh cần test"
    )
    parser.add_argument(
        "--lyrics", "-l",
        type=str,
        default=None,
        help="File lyrics để so sánh và sửa lỗi chính tả"
    )
    parser.add_argument(
        "--crop",
        type=str,
        default=None,
        help="Crop region: x,y,width,height (ví dụ: 0,685,1920,395)"
    )
    parser.add_argument(
        "--engine", "-e",
        type=str,
        choices=["paddleocr", "vietocr"],
        default="paddleocr",
        help="OCR engine: paddleocr hoặc vietocr (default: paddleocr)"
    )
    
    args = parser.parse_args()
    
    # Parse crop region
    crop_region = None
    if args.crop:
        try:
            crop_region = [int(x.strip()) for x in args.crop.split(",")]
            if len(crop_region) != 4:
                print("❌ ERROR: Crop region phải có 4 giá trị: x,y,width,height")
                sys.exit(1)
        except ValueError:
            print("❌ ERROR: Crop region không hợp lệ. Ví dụ: 0,685,1920,395")
            sys.exit(1)
    
    # Chạy test
    test_ocr_image(args.image, args.lyrics, crop_region, args.engine)


if __name__ == "__main__":
    main()


"""
Script debug để kiem tra OCR co phat hien text khong
"""
import sys
import logging
from pathlib import Path
import io

# Fix encoding cho Windows console
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Setup logging chi tiết
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

sys.path.insert(0, str(Path(__file__).parent))

from src.ocr_engine import OCREngine
from src.video_processor import VideoProcessor
import yaml

def main():
    # Load config
    config_path = Path(__file__).parent / "config.yaml"
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    # Giảm confidence threshold để test
    config["ocr"]["conf_threshold"] = 30  # Giảm từ 50 xuống 30
    
    # Nếu GPU lỗi, tự động fallback về CPU
    print("=" * 60)
    print("TEST OCR DEBUG")
    print("=" * 60)
    print(f"Config confidence threshold: {config['ocr']['conf_threshold']}")
    print(f"Config use_gpu: {config['ocr'].get('use_gpu', True)}")
    print("(Neu GPU loi, se tu dong fallback ve CPU)")
    print()
    
    # Yêu cầu người dùng nhập đường dẫn video
    video_path = input("Nhập đường dẫn video (hoặc Enter để dùng video mặc định): ").strip()
    if not video_path:
        print("Vui lòng nhập đường dẫn video!")
        return
    
    video_path = Path(video_path)
    if not video_path.exists():
        print(f"File không tồn tại: {video_path}")
        return
    
    print(f"\nĐang xử lý video: {video_path}")
    print()
    
    # Initialize
    print("Khởi tạo VideoProcessor...")
    video_processor = VideoProcessor(config)
    
    print("Khởi tạo OCREngine...")
    ocr_engine = OCREngine(config)
    
    # Extract frames với FPS thấp
    print("\nĐang extract frames (target_fps=2.5)...")
    frames_data = video_processor.process_video(str(video_path), target_fps=2.5)
    
    frames = frames_data.get("frames", [])
    fps = frames_data.get("fps", 30.0)
    
    print(f"Đã extract {len(frames)} frames, FPS: {fps}")
    print()
    
    if len(frames) == 0:
        print("❌ KHÔNG CÓ FRAMES NÀO!")
        return
    
    # Test OCR trên frame đầu tiên
    print("=" * 60)
    print("TEST OCR TRÊN FRAME ĐẦU TIÊN")
    print("=" * 60)
    
    first_frame = frames[0]["image"]
    timestamp = frames[0]["timestamp"]
    
    print(f"Frame 0, timestamp: {timestamp:.2f}s")
    print("Đang chạy PaddleOCR...")
    
    try:
        ocr_result = ocr_engine.ocr.ocr(first_frame, cls=False)
        
        # Kiem tra xem co fallback ve CPU khong
        if hasattr(ocr_engine, 'use_gpu') and not ocr_engine.use_gpu and config['ocr'].get('use_gpu', True):
            print("⚠ Da tu dong fallback ve CPU do GPU loi")
            print()
        
        if ocr_result is None or len(ocr_result) == 0 or ocr_result[0] is None:
            print("❌ OCR không phát hiện text nào!")
        else:
            print(f"✓ OCR phát hiện {len(ocr_result[0])} text boxes")
            print()
            
            for idx, line in enumerate(ocr_result[0]):
                if line is None:
                    continue
                box_coords, (text, confidence) = line
                print(f"  Box {idx+1}:")
                print(f"    Text: '{text}'")
                print(f"    Confidence: {confidence:.4f} ({confidence*100:.2f}%)")
                print(f"    Threshold: {config['ocr']['conf_threshold']/100.0:.4f} ({config['ocr']['conf_threshold']}%)")
                if confidence >= config['ocr']['conf_threshold']/100.0:
                    print(f"    ✓ PASS (>= threshold)")
                else:
                    print(f"    ✗ FILTERED (< threshold)")
                print()
    
    except Exception as e:
        print(f"❌ Lỗi OCR: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Test pipeline mode
    print("=" * 60)
    print("TEST PIPELINE MODE")
    print("=" * 60)
    
    output_json = Path(__file__).parent / "output" / "test_raw_log.json"
    output_json.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"Đang chạy pipeline mode...")
    print(f"Output sẽ được lưu tại: {output_json}")
    print()
    
    try:
        raw_log_path = ocr_engine.process_frames_pipeline_mode(
            frames_data,
            str(output_json),
            use_color_tracking=False  # Tắt color tracking để nhanh hơn
        )
        
        print()
        print("=" * 60)
        print("KẾT QUẢ")
        print("=" * 60)
        
        # Đọc file JSON
        import json
        with open(raw_log_path, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)
        
        print(f"File JSON: {raw_log_path}")
        print(f"Số entries: {len(raw_data)}")
        
        if len(raw_data) > 0:
            print("\nMột vài entries đầu tiên:")
            for entry in raw_data[:3]:
                print(f"  Line {entry['line_id']}: '{entry['text_content']}'")
                print(f"    Words timing: {len(entry.get('words_timing', []))} words")
        else:
            print("\n❌ KHÔNG CÓ DỮ LIỆU!")
            print("\nNguyên nhân có thể:")
            print("  1. Video không có text")
            print("  2. Confidence threshold quá cao")
            print("  3. OCR không phát hiện được text")
            print(f"\nThử giảm conf_threshold trong config.yaml (hiện tại: {config['ocr']['conf_threshold']})")
    
    except Exception as e:
        print(f"❌ Lỗi pipeline mode: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()


"""
Script riêng để tạo raw_log.json từ PaddleOCR
Output file này có thể dùng cho Gemini web interface
"""

import argparse
import sys
import logging
import io
import os
from pathlib import Path

# Fix encoding cho Windows console
def safe_print(*args, **kwargs):
    """Print function an toàn với encoding Unicode trên Windows"""
    try:
        print(*args, **kwargs)
    except UnicodeEncodeError:
        safe_args = []
        for arg in args:
            if isinstance(arg, str):
                safe_args.append(arg.encode('ascii', 'replace').decode('ascii'))
            else:
                safe_args.append(str(arg).encode('ascii', 'replace').decode('ascii'))
        print(*safe_args, **kwargs)

if sys.platform == 'win32':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        else:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
            sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        pass
    
    try:
        os.system('chcp 65001 >nul 2>&1')
    except:
        pass
else:
    safe_print = print

from src.video_processor import VideoProcessor
from src.ocr_engine import OCREngine
from src.text_region_detector import TextRegionDetector
from src.utils import load_config, setup_logging


def main():
    parser = argparse.ArgumentParser(
        description="KaraSub - Tạo raw_log.json từ PaddleOCR (dùng cho Gemini web)"
    )
    parser.add_argument(
        "--input", "-i",
        type=str,
        required=True,
        help="Đường dẫn file video input"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="raw_log.json",
        help="Đường dẫn file output JSON (default: raw_log.json)"
    )
    parser.add_argument(
        "--config", "-c",
        type=str,
        default="config.yaml",
        help="Đường dẫn file config (default: config.yaml)"
    )
    parser.add_argument(
        "--lang",
        type=str,
        default=None,
        help="Ngôn ngữ OCR (ch, en, vi, ...). Override config nếu có."
    )
    parser.add_argument(
        "--gpu",
        action="store_true",
        default=None,
        help="Sử dụng GPU (override config)"
    )
    parser.add_argument(
        "--no-gpu",
        action="store_true",
        help="Không sử dụng GPU (override config)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Hiển thị log chi tiết"
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=2.5,
        help="FPS mục tiêu khi extract frames (default: 2.5, tức 2-3 hình/giây)"
    )

    args = parser.parse_args()

    # Setup logging
    setup_logging(verbose=args.verbose)

    # Load config
    config = load_config(args.config)

    # Override config với command line args
    if args.lang:
        config["ocr"]["lang"] = args.lang
    if args.gpu:
        config["ocr"]["use_gpu"] = True
    elif args.no_gpu:
        config["ocr"]["use_gpu"] = False

    # Đảm bảo dùng PaddleOCR
    config["ocr"]["engine"] = "paddleocr"

    # Validate input file
    input_path = Path(args.input)
    if not input_path.exists():
        safe_print(f"ERROR: File không tồn tại: {args.input}")
        sys.exit(1)

    # Validate output directory
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    safe_print("=" * 60)
    safe_print("KaraSub - Tạo raw_log.json từ PaddleOCR")
    safe_print("=" * 60)
    safe_print(f"Input: {input_path}")
    safe_print(f"Output: {output_path}")
    safe_print(f"Config: {args.config}")
    safe_print(f"Language: {config['ocr']['lang']}")
    safe_print(f"GPU: {config['ocr']['use_gpu']}")
    safe_print(f"Target FPS: {args.fps}")
    safe_print("-" * 60)

    try:
        # Initialize components
        safe_print("\nĐang khởi tạo các component...")
        video_processor = VideoProcessor(config)
        ocr_engine = OCREngine(config)
        text_region_detector = TextRegionDetector(config)
        
        safe_print("[OK] Đã khởi tạo components")

        # Process video với FPS thấp
        safe_print(f"\nĐang xử lý video: {input_path.name}")
        frames_data = video_processor.process_video(str(input_path), target_fps=args.fps)
        
        # Detect text region
        safe_print("\nĐang phát hiện vùng chữ...")
        text_region = text_region_detector.detect(
            frames_data.get("frames", []),
            ocr_engine=ocr_engine
        )
        
        if text_region:
            safe_print(f"Vùng chữ đã phát hiện: x={text_region['x']}, y={text_region['y']}, "
                  f"width={text_region['width']}, height={text_region['height']}")
            frames_data["frames"] = video_processor.apply_text_region_crop(
                frames_data["frames"], text_region
            )
        else:
            safe_print("Không phát hiện được vùng chữ, xử lý toàn bộ frame")

        # Bước 1: PaddleOCR tạo raw_log.json
        safe_print(f"\n{'='*60}")
        safe_print("BƯỚC 1: PaddleOCR đang quét video và tạo raw_log.json...")
        safe_print(f"{'='*60}")
        
        raw_log_path = ocr_engine.process_frames_pipeline_mode(frames_data, str(output_path))
        
        safe_print(f"\n{'='*60}")
        safe_print("✅ HOÀN THÀNH!")
        safe_print(f"{'='*60}")
        safe_print(f"\nFile JSON đã được tạo: {raw_log_path}")
        safe_print(f"\nBạn có thể:")
        safe_print(f"  1. Copy nội dung file JSON này")
        safe_print(f"  2. Dán vào Gemini web interface")
        safe_print(f"  3. Yêu cầu Gemini sửa lỗi chính tả và gộp dòng duplicate")
        safe_print(f"  4. Lưu kết quả và dùng script json_to_ass.py để convert sang .ass")
        safe_print(f"\nHoặc dùng lệnh:")
        safe_print(f"  python main.py --input {args.input} --output output.ass --pipeline-mode")
        safe_print(f"  (để tự động xử lý toàn bộ pipeline)")

    except KeyboardInterrupt:
        safe_print("\n\n[WARN] Đã dừng bởi người dùng")
        sys.exit(1)
    except Exception as e:
        safe_print(f"\n[ERROR] Lỗi: {e}")
        import traceback
        safe_print("\n" + "="*60)
        safe_print("Chi tiết lỗi:")
        safe_print("="*60)
        traceback.print_exc()
        safe_print("="*60)
        sys.exit(1)


if __name__ == "__main__":
    main()


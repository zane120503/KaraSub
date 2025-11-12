"""
KaraSub - Main entry point
Hệ thống tự động tạo phụ đề karaoke từ video
"""

import argparse
import sys
from pathlib import Path

from src.video_processor import VideoProcessor
from src.ocr_engine import OCREngine
from src.color_tracker import ColorTracker
from src.timestamp_detector import TimestampDetector
from src.ass_generator import ASSGenerator
from src.utils import load_config, setup_logging


def main():
    parser = argparse.ArgumentParser(
        description="KaraSub - Tự động tạo phụ đề karaoke từ video"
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
        default="output.ass",
        help="Đường dẫn file output (.ass hoặc .lrc, default: output.ass)"
    )
    parser.add_argument(
        "--format",
        type=str,
        choices=["ass", "lrc", "both"],
        default="ass",
        help="Format output: ass, lrc, hoặc both (default: ass)"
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

    # Validate input file
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: File không tồn tại: {args.input}")
        sys.exit(1)

    # Validate output directory
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"Input: {input_path}")
    print(f"Output: {output_path}")
    print(f"Config: {args.config}")
    print(f"Language: {config['ocr']['lang']}")
    print(f"GPU: {config['ocr']['use_gpu']}")
    print("-" * 50)

    try:
        # Initialize components
        print("Khởi tạo các component...")
        video_processor = VideoProcessor(config)
        ocr_engine = OCREngine(config)
        from src.text_region_detector import TextRegionDetector
        text_region_detector = TextRegionDetector(config)
        color_tracker = ColorTracker(config)
        timestamp_detector = TimestampDetector(config)
        ass_generator = ASSGenerator(config)

        # Process video
        print(f"\nĐang xử lý video: {input_path.name}")
        frames_data = video_processor.process_video(str(input_path))
        
        # Detect text region
        print("\nĐang phát hiện vùng chữ...")
        text_region = text_region_detector.detect(
            frames_data.get("frames", []),
            ocr_engine=ocr_engine
        )
        
        if text_region:
            print(f"Vùng chữ đã phát hiện: x={text_region['x']}, y={text_region['y']}, "
                  f"width={text_region['width']}, height={text_region['height']}")
            # Apply crop
            frames_data["frames"] = video_processor.apply_text_region_crop(
                frames_data["frames"], text_region
            )
        else:
            print("Không phát hiện được vùng chữ, xử lý toàn bộ frame")

        # OCR từng frame
        print("\nĐang nhận diện text...")
        ocr_results = ocr_engine.process_frames(frames_data)

        # Track màu chữ
        print("\nĐang theo dõi thay đổi màu chữ (HSV color space)...")
        color_timeline = color_tracker.track_colors(frames_data, ocr_results)
        
        # Phát hiện color transitions
        if config.get("timestamp", {}).get("use_color_transitions", True):
            print("Đang phát hiện sự thay đổi màu liên tục...")
            transitions = color_tracker.detect_color_transitions(color_timeline)
            print(f"Phát hiện {len(transitions)} lần thay đổi màu")

        # Xác định timestamp cho từng chữ
        print("\nĐang xác định timestamp dựa trên color transitions...")
        fps = frames_data.get("fps") or frames_data.get("actual_processing_fps")
        char_timestamps = timestamp_detector.detect_timestamps(
            ocr_results, color_timeline, fps=fps
        )

        # Generate output file(s)
        output_format = args.format
        
        if output_format in ["ass", "both"]:
            ass_path = str(output_path) if output_path.suffix == ".ass" else str(output_path) + ".ass"
            print("\nĐang tạo file ASS...")
            ass_generator.generate(
                char_timestamps,
                ass_path,
                video_duration=frames_data.get("duration", 0)
            )
            print(f"✅ File ASS đã được lưu tại: {ass_path}")
        
        if output_format in ["lrc", "both"]:
            lrc_path = str(output_path) if output_path.suffix == ".lrc" else str(output_path) + ".lrc"
            from src.lrc_generator import LRCGenerator
            lrc_generator = LRCGenerator(config)
            print("\nĐang tạo file LRC...")
            lrc_generator.generate(
                char_timestamps,
                lrc_path,
                video_duration=frames_data.get("duration", 0)
            )
            print(f"✅ File LRC đã được lưu tại: {lrc_path}")
        
        print(f"\n✅ Hoàn thành!")

    except KeyboardInterrupt:
        print("\n\n⚠️ Đã dừng bởi người dùng")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Lỗi: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()


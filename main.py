"""
KaraSub - Main entry point
Hệ thống tự động tạo phụ đề karaoke từ video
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
        # Fallback: thay thế ký tự Unicode không in được
        safe_args = []
        for arg in args:
            if isinstance(arg, str):
                safe_args.append(arg.encode('ascii', 'replace').decode('ascii'))
            else:
                safe_args.append(str(arg).encode('ascii', 'replace').decode('ascii'))
        print(*safe_args, **kwargs)

if sys.platform == 'win32':
    # Set UTF-8 encoding cho stdout/stderr
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        else:
            # Fallback cho Python < 3.7
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
            sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        # Nếu không thể reconfigure, dùng safe_print
        pass
    
    # Set console code page to UTF-8 (Windows)
    try:
        os.system('chcp 65001 >nul 2>&1')  # UTF-8 code page
    except:
        pass
else:
    # Trên Linux/Mac, dùng print bình thường
    safe_print = print

from src.video_processor import VideoProcessor
from src.ocr_engine import OCREngine
from src.color_tracker import ColorTracker
from src.timestamp_detector import TimestampDetector
from src.ass_generator import ASSGenerator
from src.lyrics_corrector import LyricsCorrector
from src.utils import load_config, setup_logging
from src.gemini_postprocessor import GeminiPostProcessor
from src.json_to_ass import JSONToASSConverter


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
    parser.add_argument(
        "--lyrics", "-l",
        type=str,
        default=None,
        help="Đường dẫn file lyrics để sửa lỗi chính tả (optional)"
    )
    parser.add_argument(
        "--pipeline-mode",
        action="store_true",
        help="Sử dụng pipeline mới: PaddleOCR -> Gemini -> ASS (tối ưu cho tiếng Việt)"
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
    if args.lyrics:
        config["lyrics_correction"] = config.get("lyrics_correction", {})
        config["lyrics_correction"]["lyrics_file"] = args.lyrics
        config["lyrics_correction"]["enabled"] = True

    # Validate input file
    input_path = Path(args.input)
    if not input_path.exists():
        safe_print(f"ERROR: File khong ton tai: {args.input}")
        sys.exit(1)

    # Validate output directory
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

        safe_print(f"Input: {input_path}")
        safe_print(f"Output: {output_path}")
        safe_print(f"Config: {args.config}")
        safe_print(f"Language: {config['ocr']['lang']}")
        safe_print(f"GPU: {config['ocr']['use_gpu']}")
        safe_print(f"Pipeline Mode: {args.pipeline_mode}")
        safe_print("-" * 50)

    try:
        # Initialize components
        safe_print("Khoi tao cac component...")
        video_processor = VideoProcessor(config)
        
        # Pipeline mode yêu cầu PaddleOCR
        if args.pipeline_mode:
            # Override engine thành PaddleOCR cho pipeline mode
            original_engine = config.get("ocr", {}).get("engine", "paddleocr")
            config["ocr"]["engine"] = "paddleocr"
            safe_print(f"Pipeline mode: Đang dùng PaddleOCR (engine gốc: {original_engine})")
        
        ocr_engine = OCREngine(config)
        from src.text_region_detector import TextRegionDetector
        text_region_detector = TextRegionDetector(config)
        color_tracker = ColorTracker(config)
        timestamp_detector = TimestampDetector(config)
        ass_generator = ASSGenerator(config)
        
        # Initialize LyricsCorrector nếu có file lyrics
        lyrics_corrector = None
        lyrics_config = config.get("lyrics_correction", {})
        if lyrics_config.get("enabled", False):
            lyrics_file = lyrics_config.get("lyrics_file")
            if lyrics_file:
                safe_print(f"Dang tai file lyrics de sua loi chinh ta: {lyrics_file}")
                lyrics_corrector = LyricsCorrector(lyrics_file)
                safe_print("[OK] LyricsCorrector da duoc khoi tao")
            else:
                safe_print("[WARN] Lyrics correction duoc bat nhung khong co file lyrics")

        # Pipeline Mode: PaddleOCR -> Gemini -> ASS
        if args.pipeline_mode:
            safe_print("\n=== CHẾ ĐỘ PIPELINE ===")
            safe_print("Bước 1: PaddleOCR tạo raw_log.json...")
            
            # Process video với FPS thấp hơn cho pipeline
            safe_print(f"\nDang xu ly video: {input_path.name}")
            frames_data = video_processor.process_video(str(input_path), target_fps=2.5)
            
            # Detect text region
            safe_print("\nDang phat hien vung chu...")
            text_region = text_region_detector.detect(
                frames_data.get("frames", []),
                ocr_engine=ocr_engine
            )
            
            if text_region:
                safe_print(f"Vung chu da phat hien: x={text_region['x']}, y={text_region['y']}, "
                      f"width={text_region['width']}, height={text_region['height']}")
                frames_data["frames"] = video_processor.apply_text_region_crop(
                    frames_data["frames"], text_region
                )
            else:
                safe_print("Khong phat hien duoc vung chu, xu ly toan bo frame")
            
            # Bước 1: PaddleOCR tạo raw_log.json
            raw_log_path = output_path.parent / f"{output_path.stem}_raw_log.json"
            raw_log_path = ocr_engine.process_frames_pipeline_mode(frames_data, str(raw_log_path))
            safe_print(f"[OK] Bước 1 hoàn thành: {raw_log_path}")
            
            # Bước 2: Gemini xử lý raw_log.json
            safe_print("\nBước 2: Gemini đang sửa lỗi chính tả và gộp dòng...")
            gemini_processor = GeminiPostProcessor(config)
            cleaned_json_path = gemini_processor.process_raw_log(str(raw_log_path))
            safe_print(f"[OK] Bước 2 hoàn thành: {cleaned_json_path}")
            
            # Bước 3: Convert JSON sang ASS
            safe_print("\nBước 3: Đang convert JSON sang file ASS...")
            json_converter = JSONToASSConverter(config)
            ass_path = str(output_path) if output_path.suffix == ".ass" else str(output_path) + ".ass"
            json_converter.convert(cleaned_json_path, ass_path)
            safe_print(f"[OK] Bước 3 hoàn thành: {ass_path}")
            
        else:
            # Chế độ cũ (normal mode)
            # Process video
            safe_print(f"\nDang xu ly video: {input_path.name}")
            frames_data = video_processor.process_video(str(input_path))
            
            # Detect text region
            safe_print("\nDang phat hien vung chu...")
            text_region = text_region_detector.detect(
                frames_data.get("frames", []),
                ocr_engine=ocr_engine
            )
            
            if text_region:
                safe_print(f"Vung chu da phat hien: x={text_region['x']}, y={text_region['y']}, "
                      f"width={text_region['width']}, height={text_region['height']}")
                # Apply crop
                frames_data["frames"] = video_processor.apply_text_region_crop(
                    frames_data["frames"], text_region
                )
            else:
                safe_print("Khong phat hien duoc vung chu, xu ly toan bo frame")

            # OCR từng frame
            safe_print("\nDang nhan dien text...")
            ocr_results = ocr_engine.process_frames(frames_data)
            
            # Sửa lỗi chính tả bằng LyricsCorrector nếu có
            if lyrics_corrector:
                safe_print("\nDang sua loi chinh ta dua tren file lyrics...")
                similarity_threshold = lyrics_config.get("similarity_threshold", 0.7)
                for i, ocr_result in enumerate(ocr_results):
                    original_text = ocr_result.get("text", "")
                    if original_text:
                        # Sử dụng correct_with_context để sửa tốt hơn
                        corrected_text = lyrics_corrector.correct_with_context(
                            original_text, 
                            context_window=lyrics_config.get("context_window", 5)
                        )
                        if corrected_text != original_text:
                            logging.info(f"Frame {i}: '{original_text}' -> '{corrected_text}'")
                        ocr_result["text"] = corrected_text
                safe_print("[OK] Da hoan thanh sua loi chinh ta")

            # Track màu chữ
            safe_print("\nDang theo doi thay doi mau chu (HSV color space)...")
            color_timeline = color_tracker.track_colors(frames_data, ocr_results)
            
            # Phát hiện color transitions
            if config.get("timestamp", {}).get("use_color_transitions", True):
                safe_print("Dang phat hien su thay doi mau lien tuc...")
                transitions = color_tracker.detect_color_transitions(color_timeline)
                safe_print(f"Phat hien {len(transitions)} lan thay doi mau")

            # Xác định timestamp cho từng chữ
            safe_print("\nDang xac dinh timestamp dua tren color transitions...")
            fps = frames_data.get("fps") or frames_data.get("actual_processing_fps")
            char_timestamps = timestamp_detector.detect_timestamps(
                ocr_results, color_timeline, fps=fps
            )

            # Generate output file(s)
            output_format = args.format
            
            if output_format in ["ass", "both"]:
                ass_path = str(output_path) if output_path.suffix == ".ass" else str(output_path) + ".ass"
                safe_print("\nDang tao file ASS...")
                ass_generator.generate(
                    char_timestamps,
                    ass_path,
                    video_duration=frames_data.get("duration", 0)
                )
                safe_print(f"[OK] File ASS da duoc luu tai: {ass_path}")
            
            if output_format in ["lrc", "both"]:
                lrc_path = str(output_path) if output_path.suffix == ".lrc" else str(output_path) + ".lrc"
                from src.lrc_generator import LRCGenerator
                lrc_generator = LRCGenerator(config)
                safe_print("\nDang tao file LRC...")
                lrc_generator.generate(
                    char_timestamps,
                    lrc_path,
                    video_duration=frames_data.get("duration", 0)
                )
                safe_print(f"[OK] File LRC da duoc luu tai: {lrc_path}")
        
        safe_print(f"\n[OK] Hoan thanh!")

    except KeyboardInterrupt:
        safe_print("\n\n[WARN] Da dung boi nguoi dung")
        sys.exit(1)
    except Exception as e:
        safe_print(f"\n[ERROR] Loi: {e}")
        import traceback
        # Luôn hiển thị traceback để debug
        safe_print("\n" + "="*50)
        safe_print("Chi tiet loi:")
        safe_print("="*50)
        traceback.print_exc()
        safe_print("="*50)
        sys.exit(1)


if __name__ == "__main__":
    main()


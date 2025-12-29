"""
Script riêng để convert JSON đã xử lý (từ Gemini web) sang file .ass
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

from src.json_to_ass import JSONToASSConverter
from src.utils import load_config, setup_logging


def main():
    parser = argparse.ArgumentParser(
        description="KaraSub - Convert JSON đã xử lý (từ Gemini web) sang file .ass"
    )
    parser.add_argument(
        "--input", "-i",
        type=str,
        required=True,
        help="Đường dẫn file JSON đã xử lý (từ Gemini web)"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="output.ass",
        help="Đường dẫn file output .ass (default: output.ass)"
    )
    parser.add_argument(
        "--config", "-c",
        type=str,
        default="config.yaml",
        help="Đường dẫn file config (default: config.yaml)"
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

    # Validate input file
    input_path = Path(args.input)
    if not input_path.exists():
        safe_print(f"ERROR: File không tồn tại: {args.input}")
        sys.exit(1)

    # Validate output directory
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    safe_print("=" * 60)
    safe_print("KaraSub - Convert JSON sang ASS")
    safe_print("=" * 60)
    safe_print(f"Input JSON: {input_path}")
    safe_print(f"Output ASS: {output_path}")
    safe_print("-" * 60)

    try:
        # Convert JSON sang ASS
        safe_print("\nĐang convert JSON sang file ASS...")
        json_converter = JSONToASSConverter(config)
        json_converter.convert(str(input_path), str(output_path))
        
        safe_print(f"\n{'='*60}")
        safe_print("✅ HOÀN THÀNH!")
        safe_print(f"{'='*60}")
        safe_print(f"\nFile ASS đã được tạo: {output_path}")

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


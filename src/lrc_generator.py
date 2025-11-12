"""
LRC Generator - Tạo file .lrc (Lyrics format)
Format: [mm:ss.xx] lyric
"""

import logging
from typing import List, Dict, Any
from pathlib import Path
from src.utils import seconds_to_lrc_timestamp

logger = logging.getLogger(__name__)


class LRCGenerator:
    """Generator file LRC với timestamp cho từng dòng"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config

    def generate(self, char_timestamps: List[Dict[str, Any]], 
                 output_path: str, video_duration: float = 0):
        """
        Tạo file LRC từ char_timestamps
        
        Args:
            char_timestamps: List từ TimestampDetector
            output_path: Đường dẫn file output
            video_duration: Thời lượng video (giây)
        """
        logger.info(f"Generating LRC file: {output_path}")

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        lines = []
        
        # LRC Header (optional)
        lines.append("[ti:KaraSub Generated]")
        lines.append("[ar:Auto Generated]")
        lines.append("")
        
        # Group characters by words/lines
        current_line = []
        current_start = None

        for char_data in char_timestamps:
            char = char_data["char"]
            start_time = char_data["start_time"]

            # Nếu gặp khoảng trắng hoặc ký tự đặc biệt, kết thúc dòng hiện tại
            if char in [" ", "\n", "\t"] and current_line:
                if current_start is not None:
                    text = "".join([c["char"] for c in current_line])
                    timestamp = seconds_to_lrc_timestamp(current_start)
                    lines.append(f"[{timestamp}]{text}")
                
                current_line = []
                current_start = None
                continue

            if current_start is None:
                current_start = start_time
            current_line.append(char_data)

        # Thêm dòng cuối cùng
        if current_line and current_start is not None:
            text = "".join([c["char"] for c in current_line])
            timestamp = seconds_to_lrc_timestamp(current_start)
            lines.append(f"[{timestamp}]{text}")

        # Write to file
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info(f"LRC file generated: {len(lines)} lines")


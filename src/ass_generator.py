"""
ASS Generator - Tạo file .ass với karaoke highlight
"""

import logging
from typing import List, Dict, Any
from pathlib import Path
from src.utils import seconds_to_ass_timestamp, rgb_to_ass_color

logger = logging.getLogger(__name__)


class ASSGenerator:
    """Generator file ASS với karaoke effect"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        ass_config = config.get("ass", {})
        color_config = config.get("color_tracking", {})
        
        self.style_name = ass_config.get("style_name", "Karaoke")
        self.font_name = ass_config.get("font_name", "Arial")
        self.font_size = ass_config.get("font_size", 24)
        self.primary_color = ass_config.get("primary_color", "&H00FFFFFF")
        self.secondary_color = ass_config.get("secondary_color", "&H0000FFFF")
        self.outline_color = ass_config.get("outline_color", "&H00000000")
        self.shadow_color = ass_config.get("shadow_color", "&H80000000")
        self.bold = ass_config.get("bold", True)
        self.outline = ass_config.get("outline", 2)
        self.shadow = ass_config.get("shadow", 1)
        self.alignment = ass_config.get("alignment", 2)
        self.margin_v = ass_config.get("margin_v", 30)

    def generate(self, char_timestamps: List[Dict[str, Any]], 
                 output_path: str, video_duration: float = 0):
        """
        Tạo file ASS từ char_timestamps
        
        Args:
            char_timestamps: List từ TimestampDetector
            output_path: Đường dẫn file output
            video_duration: Thời lượng video (giây)
        """
        logger.info(f"Generating ASS file: {output_path}")

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        lines = []
        
        # ASS Header
        lines.append("[Script Info]")
        lines.append("Title: KaraSub Generated Subtitle")
        lines.append("ScriptType: v4.00+")
        lines.append("")
        
        lines.append("[V4+ Styles]")
        lines.append("Format: Name, Fontname, Fontsize, PrimaryColour, "
                    "SecondaryColour, OutlineColour, BackColour, Bold, "
                    "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, "
                    "Angle, BorderStyle, Outline, Shadow, Alignment, "
                    "MarginL, MarginR, MarginV, Encoding")
        
        bold_val = "-1" if self.bold else "0"
        style_line = (f"Style: {self.style_name},{self.font_name},"
                     f"{self.font_size},{self.primary_color},"
                     f"{self.secondary_color},{self.outline_color},"
                     f"{self.shadow_color},{bold_val},0,0,0,100,100,0,0,1,"
                     f"{self.outline},{self.shadow},{self.alignment},"
                     f"10,10,{self.margin_v},1")
        lines.append(style_line)
        lines.append("")
        
        lines.append("[Events]")
        lines.append("Format: Layer, Start, End, Style, Name, MarginL, "
                    "MarginR, MarginV, Effect, Text")
        lines.append("")

        # Group characters by words/lines
        current_line = []
        current_start = None
        current_end = None

        for char_data in char_timestamps:
            char = char_data["char"]
            start_time = char_data["start_time"]
            end_time = char_data["end_time"]

            # Nếu gặp khoảng trắng hoặc ký tự đặc biệt, kết thúc dòng hiện tại
            if char in [" ", "\n", "\t"] and current_line:
                # Tạo dialogue cho dòng hiện tại
                if current_start is not None and current_end is not None:
                    text = "".join([c["char"] for c in current_line])
                    dialogue = self._create_karaoke_dialogue(
                        current_line, current_start, current_end
                    )
                    lines.append(dialogue)
                
                current_line = []
                current_start = None
                current_end = None
                continue

            if current_start is None:
                current_start = start_time
            current_end = end_time
            current_line.append(char_data)

        # Thêm dòng cuối cùng
        if current_line and current_start is not None and current_end is not None:
            text = "".join([c["char"] for c in current_line])
            dialogue = self._create_karaoke_dialogue(
                current_line, current_start, current_end
            )
            lines.append(dialogue)

        # Write to file
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info(f"ASS file generated: {len(lines)} lines")

    def _create_karaoke_dialogue(self, char_data_list: List[Dict[str, Any]], 
                                 start_time: float, end_time: float) -> str:
        """
        Tạo dialogue line với karaoke effect
        
        Format ASS karaoke: {\K<duration_cs>}từ
        - duration_cs: duration trong centiseconds (1/100 giây)
        - \K tag: karaoke highlight effect
        
        Ví dụ: {\K50}H{\K30}o{\K40}a
        """
        start_ts = seconds_to_ass_timestamp(start_time)
        end_ts = seconds_to_ass_timestamp(end_time)

        # Tạo text với karaoke tags
        # Format: {\K<duration_cs>}char
        text_parts = []

        for char_data in char_data_list:
            char = char_data["char"]
            duration = char_data["duration"]  # seconds
            
            # Convert duration sang centiseconds (1/100 giây)
            duration_cs = int(duration * 100)
            
            # Tạo karaoke tag: {\K<duration_cs>}char
            text_parts.append(f"{{\\K{duration_cs}}}{char}")

        text = "".join(text_parts)

        # Dialogue line
        # Format: Dialogue: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
        dialogue = (f"Dialogue: 0,{start_ts},{end_ts},{self.style_name},,0,0,0,,{text}")
        
        return dialogue


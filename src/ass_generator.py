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
        
        # Style mặc định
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
        
        # Styles cho dòng trên/dưới
        self.use_multiline_styles = ass_config.get("use_multiline_styles", True)
        
        # Style dòng trên
        self.style_top_name = ass_config.get("style_top_name", "Dòng trên")
        self.style_top_font = ass_config.get("style_top_font", "UTM Alexander Icon")
        self.style_top_size = ass_config.get("style_top_size", 75)
        self.style_top_primary_color = ass_config.get("style_top_primary_color", "&H000000FF")
        self.style_top_secondary_color = ass_config.get("style_top_secondary_color", "&H00FFFFFF")
        self.style_top_outline_color = ass_config.get("style_top_outline_color", "&H24000000")
        self.style_top_bold = ass_config.get("style_top_bold", True)
        self.style_top_outline = ass_config.get("style_top_outline", 1)
        self.style_top_shadow = ass_config.get("style_top_shadow", 0.5)
        self.style_top_alignment = ass_config.get("style_top_alignment", 1)
        self.style_top_margin_l = ass_config.get("style_top_margin_l", 200)
        self.style_top_margin_r = ass_config.get("style_top_margin_r", 0)
        self.style_top_margin_v = ass_config.get("style_top_margin_v", 150)
        
        # Style dòng dưới
        self.style_bottom_name = ass_config.get("style_bottom_name", "Dòng dưới")
        self.style_bottom_font = ass_config.get("style_bottom_font", "UTM Alexander Icon")
        self.style_bottom_size = ass_config.get("style_bottom_size", 75)
        self.style_bottom_primary_color = ass_config.get("style_bottom_primary_color", "&H000000FF")
        self.style_bottom_secondary_color = ass_config.get("style_bottom_secondary_color", "&H00FFFFFF")
        self.style_bottom_outline_color = ass_config.get("style_bottom_outline_color", "&H00000000")
        self.style_bottom_bold = ass_config.get("style_bottom_bold", True)
        self.style_bottom_outline = ass_config.get("style_bottom_outline", 1)
        self.style_bottom_shadow = ass_config.get("style_bottom_shadow", 0.5)
        self.style_bottom_alignment = ass_config.get("style_bottom_alignment", 3)
        self.style_bottom_margin_l = ass_config.get("style_bottom_margin_l", 0)
        self.style_bottom_margin_r = ass_config.get("style_bottom_margin_r", 200)
        self.style_bottom_margin_v = ass_config.get("style_bottom_margin_v", 70)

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
        
        # Kiểm tra xem có nhiều dòng không
        has_multiline = any(char_data.get("line_idx", 0) > 0 for char_data in char_timestamps)
        use_multiline = self.use_multiline_styles and has_multiline
        
        if use_multiline:
            # Tạo styles cho dòng trên và dòng dưới
            bold_top = "-1" if self.style_top_bold else "0"
            style_top_line = (f"Style: {self.style_top_name},{self.style_top_font},"
                            f"{self.style_top_size},{self.style_top_primary_color},"
                            f"{self.style_top_secondary_color},{self.style_top_outline_color},"
                            f"&H00000000,{bold_top},0,0,0,100,100,0,0,1,"
                            f"{self.style_top_outline},{self.style_top_shadow},{self.style_top_alignment},"
                            f"{self.style_top_margin_l},{self.style_top_margin_r},{self.style_top_margin_v},1")
            lines.append(style_top_line)
            
            bold_bottom = "-1" if self.style_bottom_bold else "0"
            style_bottom_line = (f"Style: {self.style_bottom_name},{self.style_bottom_font},"
                               f"{self.style_bottom_size},{self.style_bottom_primary_color},"
                               f"{self.style_bottom_secondary_color},{self.style_bottom_outline_color},"
                               f"&H00000000,{bold_bottom},0,0,0,100,100,0,0,1,"
                               f"{self.style_bottom_outline},{self.style_bottom_shadow},{self.style_bottom_alignment},"
                               f"{self.style_bottom_margin_l},{self.style_bottom_margin_r},{self.style_bottom_margin_v},1")
            lines.append(style_bottom_line)
        else:
            # Style mặc định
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

        # Kiểm tra xem có nhiều dòng không
        has_multiline = any(char_data.get("line_idx", 0) > 0 for char_data in char_timestamps)
        use_multiline = self.use_multiline_styles and has_multiline
        
        if use_multiline:
            # Nhóm theo line_idx và tạo dialogue riêng cho mỗi dòng
            from collections import defaultdict
            lines_by_line_idx = defaultdict(list)
            
            for char_data in char_timestamps:
                line_idx = char_data.get("line_idx", 0)
                lines_by_line_idx[line_idx].append(char_data)
            
            # Xử lý từng dòng riêng biệt và thu thập tất cả dialogues
            all_dialogues = []
            for line_idx in sorted(lines_by_line_idx.keys()):
                line_chars = lines_by_line_idx[line_idx]
                dialogues_for_line = self._generate_dialogues_for_line(line_chars, line_idx)
                all_dialogues.extend(dialogues_for_line)
            
            # Sắp xếp tất cả dialogues theo thời gian (start_time) để có overlap (so le)
            all_dialogues.sort(key=lambda d: (d["start_time"], d.get("line_idx", 0)))
            
            # Thêm vào lines
            for dialogue_data in all_dialogues:
                lines.append(dialogue_data["dialogue"])
        else:
            # Logic cũ: xử lý như một dòng duy nhất
            ass_config = self.config.get("ass", {})
            max_gap_seconds = ass_config.get("max_gap_seconds", 0.5)
            max_words_per_line = ass_config.get("max_words_per_line", 15)
            max_duration_seconds = ass_config.get("max_duration_seconds", 10.0)
            
            current_line = []
            current_start = None
            current_end = None
            prev_end_time = None

            for i, char_data in enumerate(char_timestamps):
                char = char_data.get("char", "")
                word = char_data.get("word", "")
                start_time = char_data.get("start_time", 0)
                end_time = char_data.get("end_time", 0)

                should_split = False
                if char in ["\n"]:
                    should_split = True
                elif prev_end_time is not None:
                    time_gap = start_time - prev_end_time
                    if time_gap > max_gap_seconds:
                        should_split = True
                elif len(current_line) >= max_words_per_line:
                    should_split = True
                elif current_start is not None:
                    current_duration = end_time - current_start
                    if current_duration > max_duration_seconds:
                        should_split = True
                
                if should_split and current_line and current_start is not None and current_end is not None:
                    dialogue = self._create_karaoke_dialogue(
                        current_line, current_start, current_end, self.style_name
                    )
                    lines.append(dialogue)
                    current_line = []
                    current_start = None
                    current_end = None
                    prev_end_time = None
                
                if char.strip() == "" and not word:
                    continue

                if current_start is None:
                    current_start = start_time
                current_end = end_time
                current_line.append(char_data)
                prev_end_time = end_time

            if current_line and current_start is not None and current_end is not None:
                dialogue = self._create_karaoke_dialogue(
                    current_line, current_start, current_end, self.style_name
                )
                lines.append(dialogue)

        # Write to file
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info(f"ASS file generated: {len(lines)} lines")

    def _generate_dialogues_for_line(self, 
                                     char_timestamps: List[Dict[str, Any]], 
                                     line_idx: int) -> List[Dict[str, Any]]:
        """
        Tạo dialogues cho một dòng cụ thể (line_idx)
        Trả về list các dialogue dict với start_time để sắp xếp sau
        """
        ass_config = self.config.get("ass", {})
        max_gap_seconds = ass_config.get("max_gap_seconds", 0.5)
        max_words_per_line = ass_config.get("max_words_per_line", 15)
        max_duration_seconds = ass_config.get("max_duration_seconds", 10.0)
        
        # Chọn style dựa trên line_idx
        if line_idx == 0:
            style_name = self.style_top_name
        else:
            style_name = self.style_bottom_name
        
        dialogues = []
        current_line = []
        current_start = None
        current_end = None
        prev_end_time = None

        for i, char_data in enumerate(char_timestamps):
            char = char_data.get("char", "")
            word = char_data.get("word", "")
            start_time = char_data.get("start_time", 0)
            end_time = char_data.get("end_time", 0)

            should_split = False
            if char in ["\n"]:
                should_split = True
            elif prev_end_time is not None:
                time_gap = start_time - prev_end_time
                if time_gap > max_gap_seconds:
                    should_split = True
            elif len(current_line) >= max_words_per_line:
                should_split = True
            elif current_start is not None:
                current_duration = end_time - current_start
                if current_duration > max_duration_seconds:
                    should_split = True
            
            if should_split and current_line and current_start is not None and current_end is not None:
                dialogue = self._create_karaoke_dialogue(
                    current_line, current_start, current_end, style_name
                )
                dialogues.append({
                    "dialogue": dialogue,
                    "start_time": current_start,
                    "line_idx": line_idx
                })
                current_line = []
                current_start = None
                current_end = None
                prev_end_time = None
            
            if char.strip() == "" and not word:
                continue

            if current_start is None:
                current_start = start_time
            current_end = end_time
            current_line.append(char_data)
            prev_end_time = end_time

        if current_line and current_start is not None and current_end is not None:
            dialogue = self._create_karaoke_dialogue(
                current_line, current_start, current_end, style_name
            )
            dialogues.append({
                "dialogue": dialogue,
                "start_time": current_start,
                "line_idx": line_idx
            })
        
        return dialogues
    
    def _create_karaoke_dialogue(self, char_data_list: List[Dict[str, Any]], 
                                 start_time: float, end_time: float,
                                 style_name: str = None) -> str:
        """
        Tạo dialogue line với karaoke effect
        
        Format ASS karaoke: {\K<duration_cs>}từ
        - duration_cs: duration trong centiseconds (1/100 giây)
        - \K tag: karaoke highlight effect
        
        Ví dụ (char mode): {\K50}H{\K30}o{\K40}a
        Ví dụ (word mode): {\K100} anh {\K100} nhó {\K100} ra
        """
        start_ts = seconds_to_ass_timestamp(start_time)
        end_ts = seconds_to_ass_timestamp(end_time)

        # Tạo text với karaoke tags
        # Format: {\K<duration_cs>}char hoặc {\K<duration_cs>} word
        text_parts = []

        for char_data in char_data_list:
            # Kiểm tra xem đây là từ hay ký tự
            word = char_data.get("word")  # Nếu có "word", đây là word mode
            char = char_data.get("char", "")
            
            # Nếu có "word", dùng word; nếu không, dùng char
            text_content = word if word else char
            duration = char_data["duration"]  # seconds
            
            # Convert duration sang centiseconds (1/100 giây)
            duration_cs = int(duration * 100)
            
            # Tạo karaoke tag: {\K<duration_cs>}word hoặc {\K<duration_cs>}char
            # Nếu là word mode, thêm khoảng trắng sau từ
            if word:
                text_parts.append(f"{{\\K{duration_cs}}} {text_content} ")
            else:
                text_parts.append(f"{{\\K{duration_cs}}}{text_content}")

        text = "".join(text_parts)

        # Dialogue line
        # Format: Dialogue: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
        if style_name is None:
            style_name = self.style_name
        dialogue = (f"Dialogue: 0,{start_ts},{end_ts},{style_name},,0,0,0,,{text}")
        
        return dialogue


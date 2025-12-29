"""
JSON to ASS Converter - Bước 3 của pipeline
Convert JSON đã xử lý (từ Gemini) sang file .ass
"""

import json
import logging
import re
from pathlib import Path
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class JSONToASSConverter:
    """Convert JSON đã xử lý sang file .ass"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        ass_config = config.get("ass", {})
        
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
    
    def convert(self, input_json_path: str, output_ass_path: str):
        """
        Convert JSON sang file .ass
        
        Args:
            input_json_path: Đường dẫn file JSON đã xử lý
            output_ass_path: Đường dẫn file .ass output
        """
        input_path = Path(input_json_path)
        if not input_path.exists():
            raise FileNotFoundError(f"File không tồn tại: {input_json_path}")
        
        # Đọc JSON
        logger.info(f"Đang đọc file JSON: {input_json_path}")
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if not isinstance(data, list):
            raise ValueError("JSON phải là một list")
        
        logger.info(f"Đã đọc {len(data)} entries từ JSON")
        
        # Tạo file ASS
        output_path = Path(output_ass_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        lines = []
        
        # ASS Header
        lines.append("[Script Info]")
        lines.append("Title: KaraSub Pipeline Generated Subtitle")
        lines.append("ScriptType: v4.00+")
        lines.append("")
        
        # Styles
        lines.append("[V4+ Styles]")
        lines.append("Format: Name, Fontname, Fontsize, PrimaryColour, "
                    "SecondaryColour, OutlineColour, BackColour, Bold, "
                    "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, "
                    "Angle, BorderStyle, Outline, Shadow, Alignment, "
                    "MarginL, MarginR, MarginV, Encoding")
        
        # Style definition
        style_line = (
            f"Style: {self.style_name},"
            f"{self.font_name},"
            f"{self.font_size},"
            f"{self.primary_color},"
            f"{self.secondary_color},"
            f"{self.outline_color},"
            f"&H80000000,"  # BackColour
            f"{int(self.bold)},"
            f"0,"  # Italic
            f"0,"  # Underline
            f"0,"  # StrikeOut
            f"100,"  # ScaleX
            f"100,"  # ScaleY
            f"0,"  # Spacing
            f"0,"  # Angle
            f"1,"  # BorderStyle
            f"{self.outline},"
            f"{self.shadow},"
            f"{self.alignment},"
            f"0,"  # MarginL
            f"0,"  # MarginR
            f"{self.margin_v},"
            f"1"  # Encoding
        )
        lines.append(style_line)
        lines.append("")
        
        # Events
        lines.append("[Events]")
        lines.append("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")
        lines.append("")
        
        # Convert mỗi entry thành dialogue
        for entry in data:
            if not isinstance(entry, dict):
                logger.warning(f"Entry không phải dict: {entry}")
                continue
            
            # Kiểm tra format mới (có words_timing) hay format cũ (có start/end)
            text_content = entry.get("text_content", entry.get("text", "")).strip()
            words_timing = entry.get("words_timing", [])
            
            if not text_content:
                continue
            
            # Format mới: có words_timing
            if words_timing and len(words_timing) > 0:
                # Tạo karaoke effect với word-level timing
                words = text_content.split()
                
                # Có words_timing - tạo karaoke effect
                # Start time = thời điểm bắt đầu (ước tính từ word đầu tiên)
                # End time = thời điểm word cuối cùng kết thúc
                first_word_end = words_timing[0].get("end_time", "") if words_timing else ""
                last_word_end = words_timing[-1].get("end_time", "") if words_timing else first_word_end
                
                # Ước tính start time từ end_time của word đầu tiên
                # Giả sử mỗi word mất khoảng 0.3-0.5 giây
                if first_word_end:
                    start_ass = self._convert_timestamp_to_ass(first_word_end)
                    # Trừ đi một khoảng thời gian ngắn để làm start time
                    start_seconds = self._parse_timestamp_to_seconds(first_word_end)
                    start_seconds = max(0, start_seconds - 0.3)  # Trừ 0.3 giây
                    start_ass = self._seconds_to_ass_timestamp(start_seconds)
                else:
                    start_ass = "0:00:00.00"
                
                end_ass = self._convert_timestamp_to_ass(last_word_end) if last_word_end else start_ass
                
                if not start_ass or not end_ass:
                    logger.warning(f"Không thể parse timestamp cho entry: {entry.get('line_id', 'unknown')}")
                    continue
                
                # Tạo karaoke text với timing cho từng word
                karaoke_parts = []
                prev_end_time = start_ass
                
                for word_idx, word_timing in enumerate(words_timing):
                    if word_idx >= len(words):
                        break
                    
                    word = words[word_idx]
                    word_end_time_str = word_timing.get("end_time", "")
                    
                    if word_end_time_str:
                        word_end_ass = self._convert_timestamp_to_ass(word_end_time_str)
                        if word_end_ass:
                            # Tính duration từ prev_end_time đến word_end_ass (centiseconds)
                            duration_cs = self._calculate_duration_centiseconds(prev_end_time, word_end_ass)
                            
                            # Thêm word với karaoke timing
                            karaoke_parts.append(f"{{\\K{duration_cs}}}{word}")
                            prev_end_time = word_end_ass
                        else:
                            karaoke_parts.append(word)
                    else:
                        karaoke_parts.append(word)
                
                # Join các phần còn lại nếu có
                if len(words) > len(words_timing):
                    remaining_words = " ".join(words[len(words_timing):])
                    karaoke_parts.append(remaining_words)
                
                karaoke_text = " ".join(karaoke_parts)
                
                # Tạo dialogue line với karaoke effect
                dialogue = f"Dialogue: 0,{start_ass},{end_ass},{self.style_name},,0,0,0,,{karaoke_text}"
                lines.append(dialogue)
            
            else:
                # Format cũ: có start/end
                start_str = entry.get("start", "")
                end_str = entry.get("end", "")
                
                if not start_str or not end_str:
                    logger.warning(f"Entry thiếu timestamp: {entry}")
                    continue
                
                # Convert timestamp từ "MM:SS.mm" sang ASS format "H:MM:SS.mm"
                start_ass = self._convert_timestamp_to_ass(start_str)
                end_ass = self._convert_timestamp_to_ass(end_str)
                
                if not start_ass or not end_ass:
                    logger.warning(f"Không thể parse timestamp: start={start_str}, end={end_str}")
                    continue
                
                # Tạo dialogue line
                dialogue = f"Dialogue: 0,{start_ass},{end_ass},{self.style_name},,0,0,0,,{text_content}"
                lines.append(dialogue)
        
        # Ghi file
        with open(output_path, 'w', encoding='utf-8-sig') as f:  # utf-8-sig để có BOM cho Windows
            f.write('\n'.join(lines))
        
        logger.info(f"Pipeline Bước 3 hoàn thành: Đã tạo file ASS với {len([e for e in data if e.get('text', '').strip()])} dialogue lines")
        logger.info(f"File output: {output_path}")
    
    def _convert_timestamp_to_ass(self, timestamp_str: str) -> str:
        """
        Convert timestamp từ "MM:SS.mm" sang ASS format "H:MM:SS.mm"
        
        Args:
            timestamp_str: Format "MM:SS.mm" hoặc "H:MM:SS.mm"
        
        Returns:
            ASS timestamp format "H:MM:SS.mm"
        """
        # Parse timestamp
        # Có thể là "MM:SS.mm" hoặc "H:MM:SS.mm"
        parts = timestamp_str.split(':')
        
        if len(parts) == 2:
            # Format "MM:SS.mm"
            minutes = int(parts[0])
            seconds_part = parts[1]
            hours = minutes // 60
            minutes = minutes % 60
        elif len(parts) == 3:
            # Format "H:MM:SS.mm"
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds_part = parts[2]
        else:
            logger.warning(f"Timestamp format không hợp lệ: {timestamp_str}")
            return ""
        
        # Parse seconds và milliseconds
        seconds_parts = seconds_part.split('.')
        if len(seconds_parts) == 2:
            seconds = int(seconds_parts[0])
            centiseconds = int(seconds_parts[1].ljust(2, '0')[:2])  # Đảm bảo 2 chữ số
        else:
            seconds = int(seconds_parts[0])
            centiseconds = 0
        
        # Format ASS: "H:MM:SS.mm" (centiseconds)
        return f"{hours}:{minutes:02d}:{seconds:02d}.{centiseconds:02d}"
    
    def _parse_timestamp_to_seconds(self, timestamp_str: str) -> float:
        """Parse timestamp string thành số giây"""
        parts = timestamp_str.split(':')
        
        if len(parts) == 2:
            minutes = int(parts[0])
            seconds_part = parts[1]
            hours = minutes // 60
            minutes = minutes % 60
        elif len(parts) == 3:
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds_part = parts[2]
        else:
            return 0.0
        
        seconds_parts = seconds_part.split('.')
        seconds = int(seconds_parts[0])
        milliseconds = float(seconds_parts[1]) if len(seconds_parts) > 1 else 0.0
        
        return hours * 3600 + minutes * 60 + seconds + milliseconds / 100.0
    
    def _seconds_to_ass_timestamp(self, seconds: float) -> str:
        """Convert seconds thành ASS timestamp format"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        centiseconds = int((secs % 1) * 100)
        return f"{hours}:{minutes:02d}:{int(secs):02d}.{centiseconds:02d}"
    
    def _calculate_duration_centiseconds(self, start_ass: str, end_ass: str) -> int:
        """Tính duration giữa 2 ASS timestamps (centiseconds)"""
        start_seconds = self._parse_ass_timestamp_to_seconds(start_ass)
        end_seconds = self._parse_ass_timestamp_to_seconds(end_ass)
        duration_seconds = max(0, end_seconds - start_seconds)
        return int(duration_seconds * 100)  # Convert to centiseconds
    
    def _parse_ass_timestamp_to_seconds(self, ass_timestamp: str) -> float:
        """Parse ASS timestamp "H:MM:SS.mm" thành seconds"""
        parts = ass_timestamp.split(':')
        if len(parts) != 3:
            return 0.0
        
        hours = int(parts[0])
        minutes = int(parts[1])
        seconds_part = parts[2].split('.')
        seconds = int(seconds_part[0])
        centiseconds = int(seconds_part[1]) if len(seconds_part) > 1 else 0
        
        return hours * 3600 + minutes * 60 + seconds + centiseconds / 100.0


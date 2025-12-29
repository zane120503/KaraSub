"""
Timestamp Detector - Xác định timestamp bắt đầu/kết thúc cho từng chữ
Dựa trên sự thay đổi màu liên tục giữa các frame
"""

import logging
import numpy as np
from typing import List, Dict, Any, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)


class TimestampDetector:
    """Xác định timestamp cho từng chữ dựa trên thay đổi màu"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        timestamp_config = config.get("timestamp", {})
        
        # Timestamp mode: "char" (từng ký tự) hoặc "word" (từng từ)
        self.timestamp_mode = timestamp_config.get("timestamp_mode", "char")
        
        self.min_char_duration = timestamp_config.get("min_char_duration", 0.1)
        self.max_char_duration = timestamp_config.get("max_char_duration", 2.0)
        self.merge_threshold = timestamp_config.get("merge_threshold", 0.05)
        
        # Options
        self.use_color_transitions = timestamp_config.get("use_color_transitions", True)
        self.smooth_transitions = timestamp_config.get("smooth_transitions", True)
        self.min_highlight_frames = timestamp_config.get("min_highlight_frames", 2)
        
        # Merge segments options
        self.merge_segments = timestamp_config.get("merge_segments", True)
        self.segment_merge_similarity = timestamp_config.get("segment_merge_similarity", 0.95)
        self.segment_merge_max_gap = timestamp_config.get("segment_merge_max_gap", 5)
        
        logger.info(f"Timestamp mode: {self.timestamp_mode}")

    def detect_timestamps(self, ocr_results: List[Dict[str, Any]], 
                         color_timeline: List[Dict[str, Any]],
                         fps: Optional[float] = None) -> List[Dict[str, Any]]:
        """
        Xác định timestamp cho từng chữ/từ dựa trên:
        1. Text được nhận diện
        2. Thay đổi màu (highlight) liên tục giữa các frame
        
        Args:
            ocr_results: Kết quả OCR
            color_timeline: Kết quả color tracking
        
        Returns:
            List[Dict] với mỗi item có:
                - char/word: Ký tự hoặc từ (tùy mode)
                - start_time: Thời gian bắt đầu (giây)
                - end_time: Thời gian kết thúc (giây)
                - duration: Độ dài (giây)
                - confidence: Độ tin cậy (0-1)
        """
        if self.timestamp_mode == "word":
            logger.info("Detecting timestamps for each word based on color transitions...")
        else:
            logger.info("Detecting timestamps for each character based on color transitions...")
        
        # Lấy FPS từ ocr_results hoặc color_timeline
        if fps is None:
            if ocr_results and len(ocr_results) > 0:
                # Try to get from frames_data if passed
                pass
            # FPS sẽ được tính trong _detect_with_color_transitions

        if self.use_color_transitions:
            char_timestamps = self._detect_with_color_transitions(ocr_results, color_timeline, fps)
        else:
            char_timestamps = self._detect_simple(ocr_results, color_timeline)
        
        # Nếu mode = "word", nhóm ký tự thành từ
        if self.timestamp_mode == "word":
            return self._group_chars_to_words(char_timestamps)
        else:
            return char_timestamps

    def _detect_with_color_transitions(self, ocr_results: List[Dict[str, Any]],
                                      color_timeline: List[Dict[str, Any]],
                                      fps: Optional[float] = None) -> List[Dict[str, Any]]:
        """
        Xác định timestamp dựa trên sự thay đổi màu liên tục
        Công thức: start_time = first_frame_highlight / fps
                   end_time = last_frame_highlight / fps
        """
        char_timestamps = []
        
        # Lấy FPS từ color_timeline hoặc ocr_results (nếu có)
        if fps is None:
            # Try to get from first frame's metadata
            if color_timeline and len(color_timeline) > 0:
                # Tính FPS từ timestamps và frame numbers
                if len(color_timeline) > 1:
                    frame_diff = color_timeline[1].get("frame_num", 1) - color_timeline[0].get("frame_num", 0)
                    time_diff = color_timeline[1].get("timestamp", 0) - color_timeline[0].get("timestamp", 0)
                    if frame_diff > 0 and time_diff > 0:
                        fps = frame_diff / time_diff
                        logger.info(f"Calculated FPS from timeline: {fps:.2f}")
        
        if fps is None or fps <= 0:
            logger.warning("FPS not available, using default 30 FPS")
            fps = 30.0
        
        # Group frames theo text để xác định từng dòng/câu
        text_segments = self._group_text_segments(ocr_results, color_timeline)
        
        # Với mỗi segment, phân tích từng ký tự dựa trên color transitions
        for segment in text_segments:
            text = segment["text"]
            segment_frames = segment["frames"]
            
            if not text or not segment_frames:
                continue
            
            # Lấy color timeline cho segment này
            segment_colors = [color_timeline[i] for i in segment_frames if i < len(color_timeline)]
            
            if not segment_colors:
                continue
            
            # Phân tích từng ký tự với interpolation tốt hơn
            for char_idx, char in enumerate(text):
                # Tìm các frame mà ký tự này được highlight
                highlight_frames = []
                highlight_frame_indices = []
                
                for frame_idx, frame_data in enumerate(segment_colors):
                    is_highlighted = frame_data.get("is_highlighted", [])
                    if char_idx < len(is_highlighted) and is_highlighted[char_idx]:
                        highlight_frames.append(frame_data)
                        highlight_frame_indices.append(segment_frames[frame_idx] if frame_idx < len(segment_frames) else 0)
                
                if highlight_frames and len(highlight_frames) >= self.min_highlight_frames:
                    # Cải thiện: Tìm start và end chính xác hơn
                    # Start: Frame đầu tiên highlight (có thể là frame trước đó một chút)
                    # End: Frame cuối cùng highlight (có thể là frame sau đó một chút)
                    first_frame = highlight_frames[0]
                    last_frame = highlight_frames[-1]
                    
                    # Tìm frame index trong segment
                    first_frame_idx = segment_colors.index(first_frame)
                    last_frame_idx = segment_colors.index(last_frame)
                    
                    # Interpolation: Nếu có frame trước/sau, điều chỉnh timestamp
                    # Start: Nếu frame trước đó cũng highlight, dùng frame trước
                    if first_frame_idx > 0:
                        prev_frame = segment_colors[first_frame_idx - 1]
                        prev_highlighted = prev_frame.get("is_highlighted", [])
                        if char_idx < len(prev_highlighted) and prev_highlighted[char_idx]:
                            first_frame = prev_frame
                    
                    # End: Nếu frame sau đó cũng highlight, dùng frame sau
                    if last_frame_idx < len(segment_colors) - 1:
                        next_frame = segment_colors[last_frame_idx + 1]
                        next_highlighted = next_frame.get("is_highlighted", [])
                        if char_idx < len(next_highlighted) and next_highlighted[char_idx]:
                            last_frame = next_frame
                    
                    # Tính timestamp
                    if fps and "frame_num" in first_frame:
                        start_frame_num = first_frame.get("frame_num", 0)
                        end_frame_num = last_frame.get("frame_num", start_frame_num)
                        
                        start_time = start_frame_num / fps
                        end_time = end_frame_num / fps
                    else:
                        start_time = first_frame["timestamp"]
                        end_time = last_frame["timestamp"]
                    
                    duration = end_time - start_time
                    
                    # Đảm bảo duration trong khoảng cho phép
                    duration = max(self.min_char_duration, 
                                 min(duration, self.max_char_duration))
                    end_time = start_time + duration
                    
                    # Confidence dựa trên số frame highlight và độ dài segment
                    highlight_ratio = len(highlight_frames) / max(1, len(segment_colors))
                    confidence = min(1.0, highlight_ratio * 1.2)  # Tăng confidence nếu highlight nhiều
                    
                    char_timestamps.append({
                        "char": char,
                        "start_time": start_time,
                        "end_time": end_time,
                        "duration": duration,
                        "confidence": confidence,
                        "frame_start": first_frame.get("frame_num"),
                        "frame_end": last_frame.get("frame_num"),
                        "line_idx": segment.get("line_idx", 0)  # Thêm line_idx từ segment
                    })
                else:
                    # Không có highlight, ước tính dựa trên segment duration
                    # Cải thiện: Interpolate dựa trên vị trí ký tự trong text
                    segment_start = segment_colors[0]["timestamp"]
                    segment_end = segment_colors[-1]["timestamp"]
                    segment_duration = segment_end - segment_start
                    
                    num_chars = len(text)
                    if num_chars > 0:
                        # Chia đều thời gian, nhưng điều chỉnh dựa trên độ dài từ
                        # Giả sử mỗi ký tự có thời gian tương đương
                        char_duration = segment_duration / num_chars
                        char_duration = max(self.min_char_duration,
                                          min(char_duration, self.max_char_duration))
                        
                        char_start = segment_start + (char_idx * char_duration)
                    else:
                        char_duration = self.min_char_duration
                        char_start = segment_start
                    
                    char_timestamps.append({
                        "char": char,
                        "start_time": char_start,
                        "end_time": char_start + char_duration,
                        "duration": char_duration,
                        "confidence": 0.3,  # Low confidence vì không có highlight
                        "line_idx": segment.get("line_idx", 0)  # Thêm line_idx từ segment
                    })
        
        # Smooth timestamps nếu cần
        if self.smooth_transitions:
            char_timestamps = self._smooth_timestamps(char_timestamps)
        
        logger.info(f"Detected timestamps for {len(char_timestamps)} characters")
        return char_timestamps

    def _group_text_segments(self, ocr_results: List[Dict[str, Any]],
                            color_timeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Group frames theo text segments
        Cải thiện: 
        - Merge các segment có text giống nhau nếu chúng gần nhau
        - Xử lý nhiều dòng: Chỉ xuất dòng đang active (có highlight)
        - Tránh lặp dòng không thay đổi
        """
        from difflib import SequenceMatcher
        
        # Xử lý riêng từng dòng nếu có nhiều dòng
        text_lines_list = [ocr.get("text_lines", []) for ocr in ocr_results]
        has_multiline = any(len(lines) > 1 for lines in text_lines_list if lines)
        
        if has_multiline:
            # Xử lý nhiều dòng: Tách riêng từng dòng và chỉ xuất dòng active
            return self._group_multiline_segments(ocr_results, color_timeline)
        
        # Xử lý đơn dòng (logic cũ)
        segments = []
        current_text = ""
        current_start_idx = None
        
        # Ngưỡng similarity để merge segments (0-1)
        merge_similarity_threshold = self.segment_merge_similarity
        # Khoảng cách tối đa giữa các segment để merge (số frame)
        max_gap_for_merge = self.segment_merge_max_gap
        
        for i, (ocr, color) in enumerate(zip(ocr_results, color_timeline)):
            text = ocr.get("text", "").strip()
            
            if text != current_text:
                # Kết thúc segment cũ
                if current_text and current_start_idx is not None:
                    segments.append({
                        "text": current_text,
                        "start": ocr_results[current_start_idx]["timestamp"],
                        "end": ocr_results[i-1]["timestamp"] if i > 0 else 0,
                        "frames": list(range(current_start_idx, i))
                    })
                
                # Bắt đầu segment mới
                if text:
                    current_text = text
                    current_start_idx = i
                else:
                    current_text = ""
                    current_start_idx = None
        
        # Thêm segment cuối
        if current_text and current_start_idx is not None:
            segments.append({
                "text": current_text,
                "start": ocr_results[current_start_idx]["timestamp"],
                "end": ocr_results[-1]["timestamp"],
                "frames": list(range(current_start_idx, len(ocr_results)))
            })
        
        # Merge các segment có text giống nhau nếu chúng gần nhau (nếu bật)
        if not self.merge_segments:
            return segments
        
        merged_segments = []
        i = 0
        
        while i < len(segments):
            current_segment = segments[i]
            merged_segment = current_segment.copy()
            
            # Tìm các segment tiếp theo có text giống nhau và gần nhau
            j = i + 1
            while j < len(segments):
                next_segment = segments[j]
                
                # Kiểm tra similarity
                text1 = current_segment["text"].lower().strip()
                text2 = next_segment["text"].lower().strip()
                
                if not text1 or not text2:
                    break
                
                similarity = SequenceMatcher(None, text1, text2).ratio()
                
                # Kiểm tra khoảng cách (số frame giữa 2 segment)
                gap = next_segment["frames"][0] - current_segment["frames"][-1]
                
                # Merge nếu text giống nhau và gần nhau
                if similarity >= merge_similarity_threshold and gap <= max_gap_for_merge:
                    # Merge: mở rộng frames và end time
                    merged_segment["frames"].extend(next_segment["frames"])
                    merged_segment["end"] = next_segment["end"]
                    # Giữ text từ segment đầu (hoặc text dài hơn)
                    if len(next_segment["text"]) > len(merged_segment["text"]):
                        merged_segment["text"] = next_segment["text"]
                    j += 1
                else:
                    break
            
            merged_segments.append(merged_segment)
            i = j
        
        logger.info(f"Text segments: {len(segments)} -> {len(merged_segments)} "
                   f"(merged {len(segments) - len(merged_segments)} segments)")
        
        return merged_segments
    
    def _group_multiline_segments(self, ocr_results: List[Dict[str, Any]],
                                  color_timeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Group frames theo text segments cho nhiều dòng
        Chỉ xuất dòng đang active (có highlight) để tránh lặp dòng không thay đổi
        """
        from difflib import SequenceMatcher
        
        segments = []
        
        # Lấy số dòng (giả sử tất cả frame có cùng số dòng)
        max_lines = 0
        for ocr in ocr_results:
            lines = ocr.get("text_lines", [])
            if lines:
                max_lines = max(max_lines, len(lines))
        
        if max_lines == 0:
            # Không có dòng nào, trả về empty
            return []
        
        # Xử lý từng dòng riêng biệt
        for line_idx in range(max_lines):
            line_segments = []
            current_line_text = ""
            current_start_idx = None
            
            for i, (ocr, color) in enumerate(zip(ocr_results, color_timeline)):
                text_lines = ocr.get("text_lines", [])
                
                # Lấy text của dòng này
                line_text = ""
                if line_idx < len(text_lines):
                    line_text = text_lines[line_idx].strip() if isinstance(text_lines[line_idx], str) else str(text_lines[line_idx]).strip()
                
                # Kiểm tra dòng này có đang active (có highlight) không
                is_highlighted = color.get("is_highlighted", [])
                text_lines_full = ocr.get("text_lines", [])
                line_char_ranges = color.get("line_char_ranges", [])
                line_highlight_ratios = color.get("line_highlight_ratios", [])
                
                # Xác định dòng active dựa trên highlight ratio theo từng dòng
                is_active = False
                highlight_ratio = 0.0
                if line_idx < len(line_highlight_ratios):
                    highlight_ratio = line_highlight_ratios[line_idx]
                    is_active = highlight_ratio >= 0.3
                else:
                    # Fallback: tính thủ công bằng is_highlighted + offset (có space giữa các dòng)
                    if line_idx < len(text_lines_full):
                        if line_char_ranges and line_idx < len(line_char_ranges):
                            start, end = line_char_ranges[line_idx]
                        else:
                            start = 0
                            for li, line_text in enumerate(text_lines_full):
                                if li == line_idx:
                                    break
                                start += len(str(line_text))
                                if li < len(text_lines_full) - 1:
                                    start += 1  # space separator
                            end = start + len(str(text_lines_full[line_idx]))
                        if start < len(is_highlighted) and end > start:
                            segment = is_highlighted[start:min(end, len(is_highlighted))]
                            highlight_ratio = sum(segment) / max(1, len(segment))
                            is_active = highlight_ratio >= 0.3
                
                if i < 3:
                    logger.debug(f"Frame {i}, Line {line_idx}: highlight_ratio={highlight_ratio:.2f}, is_active={is_active}")
                
                # QUAN TRỌNG: Chỉ xuất dòng đang active (đang chạy màu)
                # Bỏ qua dòng không active để tránh lặp dòng
                # Ví dụ: Dòng dưới xuất hiện trong OCR nhưng chưa chạy màu → Không xuất
                
                if not is_active:
                    # Dòng không active (không chạy màu), bỏ qua
                    # Điều này tránh lặp dòng khi:
                    # - Frame 0-29: Dòng trên chạy màu, dòng dưới chưa chạy → Không xuất dòng dưới
                    # - Frame 30-59: Dòng dưới chạy màu → Chỉ xuất dòng dưới khi nó active
                    if current_line_text and current_start_idx is not None:
                        # Kết thúc segment cũ (dòng đã hết active)
                        line_segments.append({
                            "text": current_line_text,
                            "start": ocr_results[current_start_idx]["timestamp"],
                            "end": ocr_results[i-1]["timestamp"] if i > 0 else 0,
                            "frames": list(range(current_start_idx, i)),
                            "line_idx": line_idx
                        })
                        current_line_text = ""
                        current_start_idx = None
                    continue
                
                # Dòng đang active (đang chạy màu), xử lý bình thường
                if not line_text:
                    # Dòng active nhưng không có text, bỏ qua
                    if current_line_text and current_start_idx is not None:
                        line_segments.append({
                            "text": current_line_text,
                            "start": ocr_results[current_start_idx]["timestamp"],
                            "end": ocr_results[i-1]["timestamp"] if i > 0 else 0,
                            "frames": list(range(current_start_idx, i)),
                            "line_idx": line_idx
                        })
                        current_line_text = ""
                        current_start_idx = None
                    continue
                
                # Dòng đang active, xử lý như bình thường
                if line_text != current_line_text:
                    # Kết thúc segment cũ
                    if current_line_text and current_start_idx is not None:
                        line_segments.append({
                            "text": current_line_text,
                            "start": ocr_results[current_start_idx]["timestamp"],
                            "end": ocr_results[i-1]["timestamp"] if i > 0 else 0,
                            "frames": list(range(current_start_idx, i)),
                            "line_idx": line_idx
                        })
                    
                    # Bắt đầu segment mới
                    if line_text:
                        current_line_text = line_text
                        current_start_idx = i
                    else:
                        current_line_text = ""
                        current_start_idx = None
            
            # Thêm segment cuối
            if current_line_text and current_start_idx is not None:
                line_segments.append({
                    "text": current_line_text,
                    "start": ocr_results[current_start_idx]["timestamp"],
                    "end": ocr_results[-1]["timestamp"],
                    "frames": list(range(current_start_idx, len(ocr_results))),
                    "line_idx": line_idx
                })
            
            # Merge các segment có text giống nhau nếu gần nhau
            merged_line_segments = []
            i = 0
            while i < len(line_segments):
                current_segment = line_segments[i]
                merged_segment = current_segment.copy()
                
                j = i + 1
                while j < len(line_segments):
                    next_segment = line_segments[j]
                    
                    text1 = current_segment["text"].lower().strip()
                    text2 = next_segment["text"].lower().strip()
                    
                    if not text1 or not text2:
                        break
                    
                    similarity = SequenceMatcher(None, text1, text2).ratio()
                    gap = next_segment["frames"][0] - current_segment["frames"][-1]
                    
                    if similarity >= self.segment_merge_similarity and gap <= self.segment_merge_max_gap:
                        merged_segment["frames"].extend(next_segment["frames"])
                        merged_segment["end"] = next_segment["end"]
                        if len(next_segment["text"]) > len(merged_segment["text"]):
                            merged_segment["text"] = next_segment["text"]
                        j += 1
                    else:
                        break
                
                merged_line_segments.append(merged_segment)
                i = j
            
            segments.extend(merged_line_segments)
        
        # Sắp xếp segments theo timestamp
        segments.sort(key=lambda x: x["start"])
        
        logger.info(f"Multiline segments: {len(segments)} segments from {max_lines} lines")
        return segments

    def _detect_simple(self, ocr_results: List[Dict[str, Any]],
                      color_timeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Phương pháp đơn giản: chia đều thời gian cho các ký tự
        (Fallback khi không dùng color transitions)
        """
        char_timestamps = []
        text_segments = self._group_text_segments(ocr_results, color_timeline)
        
        for segment in text_segments:
            text = segment["text"]
            start_time = segment["start"]
            end_time = segment["end"]
            duration = end_time - start_time
            
            if not text or duration <= 0:
                continue
            
            num_chars = len(text)
            char_duration = duration / num_chars
            char_duration = max(self.min_char_duration,
                              min(char_duration, self.max_char_duration))
            
            for idx, char in enumerate(text):
                char_start = start_time + (idx * char_duration)
                char_end = char_start + char_duration
                
                char_timestamps.append({
                    "char": char,
                    "start_time": char_start,
                    "end_time": char_end,
                    "duration": char_duration,
                    "confidence": 0.5,
                    "line_idx": segment.get("line_idx", 0)  # Thêm line_idx từ segment
                })
        
        return char_timestamps

    def _group_chars_to_words(self, char_timestamps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Nhóm ký tự thành từ và tính timestamp cho từng từ
        
        Args:
            char_timestamps: List timestamp cho từng ký tự
        
        Returns:
            List[Dict] với mỗi item là một từ:
                - word: Từ
                - start_time: Thời gian bắt đầu (giây)
                - end_time: Thời gian kết thúc (giây)
                - duration: Độ dài (giây)
                - confidence: Độ tin cậy trung bình (0-1)
        """
        if not char_timestamps:
            return []
        
        word_timestamps = []
        current_word = []
        current_word_start = None
        current_word_end = None
        
        for char_data in char_timestamps:
            char = char_data.get("char", "")
            start_time = char_data.get("start_time", 0)
            end_time = char_data.get("end_time", 0)
            confidence = char_data.get("confidence", 0.5)
            
            # Nếu là khoảng trắng hoặc ký tự đặc biệt, kết thúc từ hiện tại
            if char.strip() == "" or char in ["\n", "\t"]:
                if current_word:
                    # Tính timestamp cho từ
                    word_text = "".join([c["char"] for c in current_word])
                    word_start = current_word_start if current_word_start is not None else start_time
                    word_end = current_word_end if current_word_end is not None else end_time
                    word_duration = word_end - word_start
                    word_confidence = sum([c.get("confidence", 0.5) for c in current_word]) / len(current_word)
                    
                    # Đảm bảo duration trong khoảng cho phép
                    word_duration = max(self.min_char_duration, 
                                     min(word_duration, self.max_char_duration))
                    word_end = word_start + word_duration
                    
                    # Lấy line_idx từ char đầu tiên trong từ
                    line_idx = current_word[0].get("line_idx", 0) if current_word else 0
                    
                    word_timestamps.append({
                        "word": word_text,
                        "char": word_text,  # Giữ "char" để tương thích với ASS generator
                        "start_time": word_start,
                        "end_time": word_end,
                        "duration": word_duration,
                        "confidence": word_confidence,
                        "line_idx": line_idx  # Thêm line_idx
                    })
                    
                    current_word = []
                    current_word_start = None
                    current_word_end = None
                
                # Bỏ qua khoảng trắng
                continue
            
            # Thêm ký tự vào từ hiện tại
            current_word.append(char_data)
            if current_word_start is None:
                current_word_start = start_time
            current_word_end = end_time
        
        # Thêm từ cuối cùng nếu còn
        if current_word:
            word_text = "".join([c["char"] for c in current_word])
            word_start = current_word_start if current_word_start is not None else 0
            word_end = current_word_end if current_word_end is not None else word_start + self.min_char_duration
            word_duration = word_end - word_start
            word_confidence = sum([c.get("confidence", 0.5) for c in current_word]) / len(current_word)
            
            # Đảm bảo duration trong khoảng cho phép
            word_duration = max(self.min_char_duration, 
                             min(word_duration, self.max_char_duration))
            word_end = word_start + word_duration
            
            # Lấy line_idx từ char đầu tiên trong từ
            line_idx = current_word[0].get("line_idx", 0) if current_word else 0
            
            word_timestamps.append({
                "word": word_text,
                "char": word_text,  # Giữ "char" để tương thích với ASS generator
                "start_time": word_start,
                "end_time": word_end,
                "duration": word_duration,
                "confidence": word_confidence,
                "line_idx": line_idx  # Thêm line_idx
            })
        
        logger.info(f"Grouped {len(char_timestamps)} characters into {len(word_timestamps)} words")
        return word_timestamps

    def _smooth_timestamps(self, char_timestamps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Làm mượt timestamps để tránh nhảy nhót
        """
        if len(char_timestamps) < 3:
            return char_timestamps
        
        smoothed = []
        
        for i, char_data in enumerate(char_timestamps):
            if i == 0:
                smoothed.append(char_data)
                continue
            
            prev = smoothed[-1]
            current = char_data
            
            # Đảm bảo start_time không nhỏ hơn end_time của ký tự trước
            min_start = prev["end_time"] + self.merge_threshold
            if current["start_time"] < min_start:
                # Điều chỉnh duration để không overlap
                current["start_time"] = min_start
                current["end_time"] = max(current["end_time"], 
                                        current["start_time"] + self.min_char_duration)
                current["duration"] = current["end_time"] - current["start_time"]
            
            smoothed.append(current)
        
        return smoothed

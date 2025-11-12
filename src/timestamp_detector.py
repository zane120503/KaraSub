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
        
        self.min_char_duration = timestamp_config.get("min_char_duration", 0.1)
        self.max_char_duration = timestamp_config.get("max_char_duration", 2.0)
        self.merge_threshold = timestamp_config.get("merge_threshold", 0.05)
        
        # Options
        self.use_color_transitions = timestamp_config.get("use_color_transitions", True)
        self.smooth_transitions = timestamp_config.get("smooth_transitions", True)
        self.min_highlight_frames = timestamp_config.get("min_highlight_frames", 2)

    def detect_timestamps(self, ocr_results: List[Dict[str, Any]], 
                         color_timeline: List[Dict[str, Any]],
                         fps: Optional[float] = None) -> List[Dict[str, Any]]:
        """
        Xác định timestamp cho từng chữ dựa trên:
        1. Text được nhận diện
        2. Thay đổi màu (highlight) liên tục giữa các frame
        
        Args:
            ocr_results: Kết quả OCR
            color_timeline: Kết quả color tracking
        
        Returns:
            List[Dict] với mỗi item có:
                - char: Ký tự
                - start_time: Thời gian bắt đầu (giây)
                - end_time: Thời gian kết thúc (giây)
                - duration: Độ dài (giây)
                - confidence: Độ tin cậy (0-1)
        """
        logger.info("Detecting timestamps for each character based on color transitions...")
        
        # Lấy FPS từ ocr_results hoặc color_timeline
        if fps is None:
            if ocr_results and len(ocr_results) > 0:
                # Try to get from frames_data if passed
                pass
            # FPS sẽ được tính trong _detect_with_color_transitions

        if self.use_color_transitions:
            return self._detect_with_color_transitions(ocr_results, color_timeline, fps)
        else:
            return self._detect_simple(ocr_results, color_timeline)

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
            
            # Phân tích từng ký tự
            for char_idx, char in enumerate(text):
                # Tìm các frame mà ký tự này được highlight
                highlight_frames = []
                
                for frame_data in segment_colors:
                    is_highlighted = frame_data.get("is_highlighted", [])
                    if char_idx < len(is_highlighted) and is_highlighted[char_idx]:
                        highlight_frames.append(frame_data)
                
                if highlight_frames and len(highlight_frames) >= self.min_highlight_frames:
                    # Công thức: start_time = first_frame_highlight / fps
                    #            end_time = last_frame_highlight / fps
                    first_frame = highlight_frames[0]
                    last_frame = highlight_frames[-1]
                    
                    # Lấy frame number và tính timestamp
                    if fps and "frame_num" in first_frame:
                        # Tính từ frame number và fps
                        start_frame_num = first_frame.get("frame_num", 0)
                        end_frame_num = last_frame.get("frame_num", start_frame_num)
                        
                        start_time = start_frame_num / fps
                        end_time = end_frame_num / fps
                    else:
                        # Fallback: dùng timestamp trực tiếp
                        start_time = first_frame["timestamp"]
                        end_time = last_frame["timestamp"]
                    
                    duration = end_time - start_time
                    
                    # Đảm bảo duration trong khoảng cho phép
                    duration = max(self.min_char_duration, 
                                 min(duration, self.max_char_duration))
                    end_time = start_time + duration
                    
                    # Confidence dựa trên số frame highlight
                    confidence = min(1.0, len(highlight_frames) / max(1, len(segment_colors)))
                    
                    char_timestamps.append({
                        "char": char,
                        "start_time": start_time,
                        "end_time": end_time,
                        "duration": duration,
                        "confidence": confidence,
                        "frame_start": first_frame.get("frame_num"),
                        "frame_end": last_frame.get("frame_num")
                    })
                else:
                    # Không có highlight, ước tính dựa trên segment duration
                    segment_start = segment_colors[0]["timestamp"]
                    segment_end = segment_colors[-1]["timestamp"]
                    segment_duration = segment_end - segment_start
                    
                    num_chars = len(text)
                    char_duration = segment_duration / num_chars
                    char_duration = max(self.min_char_duration,
                                      min(char_duration, self.max_char_duration))
                    
                    char_start = segment_start + (char_idx * char_duration)
                    
                    char_timestamps.append({
                        "char": char,
                        "start_time": char_start,
                        "end_time": char_start + char_duration,
                        "duration": char_duration,
                        "confidence": 0.3  # Low confidence vì không có highlight
                    })
        
        # Smooth timestamps nếu cần
        if self.smooth_transitions:
            char_timestamps = self._smooth_timestamps(char_timestamps)
        
        logger.info(f"Detected timestamps for {len(char_timestamps)} characters")
        return char_timestamps

    def _group_text_segments(self, ocr_results: List[Dict[str, Any]],
                            color_timeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group frames theo text segments"""
        segments = []
        current_text = ""
        current_start_idx = None
        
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
                    "confidence": 0.5
                })
        
        return char_timestamps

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

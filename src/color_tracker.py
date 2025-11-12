"""
Color Tracker - Theo dõi sự thay đổi màu chữ theo thời gian
Sử dụng HSV color space và mask theo Hue để phát hiện highlight
"""

import logging
import cv2
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)


class ColorTracker:
    """Theo dõi thay đổi màu chữ để xác định khi nào chữ được highlight"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        color_config = config.get("color_tracking", {})
        
        # Màu trong RGB
        self.default_color_rgb = np.array(color_config.get("default_color", [255, 255, 255]))
        self.highlight_color_rgb = np.array(color_config.get("highlight_color", [0, 255, 255]))
        
        # Chuyển sang HSV để tracking chính xác hơn
        self.default_color_hsv = self._rgb_to_hsv(self.default_color_rgb)
        self.highlight_color_hsv = self._rgb_to_hsv(self.highlight_color_rgb)
        
        # Ngưỡng trong HSV space
        self.hue_threshold = color_config.get("hue_threshold", 15)  # Độ lệch Hue cho phép
        self.saturation_threshold = color_config.get("saturation_threshold", 50)  # Min saturation
        self.value_threshold = color_config.get("value_threshold", 100)  # Min brightness
        
        # Ngưỡng trong RGB (fallback)
        self.color_threshold = color_config.get("color_threshold", 30)
        self.min_frames_for_change = color_config.get("min_frames_for_change", 2)
        
        # Options
        self.use_hsv = color_config.get("use_hsv", True)  # Sử dụng HSV thay vì RGB
        self.use_box_average = color_config.get("use_box_average", True)  # Tính trung bình theo box

    def _rgb_to_hsv(self, rgb: np.ndarray) -> np.ndarray:
        """Convert RGB to HSV"""
        rgb_uint8 = rgb.astype(np.uint8).reshape(1, 1, 3)
        hsv = cv2.cvtColor(rgb_uint8, cv2.COLOR_RGB2HSV)
        return hsv[0, 0]

    def track_colors(self, frames_data: Dict[str, Any], ocr_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Theo dõi màu chữ trong mỗi frame
        Tách chữ thành ký tự và tính màu trung bình theo bounding box
        
        Args:
            frames_data: Dict từ VideoProcessor
            ocr_results: List từ OCREngine.process_frames()
        
        Returns:
            List[Dict] với mỗi item có:
                - frame_num: Số frame
                - timestamp: Thời gian
                - text: Text
                - char_colors: List màu của từng ký tự (RGB)
                - char_colors_hsv: List màu của từng ký tự (HSV)
                - is_highlighted: List boolean cho từng ký tự
                - char_boxes: List bounding boxes cho từng ký tự
        """
        frames = frames_data.get("frames", [])
        color_timeline = []

        logger.info("Tracking color changes using HSV color space...")

        for i, (frame_data, ocr_result) in enumerate(zip(frames, ocr_results)):
            frame = frame_data["image"]
            text = ocr_result.get("text", "")
            boxes = ocr_result.get("boxes", [])
            char_positions = ocr_result.get("char_positions", [])

            # Convert frame to HSV
            frame_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            char_colors_rgb = []
            char_colors_hsv = []
            is_highlighted = []
            char_boxes = []

            # Tách text thành ký tự và map với boxes
            if boxes and text:
                # Map text với boxes (mỗi box có thể chứa một từ hoặc nhiều ký tự)
                char_to_box_map = self._map_chars_to_boxes(text, boxes)
                
                for char_idx, char in enumerate(text):
                    box = char_to_box_map.get(char_idx)
                    
                    if box is not None:
                        # Tính màu trung bình trong bounding box
                        avg_color_rgb, avg_color_hsv = self._get_average_color_in_box(
                            frame_rgb, frame_hsv, box
                        )
                        
                        char_colors_rgb.append(avg_color_rgb.tolist())
                        char_colors_hsv.append(avg_color_hsv.tolist())
                        char_boxes.append(box)
                        
                        # Kiểm tra highlight dựa trên HSV
                        is_highlight = self._is_highlight_color(avg_color_hsv, avg_color_rgb)
                        is_highlighted.append(is_highlight)
                    else:
                        # Fallback: dùng màu tại vị trí char_position
                        if char_idx < len(char_positions):
                            pos = char_positions[char_idx]
                            x, y = int(pos[0]), int(pos[1])
                            y = max(0, min(y, frame.shape[0] - 1))
                            x = max(0, min(x, frame.shape[1] - 1))
                            
                            color_rgb = frame_rgb[y, x]
                            color_hsv = frame_hsv[y, x]
                            
                            char_colors_rgb.append(color_rgb.tolist())
                            char_colors_hsv.append(color_hsv.tolist())
                            char_boxes.append(None)
                            
                            is_highlight = self._is_highlight_color(color_hsv, color_rgb)
                            is_highlighted.append(is_highlight)
                        else:
                            # Không có thông tin, dùng default
                            char_colors_rgb.append(self.default_color_rgb.tolist())
                            char_colors_hsv.append(self.default_color_hsv.tolist())
                            char_boxes.append(None)
                            is_highlighted.append(False)
            elif char_positions and text:
                # Fallback: dùng char_positions
                for char_idx, char in enumerate(text):
                    if char_idx < len(char_positions):
                        pos = char_positions[char_idx]
                        x, y = int(pos[0]), int(pos[1])
                        y = max(0, min(y, frame.shape[0] - 1))
                        x = max(0, min(x, frame.shape[1] - 1))
                        
                        color_rgb = frame_rgb[y, x]
                        color_hsv = frame_hsv[y, x]
                        
                        char_colors_rgb.append(color_rgb.tolist())
                        char_colors_hsv.append(color_hsv.tolist())
                        char_boxes.append(None)
                        
                        is_highlight = self._is_highlight_color(color_hsv, color_rgb)
                        is_highlighted.append(is_highlight)
                    else:
                        char_colors_rgb.append(self.default_color_rgb.tolist())
                        char_colors_hsv.append(self.default_color_hsv.tolist())
                        char_boxes.append(None)
                        is_highlighted.append(False)
            else:
                # Không có thông tin, tạo empty
                for char in text:
                    char_colors_rgb.append(self.default_color_rgb.tolist())
                    char_colors_hsv.append(self.default_color_hsv.tolist())
                    char_boxes.append(None)
                    is_highlighted.append(False)

            color_timeline.append({
                "frame_num": frame_data["frame_num"],
                "timestamp": frame_data["timestamp"],
                "text": text,
                "char_colors": char_colors_rgb,
                "char_colors_hsv": char_colors_hsv,
                "is_highlighted": is_highlighted,
                "char_boxes": char_boxes
            })

            if (i + 1) % 100 == 0:
                logger.info(f"Tracked colors for {i + 1}/{len(frames)} frames")

        logger.info(f"Color tracking completed: {len(color_timeline)} entries")
        return color_timeline

    def _map_chars_to_boxes(self, text: str, boxes: List) -> Dict[int, Optional[List]]:
        """
        Map từng ký tự với bounding box tương ứng
        Mỗi box có thể chứa một từ hoặc nhiều ký tự
        """
        char_to_box = {}
        
        if not boxes or not text:
            return char_to_box
        
        # Đơn giản: chia đều text cho các boxes
        # Có thể cải thiện bằng cách dùng OCR word-level results
        num_boxes = len(boxes)
        chars_per_box = len(text) / num_boxes if num_boxes > 0 else 0
        
        char_idx = 0
        for box_idx, box in enumerate(boxes):
            # Số ký tự trong box này
            num_chars_in_box = int((box_idx + 1) * chars_per_box) - int(box_idx * chars_per_box)
            
            for _ in range(num_chars_in_box):
                if char_idx < len(text):
                    char_to_box[char_idx] = box
                    char_idx += 1
        
        return char_to_box

    def _get_average_color_in_box(self, frame_rgb: np.ndarray, frame_hsv: np.ndarray, 
                                  box: List) -> Tuple[np.ndarray, np.ndarray]:
        """
        Tính màu trung bình trong bounding box
        
        Args:
            frame_rgb: Frame RGB
            frame_hsv: Frame HSV
            box: Bounding box [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
        
        Returns:
            Tuple (avg_color_rgb, avg_color_hsv)
        """
        if not box or len(box) < 4:
            return self.default_color_rgb, self.default_color_hsv
        
        # Tạo mask cho box
        mask = np.zeros(frame_rgb.shape[:2], dtype=np.uint8)
        box_points = np.array(box, dtype=np.int32)
        cv2.fillPoly(mask, [box_points], 255)
        
        # Tính màu trung bình trong vùng mask
        avg_color_rgb = cv2.mean(frame_rgb, mask=mask)[:3]
        avg_color_hsv = cv2.mean(frame_hsv, mask=mask)[:3]
        
        return np.array(avg_color_rgb, dtype=np.uint8), np.array(avg_color_hsv, dtype=np.uint8)

    def _is_highlight_color(self, color_hsv: np.ndarray, color_rgb: np.ndarray) -> bool:
        """
        Kiểm tra xem màu có phải highlight color không
        Sử dụng HSV space để chính xác hơn
        """
        if self.use_hsv:
            # So sánh trong HSV space
            h, s, v = color_hsv
            
            # Kiểm tra Hue (quan trọng nhất)
            highlight_h = self.highlight_color_hsv[0]
            
            # Xử lý Hue là circular (0-179 trong OpenCV)
            hue_diff = min(abs(h - highlight_h), 180 - abs(h - highlight_h))
            
            # Kiểm tra Saturation và Value
            s_ok = s >= self.saturation_threshold
            v_ok = v >= self.value_threshold
            
            # Màu là highlight nếu:
            # 1. Hue gần với highlight hue
            # 2. Saturation và Value đủ cao (không phải màu xám/đen)
            is_highlight = (hue_diff <= self.hue_threshold) and s_ok and v_ok
            
            return is_highlight
        else:
            # Fallback: so sánh RGB
            color_diff = np.linalg.norm(color_rgb - self.highlight_color_rgb)
            return color_diff < self.color_threshold

    def detect_color_transitions(self, color_timeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Phát hiện sự thay đổi màu liên tục giữa các frame
        Trả về timeline với thông tin transition cho từng ký tự
        """
        logger.info("Detecting color transitions...")
        
        transitions = []
        
        if len(color_timeline) < 2:
            return transitions
        
        for i in range(len(color_timeline) - 1):
            current = color_timeline[i]
            next_frame = color_timeline[i + 1]
            
            current_highlighted = current.get("is_highlighted", [])
            next_highlighted = next_frame.get("is_highlighted", [])
            
            # Tìm các ký tự có sự thay đổi trạng thái highlight
            for char_idx in range(max(len(current_highlighted), len(next_highlighted))):
                if char_idx < len(current_highlighted) and char_idx < len(next_highlighted):
                    was_highlighted = current_highlighted[char_idx]
                    is_highlighted = next_highlighted[char_idx]
                    
                    if was_highlighted != is_highlighted:
                        transitions.append({
                            "char_idx": char_idx,
                            "frame_num": current["frame_num"],
                            "timestamp": current["timestamp"],
                            "transition_type": "start" if is_highlighted else "end"
                        })
        
        logger.info(f"Detected {len(transitions)} color transitions")
        return transitions

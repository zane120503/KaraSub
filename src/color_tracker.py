"""
Color Tracker - Theo dõi sự thay đổi màu chữ theo thời gian
Sử dụng HSV color space và mask theo Hue để phát hiện highlight
"""

import logging
import os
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
        # Ngưỡng active/complete cho dòng (dùng cho crop tuần tự top->bottom)
        self.line_active_threshold = color_config.get("line_active_threshold", 0.3)  # >=30% ký tự highlight → đang chạy
        self.line_complete_threshold = color_config.get("line_complete_threshold", 0.9)  # >=90% ký tự highlight → coi là hoàn tất
        self.line_complete_confirm_frames = color_config.get("line_complete_confirm_frames", 2)  # số frame cần xác nhận hoàn tất
        # Debug crops
        self.debug_save_crops = color_config.get("debug_save_crops", False)
        self.debug_max_crops = color_config.get("debug_max_crops", 3)
        self.debug_crop_dir = color_config.get("debug_crop_dir", "output/debug_crops")

    def _rgb_to_hsv(self, rgb: np.ndarray) -> np.ndarray:
        """Convert RGB to HSV"""
        rgb_uint8 = rgb.astype(np.uint8).reshape(1, 1, 3)
        hsv = cv2.cvtColor(rgb_uint8, cv2.COLOR_RGB2HSV)
        return hsv[0, 0]

    def track_colors(self, frames_data: Dict[str, Any], ocr_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Theo dõi màu chữ trong mỗi frame
        Tách chữ thành ký tự và tính màu trung bình theo bounding box
        Cải thiện: Thêm smoothing để tránh nhảy nhót
        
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
        
        # Lưu trữ highlight states của frame trước để smoothing
        prev_highlighted_states = None

        logger.info("Tracking color changes using HSV color space with smoothing...")
        
        # Tạo map từ frame_num đến frame_data để hỗ trợ deduplicated results
        frame_map = {frame_data.get("frame_num", i): frame_data for i, frame_data in enumerate(frames)}

        saved_crops = 0
        current_line_idx = 0  # sẽ crop lần lượt dòng 0 -> 1
        complete_confirm_count = 0  # đếm số frame liên tiếp đạt ngưỡng hoàn tất dòng
        if self.debug_save_crops and not os.path.exists(self.debug_crop_dir):
            os.makedirs(self.debug_crop_dir, exist_ok=True)

        for i, ocr_result in enumerate(ocr_results):
            # Lấy frame_data tương ứng với frame_num trong ocr_result
            frame_num = ocr_result.get("frame_num", i)
            frame_data = frame_map.get(frame_num)
            
            if frame_data is None:
                logger.warning(f"Frame {frame_num} not found in frames_data, skipping")
                continue
            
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
            
            # Lưu trữ raw highlight states trước khi smoothing
            raw_highlighted = []

            # Chuẩn bị thông tin dòng để tính highlight theo từng dòng
            text_lines = ocr_result.get("text_lines", [])
            line_boxes = ocr_result.get("line_boxes", [])
            line_char_ranges = []
            char_line_map = []
            if text_lines:
                idx = 0
                for li, line_text in enumerate(text_lines):
                    start = idx
                    end = start + len(line_text)
                    line_char_ranges.append((start, end))
                    # Map từng ký tự trong đoạn này về line_idx
                    char_line_map.extend([li] * len(line_text))
                    # Thêm khoảng trắng ngăn giữa các dòng (full_text được join bằng space)
                    idx = end
                    if li < len(text_lines) - 1:
                        idx += 1
                        char_line_map.append(li)  # gán space cho line hiện tại
            else:
                # Nếu không có text_lines, gán toàn bộ vào line 0
                line_char_ranges.append((0, len(text)))
                char_line_map.extend([0] * len(text))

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
                        raw_highlighted.append(is_highlight)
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
                            raw_highlighted.append(is_highlight)
                        else:
                            # Không có thông tin, dùng default
                            char_colors_rgb.append(self.default_color_rgb.tolist())
                            char_colors_hsv.append(self.default_color_hsv.tolist())
                            char_boxes.append(None)
                            raw_highlighted.append(False)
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
                        raw_highlighted.append(is_highlight)
                    else:
                        char_colors_rgb.append(self.default_color_rgb.tolist())
                        char_colors_hsv.append(self.default_color_hsv.tolist())
                        char_boxes.append(None)
                        raw_highlighted.append(False)
            else:
                # Không có thông tin, tạo empty
                for char in text:
                    char_colors_rgb.append(self.default_color_rgb.tolist())
                    char_colors_hsv.append(self.default_color_hsv.tolist())
                    char_boxes.append(None)
                    raw_highlighted.append(False)
            
            # Sử dụng raw_highlighted cho is_highlighted (smoothing sẽ được áp dụng sau)
            is_highlighted = raw_highlighted.copy()

            # Tính highlight theo từng dòng (tỷ lệ ký tự đang highlight)
            line_highlight_ratios = []
            for li, (start, end) in enumerate(line_char_ranges):
                if start < len(is_highlighted):
                    end_clamped = min(end, len(is_highlighted))
                    segment = is_highlighted[start:end_clamped]
                    ratio = sum(segment) / max(1, len(segment)) if segment else 0.0
                else:
                    ratio = 0.0
                line_highlight_ratios.append(ratio)

            color_timeline.append({
                "frame_num": frame_data["frame_num"],
                "timestamp": frame_data["timestamp"],
                "text": text,
                "text_lines": text_lines,
                "line_boxes": line_boxes,
                "line_char_ranges": line_char_ranges,
                "char_colors": char_colors_rgb,
                "char_colors_hsv": char_colors_hsv,
                "is_highlighted": is_highlighted,
                "char_boxes": char_boxes,
                "line_highlight_ratios": line_highlight_ratios,
                "char_line_map": char_line_map
            })

            # Logic crop tuần tự: chỉ crop dòng đang active, và lần lượt từ trên xuống
            if self.debug_save_crops and saved_crops < self.debug_max_crops and line_boxes:
                # Xác định tỷ lệ highlight của dòng hiện tại
                if current_line_idx < len(line_highlight_ratios):
                    ratio = line_highlight_ratios[current_line_idx]
                else:
                    ratio = 0.0

                # Chỉ crop khi dòng hiện tại đang active
                if ratio >= self.line_active_threshold:
                    # Crop dòng hiện tại
                    li = current_line_idx
                    if li < len(line_boxes):
                        box = line_boxes[li]
                        if box and len(box) >= 4:
                            x_coords = [p[0] for p in box]
                            y_coords = [p[1] for p in box]
                            x_min, x_max = int(max(0, min(x_coords))), int(min(frame.shape[1]-1, max(x_coords)))
                            y_min, y_max = int(max(0, min(y_coords))), int(min(frame.shape[0]-1, max(y_coords)))
                            if x_max > x_min and y_max > y_min:
                                crop = frame[y_min:y_max, x_min:x_max]
                                save_path = os.path.join(self.debug_crop_dir, f"frame{frame_num:05d}_line{li}.png")
                                cv2.imwrite(save_path, crop)
                                saved_crops += 1
                                logger.info(f"Saved debug crop (line {li}): {save_path}")

                    # Kiểm tra hoàn tất dòng để chuyển sang dòng tiếp theo
                    if ratio >= self.line_complete_threshold:
                        complete_confirm_count += 1
                        if complete_confirm_count >= self.line_complete_confirm_frames:
                            current_line_idx += 1
                            complete_confirm_count = 0
                    else:
                        complete_confirm_count = 0
                else:
                    # Reset đếm nếu không active
                    complete_confirm_count = 0

            if (i + 1) % 100 == 0:
                logger.info(f"Tracked colors for {i + 1}/{len(frames)} frames")

        # Áp dụng smoothing cuối cùng: xác nhận các thay đổi qua nhiều frame
        color_timeline = self._smooth_highlight_states(color_timeline)

        logger.info(f"Color tracking completed: {len(color_timeline)} entries")
        return color_timeline
    
    def _smooth_highlight_states(self, color_timeline: List[Dict[str, Any]], 
                                min_confirm_frames: int = 2) -> List[Dict[str, Any]]:
        """
        Làm mượt highlight states bằng cách xác nhận qua nhiều frame
        Chỉ thay đổi trạng thái nếu có ít nhất min_confirm_frames frame liên tiếp
        """
        if len(color_timeline) < min_confirm_frames + 1:
            return color_timeline
        
        smoothed_timeline = []
        
        for i, frame_data in enumerate(color_timeline):
            is_highlighted = frame_data.get("is_highlighted", [])
            smoothed_highlighted = []
            
            for char_idx in range(len(is_highlighted)):
                current_state = is_highlighted[char_idx]
                
                # Kiểm tra các frame xung quanh
                confirm_count = 0
                for offset in range(-min_confirm_frames, min_confirm_frames + 1):
                    check_idx = i + offset
                    if 0 <= check_idx < len(color_timeline):
                        check_frame = color_timeline[check_idx]
                        check_highlighted = check_frame.get("is_highlighted", [])
                        if char_idx < len(check_highlighted):
                            if check_highlighted[char_idx] == current_state:
                                confirm_count += 1
                
                # Chỉ giữ trạng thái nếu có đủ xác nhận
                # Hoặc giữ trạng thái của frame trước nếu không chắc chắn
                if confirm_count >= min_confirm_frames * 2:
                    smoothed_highlighted.append(current_state)
                elif i > 0:
                    # Giữ trạng thái của frame trước
                    prev_frame = smoothed_timeline[-1] if smoothed_timeline else color_timeline[i-1]
                    prev_highlighted = prev_frame.get("is_highlighted", [])
                    if char_idx < len(prev_highlighted):
                        smoothed_highlighted.append(prev_highlighted[char_idx])
                    else:
                        smoothed_highlighted.append(current_state)
                else:
                    smoothed_highlighted.append(current_state)
            
            # Cập nhật với smoothed states
            frame_data["is_highlighted"] = smoothed_highlighted
            smoothed_timeline.append(frame_data)
        
        return smoothed_timeline

    def _map_chars_to_boxes(self, text: str, boxes: List) -> Dict[int, Optional[List]]:
        """
        Map từng ký tự với bounding box tương ứng dựa trên vị trí thực tế
        Cải thiện: Sắp xếp boxes theo vị trí X và map với text theo thứ tự
        """
        char_to_box = {}
        
        if not boxes or not text:
            return char_to_box
        
        # Sắp xếp boxes theo vị trí X (từ trái sang phải)
        boxes_with_pos = []
        for box in boxes:
            if box and len(box) >= 4:
                # Tính vị trí X trung bình của box
                x_coords = [point[0] for point in box]
                avg_x = sum(x_coords) / len(x_coords)
                boxes_with_pos.append((avg_x, box))
        
        # Sắp xếp theo X
        boxes_with_pos.sort(key=lambda x: x[0])
        sorted_boxes = [box for _, box in boxes_with_pos]
        
        # Map text với boxes dựa trên vị trí
        # Giả sử mỗi box chứa một từ hoặc một phần của text
        num_boxes = len(sorted_boxes)
        if num_boxes == 0:
            return char_to_box
        
        # Chia text thành các phần tương ứng với boxes
        # Ưu tiên chia theo khoảng trắng nếu có
        words = text.split()
        if len(words) == num_boxes:
            # Mỗi box là một từ
            char_idx = 0
            for word in words:
                box = sorted_boxes[words.index(word) if word in words else 0]
                for _ in range(len(word)):
                    if char_idx < len(text):
                        char_to_box[char_idx] = box
                        char_idx += 1
                # Bỏ qua khoảng trắng
                if char_idx < len(text) and text[char_idx] == ' ':
                    char_idx += 1
        else:
            # Chia đều text cho các boxes dựa trên vị trí
            chars_per_box = len(text) / num_boxes if num_boxes > 0 else 0
            char_idx = 0
            for box_idx, box in enumerate(sorted_boxes):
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
        Sử dụng HSV space để chính xác hơn với adaptive threshold
        """
        if self.use_hsv:
            # So sánh trong HSV space
            h, s, v = color_hsv
            
            # Kiểm tra Hue (quan trọng nhất)
            highlight_h = self.highlight_color_hsv[0]
            highlight_s = self.highlight_color_hsv[1]
            highlight_v = self.highlight_color_hsv[2]
            
            # Xử lý Hue là circular (0-179 trong OpenCV)
            hue_diff = min(abs(h - highlight_h), 180 - abs(h - highlight_h))
            
            # Adaptive threshold: điều chỉnh theo độ sáng
            # Nếu màu highlight sáng, cho phép hue_diff lớn hơn
            adaptive_hue_threshold = self.hue_threshold
            if highlight_v > 200:  # Màu sáng
                adaptive_hue_threshold = self.hue_threshold * 1.5
            
            # Kiểm tra Saturation và Value (linh hoạt hơn)
            # Cho phép màu nhạt hơn vẫn detect được
            s_min = self.saturation_threshold * 0.5  # Giảm 50% threshold
            v_min = self.value_threshold * 0.6  # Giảm 40% threshold
            
            s_ok = s >= s_min
            v_ok = v >= v_min
            
            # Tính độ khác biệt
            s_diff = abs(s - highlight_s)
            v_diff = abs(v - highlight_v)
            
            # Cải thiện: Nhiều điều kiện để phát hiện highlight
            # 1. Hue gần + S/V đủ (điều kiện chính)
            condition1 = (hue_diff <= adaptive_hue_threshold and s_ok and v_ok)
            
            # 2. Hue gần + màu rất gần (hợp lý nếu S/V gần)
            condition2 = (hue_diff <= adaptive_hue_threshold * 2.0 and 
                         s_diff < 80 and v_diff < 80 and s_ok)
            
            # 3. Nếu màu rất sáng và có màu sắc (saturation cao), có thể là highlight
            condition3 = (v >= 200 and s >= 100 and hue_diff <= adaptive_hue_threshold * 2.5)
            
            # 4. Nếu màu gần với highlight (tổng độ khác biệt nhỏ)
            total_diff = hue_diff + (s_diff / 255.0 * 90) + (v_diff / 255.0 * 90)  # Normalize
            condition4 = (total_diff < 30 and v_ok)  # Tổng khác biệt nhỏ
            
            is_highlight = condition1 or condition2 or condition3 or condition4
            
            return is_highlight
        else:
            # Fallback: so sánh RGB với adaptive threshold
            color_diff = np.linalg.norm(color_rgb - self.highlight_color_rgb)
            # Adaptive: điều chỉnh threshold theo độ sáng
            adaptive_threshold = self.color_threshold
            if np.mean(color_rgb) > 200:  # Màu sáng
                adaptive_threshold = self.color_threshold * 1.5
            elif np.mean(color_rgb) > 150:  # Màu trung bình
                adaptive_threshold = self.color_threshold * 1.2
            
            # Cho phép khác biệt lớn hơn nếu là màu sáng
            return color_diff < adaptive_threshold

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

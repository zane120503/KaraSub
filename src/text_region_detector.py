"""
Text Region Detector - Tự động phát hiện vùng chữ trong video
"""

import cv2
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class TextRegionDetector:
    """Phát hiện vùng chứa text trong video karaoke"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.video_config = config.get("video", {})
        self.detection_method = self.video_config.get("text_region_method", "auto")
        # auto: tự động detect, fixed: dùng crop_region cố định, bottom: phần dưới 30%

    def detect(self, frames: List[Dict[str, Any]], 
                ocr_engine=None) -> Optional[Dict[str, int]]:
        """
        Phát hiện vùng chữ trong video
        
        Args:
            frames: List frames từ VideoProcessor
            ocr_engine: OCREngine instance (optional, để dùng OCR detection)
        
        Returns:
            Dict với keys: x, y, width, height hoặc None
        """
        method = self.detection_method
        
        if method == "fixed":
            return self._get_fixed_region()
        elif method == "bottom":
            return self._get_bottom_region(frames)
        elif method == "auto" and ocr_engine:
            return self._detect_with_ocr(frames, ocr_engine)
        elif method == "auto":
            return self._detect_with_heuristics(frames)
        else:
            return self._get_bottom_region(frames)

    def _get_fixed_region(self) -> Optional[Dict[str, int]]:
        """Lấy vùng cố định từ config"""
        crop_region = self.video_config.get("crop_region")
        if crop_region and len(crop_region) == 4:
            return {
                "x": crop_region[0],
                "y": crop_region[1],
                "width": crop_region[2],
                "height": crop_region[3]
            }
        return None

    def _get_bottom_region(self, frames: List[Dict]) -> Optional[Dict[str, int]]:
        """Lấy vùng phần dưới 30% của frame (mặc định cho karaoke VN)"""
        if not frames:
            return None
        
        sample_frame = frames[0]["image"]
        h, w = sample_frame.shape[:2]
        
        # Phần dưới 30% của frame
        bottom_percent = self.video_config.get("bottom_region_percent", 30) / 100.0
        
        return {
            "x": 0,
            "y": int(h * (1 - bottom_percent)),
            "width": w,
            "height": int(h * bottom_percent)
        }

    def _detect_with_ocr(self, frames: List[Dict], ocr_engine) -> Optional[Dict[str, int]]:
        """
        Dùng OCR để phát hiện vùng chữ (cho trường hợp chữ di chuyển)
        """
        logger.info("Detecting text region using OCR...")
        
        # Lấy một số frame mẫu để phân tích
        sample_indices = np.linspace(0, len(frames) - 1, 
                                    min(10, len(frames)), dtype=int)
        sample_frames = [frames[i] for i in sample_indices]
        
        all_boxes = []
        
        for frame_data in sample_frames:
            frame = frame_data["image"]
            
            # Chạy OCR detection (chỉ detection, không recognition)
            try:
                # PaddleOCR có thể chỉ chạy detection
                ocr_result = ocr_engine.ocr.ocr(frame, cls=False, det=True, rec=False)
                
                # Kiểm tra kết quả OCR an toàn với numpy array
                if ocr_result is not None and len(ocr_result) > 0:
                    result_data = ocr_result[0]
                    if result_data is not None and len(result_data) > 0:
                        for line in result_data:
                            # Kiểm tra line là list/array và có phần tử
                            if line is not None:
                                # Convert numpy array thành list nếu cần
                                if isinstance(line, np.ndarray):
                                    line = line.tolist()
                                if isinstance(line, (list, tuple)) and len(line) > 0:
                                    try:
                                        box = line[0]  # [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                                        # Convert numpy array thành list nếu cần
                                        if isinstance(box, np.ndarray):
                                            box = box.tolist()
                                        
                                        # Kiểm tra box có phải là list/tuple và có ít nhất 4 điểm không
                                        # KHÔNG dùng "if box is not None" vì có thể gây lỗi với numpy array
                                        if isinstance(box, (list, tuple)):
                                            box_len = len(box)
                                            if box_len >= 4:
                                                # Convert tất cả points trong box thành list nếu cần
                                                box_list = []
                                                for point in box:
                                                    if isinstance(point, np.ndarray):
                                                        box_list.append(point.tolist())
                                                    elif isinstance(point, (list, tuple)):
                                                        box_list.append(list(point))
                                                    else:
                                                        box_list.append(point)
                                                all_boxes.append(box_list)
                                    except (TypeError, ValueError, IndexError, AttributeError) as e:
                                        # Bỏ qua nếu không thể xử lý box
                                        logger.debug(f"Failed to process box: {e}")
                                        continue
            except Exception as e:
                logger.warning(f"OCR detection failed for frame: {e}")
                continue
        
        if not all_boxes:
            logger.warning("No text boxes detected, falling back to bottom region")
            return self._get_bottom_region(frames)
        
        # Tính bounding box bao quanh tất cả text boxes
        all_x = []
        all_y = []
        
        for box in all_boxes:
            # Đảm bảo box là list/tuple
            if isinstance(box, np.ndarray):
                box = box.tolist()
            
            for point in box:
                # Đảm bảo point là list/tuple
                if isinstance(point, np.ndarray):
                    point = point.tolist()
                
                if isinstance(point, (list, tuple)) and len(point) >= 2:
                    try:
                        all_x.append(float(point[0]))
                        all_y.append(float(point[1]))
                    except (ValueError, TypeError, IndexError):
                        continue
        
        if not all_x or not all_y:
            return self._get_bottom_region(frames)
        
        x_min = int(min(all_x))
        x_max = int(max(all_x))
        y_min = int(min(all_y))
        y_max = int(max(all_y))
        
        # Thêm padding
        padding = self.video_config.get("text_region_padding", 20)
        h, w = sample_frames[0]["image"].shape[:2]
        
        region = {
            "x": max(0, x_min - padding),
            "y": max(0, y_min - padding),
            "width": min(w - max(0, x_min - padding), x_max - x_min + 2 * padding),
            "height": min(h - max(0, y_min - padding), y_max - y_min + 2 * padding)
        }
        
        logger.info(f"Detected text region: {region}")
        return region

    def _detect_with_heuristics(self, frames: List[Dict]) -> Optional[Dict[str, int]]:
        """
        Phát hiện vùng chữ bằng heuristics (phân tích độ tương phản, edge detection)
        """
        logger.info("Detecting text region using heuristics...")
        
        if not frames:
            return None
        
        # Lấy một số frame mẫu
        sample_indices = np.linspace(0, len(frames) - 1, 
                                    min(5, len(frames)), dtype=int)
        sample_frames = [frames[i]["image"] for i in sample_indices]
        
        # Phân tích vùng có nhiều edge (text thường có nhiều edge)
        h, w = sample_frames[0].shape[:2]
        edge_density = np.zeros((h, w))
        
        for frame in sample_frames:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            edge_density += edges.astype(float)
        
        edge_density /= len(sample_frames)
        
        # Tìm vùng có mật độ edge cao (thường là vùng text)
        # Chia frame thành các vùng và tìm vùng có edge density cao nhất
        num_regions_y = 5
        num_regions_x = 3
        
        region_height = h // num_regions_y
        region_width = w // num_regions_x
        
        max_density = 0
        best_region = None
        
        for i in range(num_regions_y):
            for j in range(num_regions_x):
                y_start = i * region_height
                y_end = (i + 1) * region_height if i < num_regions_y - 1 else h
                x_start = j * region_width
                x_end = (j + 1) * region_width if j < num_regions_x - 1 else w
                
                region_density = np.mean(edge_density[y_start:y_end, x_start:x_end])
                
                if region_density > max_density:
                    max_density = region_density
                    best_region = {
                        "x": x_start,
                        "y": y_start,
                        "width": x_end - x_start,
                        "height": y_end - y_start
                    }
        
        if best_region and max_density > 10:  # Threshold
            logger.info(f"Detected text region (heuristics): {best_region}")
            return best_region
        
        # Fallback to bottom region
        logger.info("Heuristics failed, using bottom region")
        return self._get_bottom_region(frames)

    def apply_crop(self, frame: np.ndarray, region: Dict[str, int]) -> np.ndarray:
        """Áp dụng crop cho frame"""
        if region is None:
            return frame
        
        x = region["x"]
        y = region["y"]
        w = region["width"]
        h = region["height"]
        
        # Đảm bảo không vượt quá kích thước frame
        frame_h, frame_w = frame.shape[:2]
        x = max(0, min(x, frame_w))
        y = max(0, min(y, frame_h))
        w = min(w, frame_w - x)
        h = min(h, frame_h - y)
        
        return frame[y:y+h, x:x+w]


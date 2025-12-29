"""
Video Processor - Xử lý video, extract frames
"""

import cv2
import numpy as np
from typing import List, Dict, Any, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class VideoProcessor:
    """Xử lý video và extract frames"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.video_config = config.get("video", {})
        self.fps = None
        self.total_frames = 0
        self.width = 0
        self.height = 0
        self.duration = 0

    def process_video(self, video_path: str, target_fps: Optional[float] = None) -> Dict[str, Any]:
        """
        Xử lý video và trả về thông tin frames với FPS cao (25-30 FPS)
        
        Args:
            video_path: Đường dẫn video
            target_fps: FPS mục tiêu (25-30). Nếu None, dùng tất cả frames hoặc theo config
        
        Returns:
            Dict chứa:
                - frames: List[Dict] với mỗi frame có {frame_num, timestamp, image}
                - fps: FPS của video
                - total_frames: Tổng số frame
                - width, height: Kích thước video
                - duration: Thời lượng video (giây)
        """
        video_path = Path(video_path)
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        cap = cv2.VideoCapture(str(video_path))
        
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")

        # Get video properties
        original_fps = cap.get(cv2.CAP_PROP_FPS)
        self.fps = original_fps or self.video_config.get("fps", 30.0)
        self.total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.duration = self.total_frames / self.fps if self.fps > 0 else 0

        logger.info(f"Video info: {self.width}x{self.height}, {self.fps:.2f} FPS, "
                   f"{self.total_frames} frames, {self.duration:.2f}s")

        # Determine frame extraction strategy
        # Nếu target_fps được chỉ định và nhỏ hơn original_fps, cần skip frames
        if target_fps is None:
            target_fps = self.video_config.get("target_fps", None)
        
        if target_fps and target_fps < self.fps:
            # Cần skip frames để đạt target FPS
            frame_interval = max(1, int(self.fps / target_fps))
            logger.info(f"Target FPS: {target_fps}, extracting every {frame_interval} frames")
        else:
            # Lấy tất cả frames hoặc theo frames_to_skip
            frames_to_skip = self.video_config.get("frames_to_skip", 0)
            frame_interval = frames_to_skip + 1
            if frame_interval == 1:
                logger.info("Extracting all frames")
            else:
                logger.info(f"Extracting every {frame_interval} frames")

        # Extract frames với xử lý memory-safe
        frames = []
        frame_num = 0
        
        # Tùy chọn resize để giảm memory (nếu video quá lớn)
        max_width = self.video_config.get("max_width", None)
        max_height = self.video_config.get("max_height", None)
        resize_ratio = self.video_config.get("resize_ratio", None)
        
        # Tính toán resize nếu cần
        target_width = self.width
        target_height = self.height
        if resize_ratio and 0 < resize_ratio < 1:
            target_width = int(self.width * resize_ratio)
            target_height = int(self.height * resize_ratio)
            logger.info(f"Resizing frames: {self.width}x{self.height} -> {target_width}x{target_height}")
        elif max_width and self.width > max_width:
            scale = max_width / self.width
            target_width = max_width
            target_height = int(self.height * scale)
            logger.info(f"Resizing frames: {self.width}x{self.height} -> {target_width}x{target_height}")
        elif max_height and self.height > max_height:
            scale = max_height / self.height
            target_width = int(self.width * scale)
            target_height = max_height
            logger.info(f"Resizing frames: {self.width}x{self.height} -> {target_width}x{target_height}")
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                # Lấy frame theo interval
                if frame_num % frame_interval == 0:
                    # Resize nếu cần để giảm memory
                    if target_width != self.width or target_height != self.height:
                        frame = cv2.resize(frame, (target_width, target_height), interpolation=cv2.INTER_AREA)
                    
                    timestamp = frame_num / self.fps
                    frames.append({
                        "frame_num": frame_num,
                        "timestamp": timestamp,
                        "image": frame.copy()  # Copy để tránh reference
                    })
                    
                    # Log progress mỗi 1000 frames
                    if len(frames) % 1000 == 0:
                        logger.info(f"Extracted {len(frames)} frames...")

                frame_num += 1
        except MemoryError as e:
            logger.error(f"Out of memory while processing video. Try reducing target_fps or enabling resize.")
            raise
        finally:
            cap.release()

        # Cập nhật FPS thực tế sau khi extract
        if target_fps and len(frames) > 0:
            actual_fps = len(frames) / self.duration if self.duration > 0 else self.fps
            logger.info(f"Extracted {len(frames)} frames, actual processing FPS: {actual_fps:.2f}")

        logger.info(f"Extracted {len(frames)} frames for processing")

        return {
            "frames": frames,
            "fps": self.fps,
            "actual_processing_fps": len(frames) / self.duration if self.duration > 0 else self.fps,
            "total_frames": self.total_frames,
            "width": self.width,
            "height": self.height,
            "duration": self.duration
        }

    def apply_text_region_crop(self, frames: List[Dict], 
                               text_region: Optional[Dict[str, int]]) -> List[Dict]:
        """
        Áp dụng crop vùng chữ cho tất cả frames
        
        Args:
            frames: List frames
            text_region: Dict với x, y, width, height
        
        Returns:
            List frames đã được crop
        """
        if text_region is None:
            return frames
        
        cropped_frames = []
        for frame_data in frames:
            frame = frame_data["image"]
            x = text_region["x"]
            y = text_region["y"]
            w = text_region["width"]
            h = text_region["height"]
            
            # Đảm bảo không vượt quá kích thước
            frame_h, frame_w = frame.shape[:2]
            x = max(0, min(x, frame_w))
            y = max(0, min(y, frame_h))
            w = min(w, frame_w - x)
            h = min(h, frame_h - y)
            
            cropped = frame[y:y+h, x:x+w]
            
            cropped_frames.append({
                **frame_data,
                "image": cropped,
                "crop_region": text_region
            })
        
        logger.info(f"Applied text region crop to {len(cropped_frames)} frames")
        return cropped_frames


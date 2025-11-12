"""
OCR Engine - Nhận diện text từ frames
Hỗ trợ: PaddleOCR (khuyến nghị cho tiếng Việt), VietOCR (optional)
"""

import logging
import re
from typing import List, Dict, Any, Tuple, Optional
import numpy as np
from paddleocr import PaddleOCR

logger = logging.getLogger(__name__)

# Try import VietOCR (optional)
try:
    from vietocr.tool.predictor import Predictor
    from vietocr.tool.config import Cfg
    VIETOCR_AVAILABLE = True
except ImportError:
    VIETOCR_AVAILABLE = False
    logger.info("VietOCR not available. Install with: pip install vietocr")


class OCREngine:
    """Engine nhận diện text từ video frames"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        ocr_config = config.get("ocr", {})
        
        self.lang = ocr_config.get("lang", "ch")
        self.use_gpu = ocr_config.get("use_gpu", False)
        self.conf_threshold = ocr_config.get("conf_threshold", 50) / 100.0
        self.engine_type = ocr_config.get("engine", "paddleocr")  # paddleocr, vietocr
        
        # Text post-processing options
        self.normalize_vietnamese = ocr_config.get("normalize_vietnamese", True)
        self.remove_extra_spaces = ocr_config.get("remove_extra_spaces", True)
        self.fix_common_errors = ocr_config.get("fix_common_errors", True)
        
        logger.info(f"Initializing OCR engine: type={self.engine_type}, lang={self.lang}, GPU={self.use_gpu}")
        
        # Initialize OCR engine
        if self.engine_type == "vietocr" and VIETOCR_AVAILABLE:
            self._init_vietocr(ocr_config)
        else:
            if self.engine_type == "vietocr" and not VIETOCR_AVAILABLE:
                logger.warning("VietOCR not available, falling back to PaddleOCR")
            self._init_paddleocr(ocr_config)
        
        logger.info("OCR engine initialized")

    def _init_paddleocr(self, ocr_config: Dict[str, Any]):
        """Initialize PaddleOCR"""
        # Map language codes
        lang_map = {
            "vi": "vietnamese",  # PaddleOCR uses "vietnamese" for Vietnamese
            "ch": "ch",
            "en": "en"
        }
        paddle_lang = lang_map.get(self.lang, self.lang)
        
        # Fix for PaddleOCR 2.7 vs 3.0 compatibility
        try:
            # Try PaddleOCR 2.7 style
            self.ocr = PaddleOCR(
                lang=paddle_lang,
                use_gpu=self.use_gpu,
                det_model_dir=ocr_config.get("det_model_dir"),
                rec_model_dir=ocr_config.get("rec_model_dir"),
                show_log=False,
                use_angle_cls=False  # Disable angle classifier for speed
            )
        except TypeError:
            # Try PaddleOCR 3.0 style
            self.ocr = PaddleOCR(
                lang=paddle_lang,
                device="gpu" if self.use_gpu else "cpu",
                det_model_dir=ocr_config.get("det_model_dir"),
                rec_model_dir=ocr_config.get("rec_model_dir"),
                show_log=False
            )
        
        self.ocr_type = "paddleocr"

    def _init_vietocr(self, ocr_config: Dict[str, Any]):
        """Initialize VietOCR (optional)"""
        if not VIETOCR_AVAILABLE:
            raise ImportError("VietOCR not installed. Install with: pip install vietocr")
        
        config = Cfg.load_config_from_name('vgg_transformer')
        config['device'] = 'cuda' if self.use_gpu else 'cpu'
        config['cnn']['pretrained'] = False
        config['predictor']['beamsearch'] = False
        
        # Load custom config if provided
        if ocr_config.get("vietocr_config"):
            config.update(ocr_config["vietocr_config"])
        
        self.ocr = Predictor(config)
        self.ocr_type = "vietocr"

    def process_frames(self, frames_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Xử lý OCR cho tất cả frames
        
        Args:
            frames_data: Dict từ VideoProcessor.process_video()
        
        Returns:
            List[Dict] với mỗi item có:
                - frame_num: Số frame
                - timestamp: Thời gian (giây)
                - text: Text được nhận diện
                - boxes: List các bounding boxes
                - confidences: List confidence scores
        """
        frames = frames_data.get("frames", [])
        results = []

        logger.info(f"Processing {len(frames)} frames with OCR...")

        for i, frame_data in enumerate(frames):
            frame = frame_data["image"]
            
            # Run OCR based on engine type
            if self.ocr_type == "vietocr":
                ocr_result = self._run_vietocr(frame)
            else:
                ocr_result = self.ocr.ocr(frame, cls=False)
            
            if ocr_result is None or len(ocr_result) == 0 or ocr_result[0] is None:
                results.append({
                    "frame_num": frame_data["frame_num"],
                    "timestamp": frame_data["timestamp"],
                    "text": "",
                    "boxes": [],
                    "confidences": [],
                    "char_positions": []
                })
                continue

            # Parse OCR result
            # Format: [[[box_coords], (text, confidence)], ...]
            text_parts = []
            boxes = []
            confidences = []
            char_positions = []

            for line in ocr_result[0]:
                if line is None:
                    continue
                
                box_coords = line[0]  # [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                text, confidence = line[1]
                
                if confidence >= self.conf_threshold:
                    text_parts.append(text)
                    boxes.append(box_coords)
                    confidences.append(confidence)
                    
                    # Tính vị trí trung bình của box (để track màu)
                    center_x = sum([p[0] for p in box_coords]) / len(box_coords)
                    center_y = sum([p[1] for p in box_coords]) / len(box_coords)
                    char_positions.append((center_x, center_y))

            full_text = " ".join(text_parts)
            
            # Post-process text (especially for Vietnamese)
            full_text = self._post_process_text(full_text)

            results.append({
                "frame_num": frame_data["frame_num"],
                "timestamp": frame_data["timestamp"],
                "text": full_text,
                "boxes": boxes,
                "confidences": confidences,
                "char_positions": char_positions
            })

            if (i + 1) % 100 == 0:
                logger.info(f"Processed {i + 1}/{len(frames)} frames")

        logger.info(f"OCR completed: {len(results)} results")
        return results

    def _post_process_text(self, text: str) -> str:
        """
        Post-process text để cải thiện chất lượng, đặc biệt cho tiếng Việt
        """
        if not text:
            return text
        
        # Normalize Vietnamese characters
        if self.normalize_vietnamese and self.lang in ["vi", "vietnamese"]:
            text = self._normalize_vietnamese(text)
        
        # Remove extra spaces
        if self.remove_extra_spaces:
            text = re.sub(r'\s+', ' ', text).strip()
        
        # Fix common OCR errors
        if self.fix_common_errors:
            text = self._fix_common_errors(text)
        
        return text

    def _normalize_vietnamese(self, text: str) -> str:
        """
        Normalize Vietnamese text (fix encoding issues, diacritics)
        """
        # Normalize Unicode (NFC normalization) - chuẩn hóa ký tự tiếng Việt
        try:
            import unicodedata
            text = unicodedata.normalize('NFC', text)
        except ImportError:
            pass  # unicodedata is built-in, but just in case
        
        # Fix common OCR misreadings for Vietnamese
        # (Có thể mở rộng dựa trên dữ liệu thực tế)
        common_fixes = {
            # Fix đ/Đ confusion
            'd': 'đ',  # Context-dependent, cần cẩn thận
            'D': 'Đ',
            # Có thể thêm các fix khác dựa trên kết quả OCR thực tế
        }
        
        # Chỉ apply fixes trong context phù hợp
        # (Version đơn giản, có thể cải thiện với ML-based correction)
        
        return text

    def _fix_common_errors(self, text: str) -> str:
        """
        Fix common OCR errors
        """
        # Common OCR mistakes (can be expanded)
        fixes = {
            # Number/letter confusions
            '0': 'O',  # Context-dependent, be careful
            '1': 'l',  # Context-dependent
            # Add more as needed
        }
        
        # Only apply fixes if they make sense in context
        # This is a simple version, can be enhanced with ML-based correction
        
        return text

    def _run_vietocr(self, frame: np.ndarray) -> Optional[List]:
        """
        Run VietOCR on frame
        Note: VietOCR typically needs text detection first (can use PaddleOCR det)
        """
        if not VIETOCR_AVAILABLE:
            return None
        
        try:
            import cv2
            from PIL import Image
            
            # Convert to PIL Image (VietOCR expects PIL)
            pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            
            # Run prediction
            text = self.ocr.predict(pil_image)
            
            # Return in similar format to PaddleOCR
            # Note: VietOCR doesn't return boxes, so we'll create dummy boxes
            if text:
                h, w = frame.shape[:2]
                # Create a box covering bottom 30% of frame
                box = [[0, int(h*0.7)], [w, int(h*0.7)], [w, h], [0, h]]
                return [[[box, (text, 0.9)]]]
        except Exception as e:
            logger.warning(f"VietOCR failed: {e}")
        
        return None


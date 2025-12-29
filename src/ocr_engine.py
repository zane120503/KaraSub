"""
OCR Engine - Nhận diện text từ frames
Hỗ trợ: PaddleOCR (khuyến nghị cho tiếng Việt), VietOCR (optional), EasyOCR (optional), 
Google Cloud Vision (optional), Google Gemini API (optional)
"""

import logging
import re
import base64
import io
import time
from typing import List, Dict, Any, Tuple, Optional
import numpy as np

# Try load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    from pathlib import Path
    # Load .env from project root (parent of src/)
    env_path = Path(__file__).parent.parent / '.env'
    load_dotenv(dotenv_path=env_path)
except ImportError:
    pass  # python-dotenv not installed, skip
except Exception:
    pass  # Ignore errors loading .env

logger = logging.getLogger(__name__)

# Lazy import PaddleOCR - chỉ import khi cần
PADDLEOCR_AVAILABLE = None

def _check_paddleocr_available():
    """Kiểm tra PaddleOCR có sẵn không (lazy import)"""
    global PADDLEOCR_AVAILABLE
    if PADDLEOCR_AVAILABLE is not None:
        return PADDLEOCR_AVAILABLE
    
    try:
        from paddleocr import PaddleOCR
        PADDLEOCR_AVAILABLE = True
        logger.info("PaddleOCR is available")
    except (ImportError, OSError) as e:
        PADDLEOCR_AVAILABLE = False
        logger.info(f"PaddleOCR not available: {e}")
    
    return PADDLEOCR_AVAILABLE

# Try import VietOCR / EasyOCR / Google Vision / Gemini (optional) - Lazy import để tránh lỗi khi không dùng
VIETOCR_AVAILABLE = None  # Sẽ được set khi cần
EASYOCR_AVAILABLE = None  # Sẽ được set khi cần
GOOGLE_VISION_AVAILABLE = None  # Sẽ được set khi cần
GEMINI_AVAILABLE = None  # Sẽ được set khi cần

def _check_vietocr_available():
    """Kiểm tra VietOCR có sẵn không (lazy import)"""
    global VIETOCR_AVAILABLE
    if VIETOCR_AVAILABLE is not None:
        return VIETOCR_AVAILABLE
    
    try:
        from vietocr.tool.predictor import Predictor
        from vietocr.tool.config import Cfg
        VIETOCR_AVAILABLE = True
        logger.info("VietOCR is available")
    except (ImportError, OSError) as e:
        VIETOCR_AVAILABLE = False
        logger.info(f"VietOCR not available: {e}. Install with: pip install vietocr")
    
    return VIETOCR_AVAILABLE


def _check_easyocr_available():
    """Kiểm tra EasyOCR có sẵn không (lazy import)"""
    global EASYOCR_AVAILABLE
    if EASYOCR_AVAILABLE is not None:
        return EASYOCR_AVAILABLE
    
    try:
        import easyocr  # noqa: F401
        EASYOCR_AVAILABLE = True
        logger.info("EasyOCR is available")
    except (ImportError, OSError) as e:
        EASYOCR_AVAILABLE = False
        logger.info(f"EasyOCR not available: {e}. Install with: pip install easyocr")
    
    return EASYOCR_AVAILABLE

def _check_google_vision_available():
    """Kiểm tra Google Cloud Vision có sẵn không (lazy import)"""
    global GOOGLE_VISION_AVAILABLE
    if GOOGLE_VISION_AVAILABLE is not None:
        return GOOGLE_VISION_AVAILABLE
    
    try:
        from google.cloud import vision
        from google.oauth2 import service_account
        GOOGLE_VISION_AVAILABLE = True
        logger.info("Google Cloud Vision is available")
    except (ImportError, OSError) as e:
        GOOGLE_VISION_AVAILABLE = False
        logger.info(f"Google Cloud Vision not available: {e}. Install with: pip install google-cloud-vision")
    
    return GOOGLE_VISION_AVAILABLE

def _check_gemini_available():
    """Kiểm tra Google Gemini API có sẵn không (lazy import)"""
    global GEMINI_AVAILABLE
    if GEMINI_AVAILABLE is not None:
        return GEMINI_AVAILABLE
    
    try:
        import google.generativeai as genai
        GEMINI_AVAILABLE = True
        logger.info("Google Gemini API is available")
    except (ImportError, OSError) as e:
        GEMINI_AVAILABLE = False
        logger.info(f"Google Gemini API not available: {e}. Install with: pip install google-generativeai")
    
    return GEMINI_AVAILABLE


class OCREngine:
    """Engine nhận diện text từ video frames"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        ocr_config = config.get("ocr", {})
        
        self.lang = ocr_config.get("lang", "ch")
        self.use_gpu = ocr_config.get("use_gpu", False)
        self.conf_threshold = ocr_config.get("conf_threshold", 50) / 100.0
        self.engine_type = ocr_config.get("engine", "paddleocr")  # paddleocr, vietocr, easyocr, google_vision, gemini
        
        # Text post-processing options
        self.normalize_vietnamese = ocr_config.get("normalize_vietnamese", True)
        self.remove_extra_spaces = ocr_config.get("remove_extra_spaces", True)
        self.fix_common_errors = ocr_config.get("fix_common_errors", True)
        
        logger.info(f"Initializing OCR engine: type={self.engine_type}, lang={self.lang}, GPU={self.use_gpu}")
        
        # Initialize OCR engine
        if self.engine_type == "vietocr":
            if _check_vietocr_available():
                self._init_vietocr(ocr_config)
            else:
                logger.warning("VietOCR not available, falling back to PaddleOCR")
                self._init_paddleocr(ocr_config)
        elif self.engine_type == "easyocr":
            if _check_easyocr_available():
                self._init_easyocr(ocr_config)
            else:
                logger.warning("EasyOCR not available, falling back to PaddleOCR")
                self._init_paddleocr(ocr_config)
        elif self.engine_type == "google_vision":
            if _check_google_vision_available():
                self._init_google_vision(ocr_config)
            else:
                logger.warning("Google Cloud Vision not available, falling back to PaddleOCR")
                self._init_paddleocr(ocr_config)
        elif self.engine_type == "gemini":
            if _check_gemini_available():
                self._init_gemini(ocr_config)
            else:
                logger.warning("Google Gemini API not available, falling back to PaddleOCR")
                self._init_paddleocr(ocr_config)
        else:
            self._init_paddleocr(ocr_config)
        
        logger.info("OCR engine initialized")

    def _init_paddleocr(self, ocr_config: Dict[str, Any]):
        """Initialize PaddleOCR với tự động fallback về CPU nếu GPU lỗi"""
        if not _check_paddleocr_available():
            raise ImportError("PaddleOCR not installed. Install with: pip install paddleocr paddlepaddle-gpu")
        
        from paddleocr import PaddleOCR
        
        # Map language codes
        # PaddleOCR mới không hỗ trợ "latin", dùng "en" cho tiếng Việt hoặc để None
        lang_map = {
            "vi": "en",  # Tiếng Việt dùng "en" model (có thể nhận diện được)
            "vietnamese": "en",  # Alias
            "ch": "ch",
            "en": "en"
        }
        paddle_lang = lang_map.get(self.lang, self.lang)
        
        # Log info về ngôn ngữ được dùng
        if self.lang in ["vi", "vietnamese"]:
            logger.info("Using 'en' model for Vietnamese (PaddleOCR doesn't have dedicated Vietnamese model)")
        
        # Fix for PaddleOCR 2.7 vs 3.0+ compatibility
        # Thử nhiều cách khởi tạo để tương thích với các version khác nhau
        ocr_initialized = False
        last_error = None
        use_gpu_attempt = self.use_gpu  # Lưu lại giá trị ban đầu
        
        # Lấy OCR version từ config nếu có
        ocr_version = ocr_config.get("ocr_version", None)
        
        # Danh sách các cách thử khởi tạo (ưu tiên không chỉ định lang trước)
        # Lưu ý: Một số version PaddleOCR không hỗ trợ show_log, nên không dùng
        init_attempts = [
            # Thử 1: Không chỉ định lang (dùng mặc định) - 2.7 style
            {
                "name": "PaddleOCR without lang (2.7 style)",
                "kwargs": {
                    "use_gpu": self.use_gpu,
                    "use_angle_cls": False
                }
            },
            # Thử 2: Không chỉ định lang (dùng mặc định) - 3.0+ style
            {
                "name": "PaddleOCR without lang (3.0+ style)",
                "kwargs": {
                    "device": "gpu" if self.use_gpu else "cpu"
                }
            },
            # Thử 3: Với lang và OCR version cụ thể - 2.7 style
            {
                "name": f"PaddleOCR with lang={paddle_lang} and ocr_version (2.7 style)",
                "kwargs": {
                    "lang": paddle_lang,
                    "use_gpu": self.use_gpu,
                    "use_angle_cls": False
                },
                "add_version": True
            },
            # Thử 4: Với lang và OCR version cụ thể - 3.0+ style
            {
                "name": f"PaddleOCR with lang={paddle_lang} and ocr_version (3.0+ style)",
                "kwargs": {
                    "lang": paddle_lang,
                    "device": "gpu" if self.use_gpu else "cpu"
                },
                "add_version": True
            },
            # Thử 5: Với lang nhưng không có OCR version - 2.7 style
            {
                "name": f"PaddleOCR with lang={paddle_lang} (2.7 style)",
                "kwargs": {
                    "lang": paddle_lang,
                    "use_gpu": self.use_gpu,
                    "use_angle_cls": False
                }
            },
            # Thử 6: Với lang nhưng không có OCR version - 3.0+ style
            {
                "name": f"PaddleOCR with lang={paddle_lang} (3.0+ style)",
                "kwargs": {
                    "lang": paddle_lang,
                    "device": "gpu" if self.use_gpu else "cpu"
                }
            },
        ]
        
        # Thử các cách khởi tạo
        for attempt in init_attempts:
            if ocr_initialized:
                break
                
            try:
                kwargs = attempt["kwargs"].copy()
                
                # Thêm model dirs nếu có
                if ocr_config.get("det_model_dir"):
                    kwargs["det_model_dir"] = ocr_config.get("det_model_dir")
                if ocr_config.get("rec_model_dir"):
                    kwargs["rec_model_dir"] = ocr_config.get("rec_model_dir")
                
                # Thêm OCR version nếu được yêu cầu và có
                if attempt.get("add_version") and ocr_version:
                    kwargs["ocr_version"] = ocr_version
                
                # Thử khởi tạo với suppress warnings
                import warnings
                with warnings.catch_warnings():
                    warnings.filterwarnings("ignore")
                    # Bỏ qua một số lỗi internal nếu PaddleOCR vẫn hoạt động được
                    try:
                        self.ocr = PaddleOCR(**kwargs)
                        # Test xem OCR có hoạt động không bằng cách gọi một method đơn giản
                        # Không test ngay vì có thể tốn thời gian, chỉ đánh dấu là đã khởi tạo
                        ocr_initialized = True
                        logger.info(f"✓ {attempt['name']} - Success!")
                        break
                    except AttributeError as attr_err:
                        # Một số lỗi AttributeError có thể là internal và không ảnh hưởng
                        error_str = str(attr_err)
                        if "set_optimization_level" in error_str or "AnalysisConfig" in error_str:
                            # Đây có thể là lỗi internal, thử tiếp tục
                            logger.warning(f"⚠ {attempt['name']} có lỗi internal nhưng có thể vẫn hoạt động: {attr_err}")
                            # Vẫn thử tiếp tục với cách khác
                            last_error = attr_err
                            continue
                        else:
                            raise
                
            except (TypeError, ValueError, RuntimeError, Exception) as e:
                last_error = e
                error_msg = str(e)
                # Kiểm tra xem có phải lỗi GPU/CUDA không
                is_gpu_error = (
                    "cudnn" in error_msg.lower() or 
                    "cuda" in error_msg.lower() or 
                    "PreconditionNotMet" in error_msg or
                    "dynamic library" in error_msg.lower()
                )
                
                if is_gpu_error and self.use_gpu:
                    logger.warning(f"⚠ GPU error trong {attempt['name']}: {error_msg[:100]}")
                    logger.warning("Sẽ tự động fallback về CPU...")
                    # Đánh dấu để thử lại với CPU
                    self.use_gpu = False
                    use_gpu_attempt = False
                    # Cập nhật kwargs để dùng CPU
                    if "use_gpu" in attempt["kwargs"]:
                        attempt["kwargs"]["use_gpu"] = False
                    if "device" in attempt["kwargs"]:
                        attempt["kwargs"]["device"] = "cpu"
                    # Thử lại với CPU
                    try:
                        kwargs = attempt["kwargs"].copy()
                        if ocr_config.get("det_model_dir"):
                            kwargs["det_model_dir"] = ocr_config.get("det_model_dir")
                        if ocr_config.get("rec_model_dir"):
                            kwargs["rec_model_dir"] = ocr_config.get("rec_model_dir")
                        if attempt.get("add_version") and ocr_version:
                            kwargs["ocr_version"] = ocr_version
                        
                        import warnings
                        with warnings.catch_warnings():
                            warnings.filterwarnings("ignore")
                            self.ocr = PaddleOCR(**kwargs)
                            ocr_initialized = True
                            logger.info(f"✓ {attempt['name']} - Success với CPU (fallback từ GPU)")
                            break
                    except Exception as cpu_err:
                        logger.debug(f"✗ CPU fallback cũng failed: {cpu_err}")
                        continue
                else:
                    logger.debug(f"✗ {attempt['name']} failed: {error_msg[:100]}")
                    continue
        
        # Nếu vẫn không khởi tạo được, thử với các OCR version phổ biến
        if not ocr_initialized and not ocr_version:
            common_versions = ["PP-OCRv4", "PP-OCRv3", "PP-OCRv2"]
            for version in common_versions:
                if ocr_initialized:
                    break
                try:
                    logger.info(f"Thử khởi tạo với OCR version: {version}")
                    import warnings
                    with warnings.catch_warnings():
                        warnings.filterwarnings("ignore")
                        # Thử với device (3.0+ style) trước
                        try:
                            kwargs = {
                                "lang": paddle_lang,
                                "device": "gpu" if self.use_gpu else "cpu",
                                "ocr_version": version
                            }
                            if ocr_config.get("det_model_dir"):
                                kwargs["det_model_dir"] = ocr_config.get("det_model_dir")
                            if ocr_config.get("rec_model_dir"):
                                kwargs["rec_model_dir"] = ocr_config.get("rec_model_dir")
                            
                            self.ocr = PaddleOCR(**kwargs)
                            ocr_initialized = True
                            logger.info(f"✓ Success với OCR version: {version} (3.0+ style)")
                            break
                        except AttributeError as attr_err:
                            if "set_optimization_level" in str(attr_err) or "AnalysisConfig" in str(attr_err):
                                logger.warning(f"⚠ Lỗi internal với version {version}, thử cách khác...")
                                last_error = attr_err
                                raise
                            else:
                                raise
                        except Exception:
                            # Thử với use_gpu (2.7 style)
                            kwargs = {
                                "lang": paddle_lang,
                                "use_gpu": self.use_gpu,
                                "ocr_version": version,
                                "use_angle_cls": False
                            }
                            if ocr_config.get("det_model_dir"):
                                kwargs["det_model_dir"] = ocr_config.get("det_model_dir")
                            if ocr_config.get("rec_model_dir"):
                                kwargs["rec_model_dir"] = ocr_config.get("rec_model_dir")
                            
                            self.ocr = PaddleOCR(**kwargs)
                            ocr_initialized = True
                            logger.info(f"✓ Success với OCR version: {version} (2.7 style)")
                            break
                except Exception as e:
                    logger.debug(f"✗ Failed với version {version}: {e}")
                    last_error = e
                    continue
        
        # Thử cách cuối cùng: Khởi tạo với tham số tối thiểu nhất
        if not ocr_initialized:
            try:
                logger.info("Thử khởi tạo với tham số tối thiểu...")
                import warnings
                with warnings.catch_warnings():
                    warnings.filterwarnings("ignore")
                    # Chỉ dùng device hoặc use_gpu, không dùng gì khác
                    if self.use_gpu:
                        try:
                            self.ocr = PaddleOCR(device="gpu")
                            ocr_initialized = True
                            logger.info("✓ Success với tham số tối thiểu (GPU)")
                        except (RuntimeError, Exception) as gpu_err:
                            error_msg = str(gpu_err)
                            if "cudnn" in error_msg.lower() or "cuda" in error_msg.lower() or "PreconditionNotMet" in error_msg:
                                logger.warning("⚠ GPU lỗi, fallback về CPU...")
                                self.use_gpu = False
                                self.ocr = PaddleOCR(device="cpu")
                                ocr_initialized = True
                                logger.info("✓ Success với CPU (fallback)")
                            else:
                                raise
                    else:
                        self.ocr = PaddleOCR(device="cpu")
                        ocr_initialized = True
                        logger.info("✓ Success với tham số tối thiểu (CPU)")
            except Exception as e:
                logger.debug(f"✗ Tham số tối thiểu cũng failed: {e}")
                last_error = e
        
        if not ocr_initialized:
            error_details = f"\nLỗi cuối cùng: {last_error}" if last_error else ""
            
            # Kiểm tra xem có phải lỗi version conflict không
            is_version_conflict = False
            if last_error:
                error_str = str(last_error)
                if "set_optimization_level" in error_str or "AnalysisConfig" in error_str:
                    is_version_conflict = True
            
            if is_version_conflict:
                raise ValueError(
                    f"❌ Lỗi xung đột version giữa PaddleOCR và PaddlePaddle!\n\n"
                    f"PaddleOCR 3.3.2 có xung đột với PaddlePaddle version hiện tại.\n\n"
                    f"Giải pháp:\n"
                    f"1. ⭐ KHUYẾN NGHỊ: Downgrade PaddleOCR về version 2.7.x:\n"
                    f"   pip uninstall paddleocr -y\n"
                    f"   pip install paddleocr==2.7.0\n\n"
                    f"2. Hoặc cài PaddlePaddle version tương thích:\n"
                    f"   pip install paddlepaddle==2.5.2\n\n"
                    f"3. Hoặc thử dùng engine khác trong config.yaml:\n"
                    f"   engine: 'easyocr' hoặc engine: 'vietocr'\n\n"
                    f"Chi tiết lỗi: {error_details}"
                )
            else:
                raise ValueError(
                    f"Không thể khởi tạo PaddleOCR với lang='{paddle_lang}'. "
                    f"Đã thử nhiều cách khởi tạo nhưng đều thất bại.{error_details}\n\n"
                    f"Giải pháp:\n"
                    f"1. Kiểm tra PaddleOCR version: pip show paddleocr\n"
                    f"2. Thử cài lại PaddleOCR: pip install --upgrade paddleocr\n"
                    f"3. Thử đổi ngôn ngữ trong config.yaml: lang: 'ch' (tiếng Trung)\n"
                    f"4. Hoặc thử không chỉ định lang (để mặc định)\n"
                    f"5. Thêm ocr_version trong config.yaml: ocr_version: 'PP-OCRv4'"
            )
        
        self.ocr_type = "paddleocr"

    def _init_vietocr(self, ocr_config: Dict[str, Any]):
        """Initialize VietOCR (optional)"""
        if not _check_vietocr_available():
            raise ImportError("VietOCR not installed. Install with: pip install vietocr")
        
        from vietocr.tool.config import Cfg
        from vietocr.tool.predictor import Predictor
        
        config = Cfg.load_config_from_name('vgg_transformer')
        config['device'] = 'cuda' if self.use_gpu else 'cpu'
        config['cnn']['pretrained'] = False
        config['predictor']['beamsearch'] = False
        
        # Load custom config if provided
        if ocr_config.get("vietocr_config"):
            config.update(ocr_config["vietocr_config"])
        
        self.ocr = Predictor(config)
        self.ocr_type = "vietocr"

    def _init_easyocr(self, ocr_config: Dict[str, Any]):
        """Initialize EasyOCR (optional)"""
        if not _check_easyocr_available():
            raise ImportError("EasyOCR not installed. Install with: pip install easyocr")
        
        import easyocr
        
        # Map ngôn ngữ KaraSub -> EasyOCR
        # EasyOCR hỗ trợ 'vi', 'en', 'ch_sim', 'ch_tra', ...
        lang_map = {
            "vi": "vi",
            "vietnamese": "vi",
            "en": "en",
            "ch": "ch_sim",
            "zh": "ch_sim",
        }
        easyocr_lang = lang_map.get(self.lang, "vi")
        
        # EasyOCR Reader
        # Note: gpu=True/False dựa trên config
        self.easyocr_reader = easyocr.Reader([easyocr_lang], gpu=self.use_gpu)
        self.ocr_type = "easyocr"

    def _init_google_vision(self, ocr_config: Dict[str, Any]):
        """Initialize Google Cloud Vision"""
        if not _check_google_vision_available():
            raise ImportError("Google Cloud Vision not installed. Install with: pip install google-cloud-vision")
        
        from google.cloud import vision
        from google.oauth2 import service_account
        import os
        
        # Lấy credentials từ config hoặc environment variable
        credentials_path = ocr_config.get("google_credentials_path")
        if credentials_path:
            credentials = service_account.Credentials.from_service_account_file(credentials_path)
            self.vision_client = vision.ImageAnnotatorClient(credentials=credentials)
        else:
            # Thử dùng default credentials (từ environment variable GOOGLE_APPLICATION_CREDENTIALS)
            try:
                self.vision_client = vision.ImageAnnotatorClient()
            except Exception as e:
                raise ImportError(f"Google Cloud Vision credentials not found. Set GOOGLE_APPLICATION_CREDENTIALS or provide credentials_path in config. Error: {e}")
        
        # Batch size cho Google Vision API (tối đa 16 images mỗi batch)
        self.google_batch_size = ocr_config.get("google_batch_size", 16)
        
        # Map language codes cho Google Vision
        lang_map = {
            "vi": "vi",  # Vietnamese
            "vietnamese": "vi",
            "ch": "zh",  # Chinese
            "zh": "zh",
            "en": "en"
        }
        self.google_lang = lang_map.get(self.lang, self.lang)
        
        self.ocr_type = "google_vision"
        logger.info(f"Google Cloud Vision initialized with language: {self.google_lang}")

    def _init_gemini(self, ocr_config: Dict[str, Any]):
        """Initialize Google Gemini API"""
        if not _check_gemini_available():
            raise ImportError("Google Gemini API not installed. Install with: pip install google-generativeai")
        
        import google.generativeai as genai
        import os
        from pathlib import Path
        
        # Try to load .env again (in case it wasn't loaded earlier)
        try:
            from dotenv import load_dotenv
            # Try multiple possible paths
            current_dir = Path(__file__).parent.parent  # Go up from src/ to project root
            env_path = current_dir / '.env'
            if env_path.exists():
                load_dotenv(dotenv_path=env_path, override=False)
                logger.debug(f"Loaded .env from: {env_path}")
        except Exception as e:
            logger.debug(f"Could not load .env: {e}")
        
        # Lấy API key từ config hoặc environment variable
        api_key = ocr_config.get("gemini_api_key")
        if api_key:
            logger.info("Using Gemini API key from config.yaml")
        else:
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                logger.info("Using Gemini API key from environment variable")
            else:
                # Debug: log what we tried
                logger.debug(f"Current working directory: {os.getcwd()}")
                logger.debug(f"GEMINI_API_KEY env var exists: {'GEMINI_API_KEY' in os.environ}")
                logger.debug(f"All env vars with GEMINI: {[k for k in os.environ.keys() if 'GEMINI' in k.upper()]}")
        
        if not api_key:
            raise ImportError(
                "Google Gemini API key not found. Set GEMINI_API_KEY environment variable "
                "or provide gemini_api_key in config.yaml. "
                "Get API key from: https://aistudio.google.com/app/apikey"
            )
        
        # Configure Gemini
        genai.configure(api_key=api_key)
        
        # Chọn model (mặc định: gemini-1.5-flash hoặc gemini-1.5-pro)
        model_name = ocr_config.get("gemini_model", "gemini-1.5-flash")
        
        # Tự động tìm model có sẵn
        try:
            # List tất cả models có sẵn
            models = genai.list_models()
            available_models = []
            for m in models:
                if hasattr(m, 'supported_generation_methods') and 'generateContent' in m.supported_generation_methods:
                    # Lấy tên model (bỏ prefix "models/" nếu có)
                    model_id = m.name.replace('models/', '') if m.name.startswith('models/') else m.name
                    available_models.append(model_id)
            
            if available_models:
                logger.info(f"Available Gemini models: {available_models[:5]}")  # Log first 5
                
                # Ưu tiên model được chỉ định trong config
                if model_name in available_models:
                    selected_model = model_name
                elif f"models/{model_name}" in [m.name for m in models]:
                    selected_model = model_name
                else:
                    # Chọn model đầu tiên có sẵn (ưu tiên flash > pro > others)
                    preferred_order = ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro", "gemini-pro-vision"]
                    selected_model = None
                    for preferred in preferred_order:
                        if preferred in available_models:
                            selected_model = preferred
                            break
                    
                    if not selected_model:
                        selected_model = available_models[0]  # Dùng model đầu tiên
                    
                    logger.info(f"Model '{model_name}' not available, using '{selected_model}' instead")
                
                # Khởi tạo model
                self.gemini_model = genai.GenerativeModel(selected_model)
                logger.info(f"Initialized Gemini model: {selected_model}")
            else:
                # Không list được models, thử các tên model phổ biến
                logger.warning("Could not list available models, trying common model names")
                model_names_to_try = [
                    "gemini-1.5-flash",
                    "gemini-1.5-pro", 
                    "gemini-pro",
                    "models/gemini-1.5-flash",
                    "models/gemini-1.5-pro",
                    "models/gemini-pro"
                ]
                
                model_initialized = False
                for try_name in model_names_to_try:
                    try:
                        self.gemini_model = genai.GenerativeModel(try_name)
                        logger.info(f"Successfully initialized Gemini model: {try_name}")
                        model_initialized = True
                        break
                    except Exception as e:
                        logger.debug(f"Failed to initialize {try_name}: {e}")
                        continue
                
                if not model_initialized:
                    raise ImportError(
                        f"Could not initialize any Gemini model. Tried: {', '.join(model_names_to_try)}. "
                        f"Please check your API key permissions at https://aistudio.google.com/app/apikey"
                    )
        except Exception as e:
            # Nếu không thể list models, thử model name từ config
            logger.warning(f"Could not list models: {e}, trying config model name directly")
            try:
                self.gemini_model = genai.GenerativeModel(model_name)
                logger.info(f"Initialized Gemini model: {model_name}")
            except Exception as direct_error:
                raise ImportError(
                    f"Failed to initialize Gemini model '{model_name}': {direct_error}. "
                    f"Please check your API key and model name in config.yaml, "
                    f"or visit https://aistudio.google.com/app/apikey to verify available models"
                )
        
        # Prompt cho OCR
        lang_prompt = {
            "vi": "tiếng Việt",
            "vietnamese": "tiếng Việt",
            "en": "English",
            "ch": "Chinese",
            "zh": "Chinese"
        }
        lang_desc = lang_prompt.get(self.lang, "the language in the image")
        
        self.gemini_ocr_prompt = ocr_config.get(
            "gemini_ocr_prompt",
            f"Read all text in this image. The text is in {lang_desc}. "
            f"Return only the raw text, line by line, without any explanation or formatting."
        )
        
        # Batch size cho Gemini (có thể xử lý nhiều ảnh, nhưng để an toàn dùng 1-4)
        self.gemini_batch_size = ocr_config.get("gemini_batch_size", 1)
        
        # Rate limiting delay (giây giữa mỗi request)
        # Free tier: 5 requests/phút = 12 giây/request
        self.gemini_rate_limit_delay = ocr_config.get("gemini_rate_limit_delay", 12.0)
        
        # Track thời gian request cuối cùng
        self._last_gemini_request_time = 0
        
        self.ocr_type = "gemini"
        logger.info(f"Google Gemini API initialized with model: {model_name}, language: {self.lang}")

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
        
        # Config cho deduplication
        ocr_config = self.config.get("ocr", {})
        enable_deduplication = ocr_config.get("enable_deduplication", True)
        dedup_threshold = ocr_config.get("dedup_similarity_threshold", 0.95)

        logger.info(f"Processing {len(frames)} frames with OCR...")

        # Google Vision và Gemini sử dụng batch processing để tối ưu
        if self.ocr_type == "google_vision":
            return self._process_frames_google_vision(frames, enable_deduplication, dedup_threshold)
        elif self.ocr_type == "gemini":
            return self._process_frames_gemini(frames, enable_deduplication, dedup_threshold)

        # PaddleOCR, VietOCR và EasyOCR xử lý từng frame
        for i, frame_data in enumerate(frames):
            frame = frame_data["image"]
            
            # Run OCR based on engine type
            if self.ocr_type == "vietocr":
                ocr_result = self._run_vietocr(frame)
            elif self.ocr_type == "easyocr":
                ocr_result = self._run_easyocr(frame)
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
            # PaddleOCR trả về từng dòng riêng biệt (mỗi box là một dòng)
            text_lines = []  # Lưu từng dòng riêng biệt
            boxes = []
            confidences = []
            char_positions = []
            line_boxes = []  # Lưu boxes theo từng dòng

            for line in ocr_result[0]:
                if line is None:
                    continue
                
                box_coords = line[0]  # [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                text, confidence = line[1]
                
                if confidence >= self.conf_threshold:
                    # Tính vị trí Y trung bình của box (để sắp xếp theo dòng)
                    center_y = sum([p[1] for p in box_coords]) / len(box_coords)
                    
                    text_lines.append({
                        "text": text,
                        "box": box_coords,
                        "confidence": confidence,
                        "center_y": center_y
                    })
            
            # Sắp xếp các dòng theo vị trí Y (từ trên xuống dưới)
            text_lines.sort(key=lambda x: x["center_y"])
            
            # Xử lý từng dòng: loại bỏ trùng lặp trong cùng frame
            processed_lines = []
            for line_data in text_lines:
                text = line_data["text"]
                box_coords = line_data["box"]
                confidence = line_data["confidence"]
                
                # Loại bỏ text trùng lặp trong cùng frame (giữa các dòng)
                if enable_deduplication:
                    existing_texts = [line["text"] for line in processed_lines]
                    text = self._remove_duplicate_in_frame(text, existing_texts, dedup_threshold)
                
                if text:  # Chỉ thêm nếu text không rỗng sau khi dedup
                    processed_lines.append(line_data)
                    boxes.append(box_coords)
                    confidences.append(confidence)
                    line_boxes.append(box_coords)
                    
                    # Tính vị trí trung bình của box (để track màu)
                    center_x = sum([p[0] for p in box_coords]) / len(box_coords)
                    center_y = line_data["center_y"]
                    char_positions.append((center_x, center_y))
            
            # Join các dòng lại, nhưng giữ thông tin về từng dòng
            # Sử dụng newline để phân biệt các dòng (có thể dùng sau)
            text_parts = [line["text"] for line in processed_lines]
            full_text = " ".join(text_parts)  # Join bằng space (có thể thay bằng "\n")
            
            # Post-process text (especially for Vietnamese)
            full_text = self._post_process_text(full_text)
            
            # Loại bỏ lặp từ trong text
            if enable_deduplication:
                full_text = self._remove_duplicate_words(full_text)

            results.append({
                "frame_num": frame_data["frame_num"],
                "timestamp": frame_data["timestamp"],
                "text": full_text,
                "text_lines": text_parts,  # Lưu từng dòng riêng biệt
                "boxes": boxes,
                "line_boxes": line_boxes,  # Boxes theo từng dòng
                "confidences": confidences,
                "char_positions": char_positions
            })

            if (i + 1) % 100 == 0:
                logger.info(f"Processed {i + 1}/{len(frames)} frames")

        # Áp dụng deduplication giữa các frame
        if enable_deduplication:
            results = self._deduplicate_frames(results, dedup_threshold)

        logger.info(f"OCR completed: {len(results)} results")
        return results

    def process_frames_pipeline_mode(self, frames_data: Dict[str, Any], 
                                     output_json_path: str = "raw_log.json",
                                     use_color_tracking: bool = True) -> str:
        """
        Xử lý OCR theo pipeline mới: PaddleOCR -> raw_log.json với word-level timing
        
        Bước 1: PaddleOCR quét video với skip frames (2-3 hình/giây)
        - Pre-filter: Bỏ qua frame có text giống hệt frame trước
        - Color tracking: Phát hiện khi nào từng từ đổi màu
        - Output: raw_log.json với format mới có words_timing
        
        Args:
            frames_data: Dict từ VideoProcessor.process_video()
            output_json_path: Đường dẫn file JSON output
            use_color_tracking: Có sử dụng color tracking để lấy word timing không
        
        Returns:
            Đường dẫn file JSON đã tạo
        """
        import json
        from pathlib import Path
        import cv2
        import numpy as np
        
        frames = frames_data.get("frames", [])
        fps = frames_data.get("fps", 30.0)
        
        # Lấy cấu hình pipeline từ config
        pipeline_config = self.config.get("pipeline", {})
        target_fps = pipeline_config.get("target_fps", 2.5)  # Mặc định 2.5 hình/giây
        use_color_tracking_config = pipeline_config.get("use_color_tracking", True)
        
        # Override use_color_tracking nếu được chỉ định trong tham số
        if use_color_tracking is None:
            use_color_tracking = use_color_tracking_config
        
        # Tính toán skip frames cho OCR
        frame_interval = max(1, int(fps / target_fps))
        
        logger.info(f"Pipeline mode: Processing với skip frames (interval={frame_interval}, "
                   f"target FPS={target_fps:.1f})")
        
        # Chỉ dùng PaddleOCR cho pipeline mode
        if self.ocr_type != "paddleocr":
            logger.warning(f"Pipeline mode yêu cầu PaddleOCR, nhưng engine hiện tại là {self.ocr_type}")
            logger.warning("Đang khởi tạo lại PaddleOCR...")
            ocr_config = self.config.get("ocr", {})
            self._init_paddleocr(ocr_config)
        
        # Import ColorTracker nếu cần
        color_tracker = None
        if use_color_tracking:
            try:
                from src.color_tracker import ColorTracker
                color_tracker = ColorTracker(self.config)
                logger.info("Đã khởi tạo ColorTracker cho word-level timing")
            except Exception as e:
                logger.warning(f"Không thể khởi tạo ColorTracker: {e}. Sẽ không có word timing.")
                use_color_tracking = False
        
        # Bước 1: OCR với skip frames để lấy text và boxes
        ocr_frames_data = []  # Lưu frames đã OCR
        prev_text = None
        prev_start_timestamp = None
        
        processed_count = 0
        skipped_count = 0
        total_frames_checked = 0
        frames_with_text = 0
        frames_filtered_by_confidence = 0
        
        logger.info(f"Bắt đầu xử lý {len(frames)} frames với interval={frame_interval}")
        
        for i, frame_data in enumerate(frames):
            # Skip frames theo interval cho OCR
            if i % frame_interval != 0:
                continue
            
            total_frames_checked += 1
            frame = frame_data["image"]
            timestamp = frame_data["timestamp"]
            
            # Run PaddleOCR
            try:
                ocr_result = self.ocr.ocr(frame, cls=False)
            except (RuntimeError, Exception) as e:
                error_msg = str(e)
                # Kiểm tra xem có phải lỗi GPU không
                is_gpu_error = (
                    "cudnn" in error_msg.lower() or 
                    "cuda" in error_msg.lower() or 
                    "PreconditionNotMet" in error_msg or
                    "dynamic library" in error_msg.lower()
                )
                
                if is_gpu_error and self.use_gpu:
                    logger.warning(f"⚠ GPU error tại frame {i}, đang fallback về CPU...")
                    # Khởi tạo lại với CPU
                    try:
                        ocr_config = self.config.get("ocr", {})
                        self.use_gpu = False
                        # Khởi tạo lại PaddleOCR với CPU
                        from paddleocr import PaddleOCR
                        self.ocr = PaddleOCR(device="cpu", lang="en")
                        logger.info("✓ Đã khởi tạo lại PaddleOCR với CPU")
                        # Thử lại OCR
                        ocr_result = self.ocr.ocr(frame, cls=False)
                    except Exception as cpu_err:
                        logger.error(f"CPU fallback cũng failed: {cpu_err}")
                        continue
                else:
                    logger.warning(f"PaddleOCR failed tại frame {i}: {e}")
                    continue
            
            if ocr_result is None or len(ocr_result) == 0 or ocr_result[0] is None:
                # Frame không có text
                if prev_text is not None:
                    # Kết thúc segment trước đó
                    ocr_frames_data.append({
                        "text": prev_text,
                        "start_timestamp": prev_start_timestamp,
                        "end_timestamp": timestamp,
                        "frame_num": i
                    })
                    prev_text = None
                continue
            
            # Parse OCR result - lưu cả text và boxes
            text_lines = []
            boxes_lines = []
            raw_confidence_values = []
            
            for line in ocr_result[0]:
                if line is None:
                    continue
                box_coords, (text, confidence) = line
                raw_confidence_values.append(confidence)
                
                # PaddleOCR trả về confidence từ 0-1 (float)
                # Config có conf_threshold từ 0-100 (int)
                # Convert threshold từ 0-100 sang 0-1
                threshold_normalized = self.conf_threshold / 100.0
                
                if confidence >= threshold_normalized:
                    text_lines.append(text)
                    boxes_lines.append(box_coords)
                else:
                    frames_filtered_by_confidence += 1
                    logger.debug(f"Frame {i}: Text '{text}' bị filter (confidence={confidence:.2f} < threshold={threshold_normalized:.2f} = {self.conf_threshold}/100)")
            
            if raw_confidence_values:
                frames_with_text += 1
                logger.debug(f"Frame {i}: Phát hiện {len(raw_confidence_values)} text boxes, confidence range: {min(raw_confidence_values):.2f}-{max(raw_confidence_values):.2f}")
            
            if not text_lines:
                # Không có text hợp lệ
                if prev_text is not None:
                    ocr_frames_data.append({
                        "text": prev_text,
                        "start_timestamp": prev_start_timestamp,
                        "end_timestamp": timestamp,
                        "frame_num": i
                    })
                    prev_text = None
                continue
            
            # Join các dòng thành text
            current_text = " ".join(text_lines).strip()
            
            # Post-process text (chuẩn hóa cơ bản)
            current_text = self._post_process_text(current_text)
            
            if not current_text:
                continue
            
            # Pre-filter: So sánh với frame trước
            if prev_text is not None:
                # So sánh text (case-insensitive, bỏ khoảng trắng thừa)
                if current_text.strip().lower() == prev_text.strip().lower():
                    # Text giống hệt -> Chỉ update end_time (không tạo entry mới)
                    skipped_count += 1
                    continue
                else:
                    # Text khác -> Kết thúc segment trước, bắt đầu segment mới
                    ocr_frames_data.append({
                        "text": prev_text,
                        "start_timestamp": prev_start_timestamp,
                        "end_timestamp": timestamp,
                        "frame_num": i
                    })
            
            # Bắt đầu segment mới
            prev_text = current_text
            prev_start_timestamp = timestamp
            processed_count += 1
            
            if processed_count % 50 == 0:
                logger.info(f"Pipeline: Đã xử lý {processed_count} frames, bỏ qua {skipped_count} frames trùng lặp")
        
        # Kết thúc segment cuối cùng
        if prev_text is not None:
            last_timestamp = frames[-1]["timestamp"] if frames else prev_start_timestamp
            ocr_frames_data.append({
                "text": prev_text,
                "start_timestamp": prev_start_timestamp,
                "end_timestamp": last_timestamp,
                "frame_num": len(frames) - 1
            })
        
        # Bước 2: Nếu có color tracking, track màu cho từng từ
        raw_data = []
        line_id = 1
        
        for segment in ocr_frames_data:
            text_content = segment["text"]
            start_time = segment["start_timestamp"]
            end_time = segment["end_timestamp"]
            
            # Split text thành words
            words = text_content.split()
            
            if not words:
                continue
            
            # Nếu không có color tracking, tạo timing đều cho các từ
            if not use_color_tracking or color_tracker is None:
                # Chia đều thời gian cho các từ
                duration = end_time - start_time
                word_duration = duration / len(words) if len(words) > 0 else duration
                
                words_timing = []
                for idx in range(len(words)):
                    word_end_time = start_time + (idx + 1) * word_duration
                    words_timing.append({
                        "index": idx,
                        "end_time": self._format_timestamp(word_end_time)
                    })
                
                raw_data.append({
                    "line_id": line_id,
                    "text_content": text_content,
                    "words_timing": words_timing
                })
                line_id += 1
                continue
            
            # Có color tracking - cần track màu cho từng từ
            # Tìm frame tương ứng với segment này
            segment_start_frame = None
            segment_end_frame = None
            
            for i, frame_data in enumerate(frames):
                if segment_start_frame is None and frame_data["timestamp"] >= start_time:
                    segment_start_frame = i
                if frame_data["timestamp"] >= end_time:
                    segment_end_frame = i
                    break
            
            if segment_start_frame is None:
                segment_start_frame = 0
            if segment_end_frame is None:
                segment_end_frame = len(frames) - 1
            
            # OCR lại frame đầu tiên của segment để lấy boxes của từng từ
            start_frame_data = frames[segment_start_frame]
            try:
                ocr_result = self.ocr.ocr(start_frame_data["image"], cls=False)
            except Exception as e:
                logger.warning(f"Không thể OCR lại frame {segment_start_frame}: {e}")
                # Fallback: chia đều thời gian
                duration = end_time - start_time
                word_duration = duration / len(words) if len(words) > 0 else duration
                words_timing = []
                for idx in range(len(words)):
                    word_end_time = start_time + (idx + 1) * word_duration
                    words_timing.append({
                        "index": idx,
                        "end_time": self._format_timestamp(word_end_time)
                    })
                raw_data.append({
                    "line_id": line_id,
                    "text_content": text_content,
                    "words_timing": words_timing
                })
                line_id += 1
                continue
            
            # Parse OCR để lấy word boxes
            word_boxes = []
            if ocr_result and len(ocr_result) > 0 and ocr_result[0]:
                # Lấy tất cả boxes và text
                all_boxes = []
                all_texts = []
                for line in ocr_result[0]:
                    if line is None:
                        continue
                    box_coords, (text, confidence) = line
                    if confidence >= self.conf_threshold:
                        all_boxes.append(box_coords)
                        all_texts.append(text)
                
                # Split text thành words và map với boxes
                full_text = " ".join(all_texts)
                words_in_text = full_text.split()
                
                # Ước tính box cho từng word dựa trên vị trí trong text
                if len(all_boxes) > 0 and len(words_in_text) > 0:
                    # Tính tỷ lệ vị trí của từng word trong text
                    char_pos = 0
                    for word in words_in_text:
                        word_start_char = char_pos
                        word_end_char = char_pos + len(word)
                        char_pos += len(word) + 1  # +1 cho space
                        
                        # Tính tỷ lệ vị trí của word trong text
                        if len(full_text) > 0:
                            start_ratio = word_start_char / len(full_text)
                            end_ratio = min(word_end_char / len(full_text), 1.0)
                            
                            # Tìm box tương ứng (dựa trên vị trí X)
                            if all_boxes:
                                # Sắp xếp boxes theo X
                                boxes_with_x = [(box, sum([p[0] for p in box]) / len(box)) for box in all_boxes]
                                boxes_with_x.sort(key=lambda x: x[1])
                                
                                # Chọn box dựa trên tỷ lệ
                                box_idx = int(start_ratio * len(boxes_with_x))
                                box_idx = min(box_idx, len(boxes_with_x) - 1)
                                word_box = boxes_with_x[box_idx][0]
                                word_boxes.append(word_box)
                            else:
                                word_boxes.append(None)
                        else:
                            word_boxes.append(None)
            
            # Track màu cho từng word qua các frames
            words_timing = []
            
            if len(word_boxes) == len(words):
                # Có đủ boxes cho từng word - track màu
                for word_idx in range(len(words)):
                    word_box = word_boxes[word_idx]
                    if word_box is None:
                        # Không có box, dùng timing đều
                        duration = end_time - start_time
                        word_duration = duration / len(words)
                        word_end_time = start_time + (word_idx + 1) * word_duration
                        words_timing.append({
                            "index": word_idx,
                            "end_time": self._format_timestamp(word_end_time)
                        })
                        continue
                    
                    # Track màu cho word này qua các frames
                    word_highlighted_times = []
                    
                    for frame_idx in range(segment_start_frame, min(segment_end_frame + 1, len(frames))):
                        frame_data = frames[frame_idx]
                        frame = frame_data["image"]
                        timestamp = frame_data["timestamp"]
                        
                        # Lấy màu tại vị trí word box
                        try:
                            # Tính vị trí trung tâm của box
                            center_x = int(sum([p[0] for p in word_box]) / len(word_box))
                            center_y = int(sum([p[1] for p in word_box]) / len(word_box))
                            
                            # Lấy màu tại vị trí này
                            if 0 <= center_y < frame.shape[0] and 0 <= center_x < frame.shape[1]:
                                color_rgb = frame[center_y, center_x]
                                color_hsv = cv2.cvtColor(np.uint8([[color_rgb]]), cv2.COLOR_BGR2HSV)[0][0]
                                
                                # Kiểm tra xem có phải highlight không
                                is_highlight = color_tracker._is_highlight_color(color_hsv, color_rgb)
                                
                                if is_highlight:
                                    word_highlighted_times.append(timestamp)
                        except Exception as e:
                            logger.debug(f"Lỗi khi track màu word {word_idx} tại frame {frame_idx}: {e}")
                            continue
                    
                    # Tìm thời điểm word đổi màu xong (end_time)
                    if word_highlighted_times:
                        # Lấy timestamp cuối cùng khi word được highlight
                        word_end_time = max(word_highlighted_times)
                    else:
                        # Không phát hiện highlight, dùng timing đều
                        duration = end_time - start_time
                        word_duration = duration / len(words)
                        word_end_time = start_time + (word_idx + 1) * word_duration
                    
                    words_timing.append({
                        "index": word_idx,
                        "end_time": self._format_timestamp(word_end_time)
                    })
            else:
                # Không có đủ boxes, chia đều thời gian
                duration = end_time - start_time
                word_duration = duration / len(words) if len(words) > 0 else duration
                for idx in range(len(words)):
                    word_end_time = start_time + (idx + 1) * word_duration
                    words_timing.append({
                        "index": idx,
                        "end_time": self._format_timestamp(word_end_time)
                    })
            
            raw_data.append({
                "line_id": line_id,
                "text_content": text_content,
                "words_timing": words_timing
            })
            line_id += 1
        
        # Lưu vào file JSON
        output_path = Path(output_json_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(raw_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Pipeline Bước 1 hoàn thành: Đã tạo {len(raw_data)} entries trong {output_path}")
        logger.info(f"Tổng kết:")
        logger.info(f"  - Tổng frames đã kiểm tra: {total_frames_checked}")
        logger.info(f"  - Frames có text: {frames_with_text}")
        logger.info(f"  - Frames bị filter do confidence: {frames_filtered_by_confidence}")
        logger.info(f"  - Frames được xử lý (không trùng): {processed_count}")
        logger.info(f"  - Frames bị bỏ qua (trùng lặp): {skipped_count}")
        logger.info(f"  - Segments OCR: {len(ocr_frames_data)}")
        logger.info(f"  - Entries trong JSON: {len(raw_data)}")
        
        if len(raw_data) == 0:
            logger.warning("⚠️ CẢNH BÁO: Không có dữ liệu nào được tạo!")
            logger.warning("Nguyên nhân có thể:")
            logger.warning("  1. Video không có text")
            logger.warning(f"  2. Confidence threshold quá cao (hiện tại: {self.conf_threshold})")
            logger.warning("  3. OCR không phát hiện được text")
            logger.warning("  4. Tất cả text đều bị filter")
            logger.warning(f"  - Thử giảm conf_threshold trong config.yaml (hiện tại: {self.conf_threshold})")
        
        return str(output_path)
    
    def _format_timestamp(self, seconds: float) -> str:
        """
        Format timestamp từ giây sang format "MM:SS.mm"
        """
        minutes = int(seconds // 60)
        secs = seconds % 60
        return f"{minutes:02d}:{secs:05.2f}"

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
        if not text:
            return text
        
        # Normalize Unicode (NFC normalization) - chuẩn hóa ký tự tiếng Việt
        try:
            import unicodedata
            text = unicodedata.normalize('NFC', text)
        except ImportError:
            pass  # unicodedata is built-in, but just in case
        
        # Fix common OCR misreadings for Vietnamese
        # Lưu ý: Các fix này cần cẩn thận vì có thể gây lỗi
        # Tốt nhất là để LyricsCorrector xử lý dựa trên file lyrics
        
        # Loại bỏ các ký tự không hợp lệ
        # Giữ lại các ký tự tiếng Việt và dấu câu thông thường
        import string
        vietnamese_chars = 'àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđĐ'
        allowed_chars = string.ascii_letters + string.digits + vietnamese_chars + ' .,!?;:()[]{}"\'-'
        
        # Chỉ giữ lại các ký tự hợp lệ
        normalized = ''.join(c for c in text if c in allowed_chars or ord(c) > 127)
        
        return normalized

    def _fix_common_errors(self, text: str) -> str:
        """
        Fix common OCR errors cho tiếng Việt
        Cải thiện: Thêm dictionary các lỗi phổ biến (có thể mở rộng)
        """
        if not text:
            return text
        
        # Common OCR mistakes cho tiếng Việt
        # Lưu ý: Cần cẩn thận với context-dependent fixes
        # Dictionary này có thể mở rộng dựa trên kết quả thực tế
        
        # Dictionary các lỗi phổ biến (có thể thêm vào)
        # Format: {wrong: correct}
        common_fixes = {
            # Số/chữ cái nhầm lẫn (context-dependent, cần cẩn thận)
            # '0': 'O',  # Tắt vì có thể gây lỗi
            # '1': 'l',  # Tắt vì có thể gây lỗi
            # '5': 'S',  # Tắt vì có thể gây lỗi
            
            # Có thể thêm các fix khác dựa trên kết quả thực tế
            # Ví dụ:
            # 'nho': 'nhớ',  # Nhưng cần cẩn thận vì context-dependent
            # 'ngay': 'ngày',
            # 'xua': 'xưa',
        }
        
        # Chỉ apply một số fixes an toàn
        # Các fixes phức tạp hơn nên để LyricsCorrector xử lý
        
        # Nếu muốn sử dụng dictionary, uncomment và thêm các fix:
        # for wrong, correct in common_fixes.items():
        #     text = text.replace(wrong, correct)
        
        return text
    
    def _remove_duplicate_in_frame(self, text: str, existing_texts: List[str], 
                                   threshold: float = 0.95) -> str:
        """
        Loại bỏ text trùng lặp trong cùng một frame
        """
        if not text or not existing_texts:
            return text
        
        from difflib import SequenceMatcher
        
        text_clean = text.strip().lower()
        for existing in existing_texts:
            existing_clean = existing.strip().lower()
            if existing_clean and text_clean:
                similarity = SequenceMatcher(None, text_clean, existing_clean).ratio()
                if similarity >= threshold:
                    return ""  # Trùng lặp, bỏ qua
        
        return text
    
    def _remove_duplicate_words(self, text: str) -> str:
        """
        Loại bỏ từ lặp lại liên tiếp trong text
        Ví dụ: "anh anh em" -> "anh em"
        """
        if not text:
            return text
        
        words = text.split()
        if len(words) <= 1:
            return text
        
        result = [words[0]]
        for i in range(1, len(words)):
            # Chỉ thêm từ nếu khác từ trước đó
            if words[i] != words[i-1]:
                result.append(words[i])
        
        return " ".join(result)
    
    def _deduplicate_frames(self, results: List[Dict[str, Any]], 
                           threshold: float = 0.95) -> List[Dict[str, Any]]:
        """
        Loại bỏ text trùng lặp giữa các frame liên tiếp
        Cải thiện: Xử lý riêng từng dòng để tránh lặp khi chỉ một dòng thay đổi
        
        Vấn đề: Khi dòng trên thay đổi nhưng dòng dưới giữ nguyên, cả 2 frame đều được giữ
        → Giải pháp: Chỉ giữ frame khi CÓ ÍT NHẤT MỘT DÒNG thay đổi so với frame trước
        """
        if len(results) <= 1:
            return results
        
        from difflib import SequenceMatcher
        
        deduplicated = []
        i = 0
        
        while i < len(results):
            current_frame = results[i]
            current_text = current_frame.get("text", "").strip().lower()
            current_lines = current_frame.get("text_lines", [])
            
            # Nếu text rỗng, giữ lại để track khoảng trống
            if not current_text:
                deduplicated.append(current_frame)
                i += 1
                continue
            
            # So sánh với frame trước đó (nếu có)
            if deduplicated:
                prev_frame = deduplicated[-1]
                prev_lines = prev_frame.get("text_lines", [])
                
                # So sánh từng dòng
                if current_lines and prev_lines:
                    # Nếu số dòng khác nhau → Có thay đổi, giữ lại
                    if len(current_lines) != len(prev_lines):
                        # Số dòng khác → Giữ lại frame mới
                        deduplicated.append(current_frame)
                        i += 1
                        continue
                    
                    # So sánh từng dòng để xác định có thay đổi không
                    lines_changed = []  # Danh sách các dòng có thay đổi (True) hoặc giữ nguyên (False)
                    
                    for line1, line2 in zip(current_lines, prev_lines):
                        text1 = line1.lower().strip() if isinstance(line1, str) else str(line1).lower().strip()
                        text2 = line2.lower().strip() if isinstance(line2, str) else str(line2).lower().strip()
                        similarity = SequenceMatcher(None, text1, text2).ratio()
                        
                        lines_changed.append(similarity < threshold)
                    
                    # Kiểm tra xem có dòng nào thay đổi không
                    any_line_changed = any(lines_changed)
                    all_lines_same = all(not changed for changed in lines_changed)
                    
                    if all_lines_same:
                        # TẤT CẢ dòng đều giống → BỎ QUA frame này (trùng lặp hoàn toàn)
                        prev_frame["segment_end_frame"] = i
                        prev_frame["segment_end_time"] = current_frame.get("timestamp", prev_frame.get("timestamp", 0))
                        if "num_duplicate_frames" not in prev_frame:
                            prev_frame["num_duplicate_frames"] = 1
                        prev_frame["num_duplicate_frames"] += 1
                        i += 1
                        continue
                    elif any_line_changed:
                        # Có ít nhất 1 dòng thay đổi → Giữ lại frame mới
                        # QUAN TRỌNG: Nếu có dòng nào giữ nguyên, loại bỏ frame trước
                        # Điều này tránh lặp lại dòng không thay đổi
                        
                        # Kiểm tra xem có dòng nào giữ nguyên không
                        has_unchanged_line = any(not changed for changed in lines_changed)
                        
                        if has_unchanged_line:
                            # Có dòng giữ nguyên → Loại bỏ frame trước (chỉ giữ frame mới)
                            # Frame trước có dòng đã thay đổi nên không còn cần thiết
                            deduplicated.pop()  # Loại bỏ frame trước
                            # Tiếp tục thêm frame mới
                        
                        deduplicated.append(current_frame)
                        i += 1
                        continue
                else:
                    # Fallback: so sánh full text (không có thông tin về từng dòng)
                    prev_text = prev_frame.get("text", "").strip().lower()
                    similarity = SequenceMatcher(None, current_text, prev_text).ratio()
                    
                    if similarity >= threshold:
                        # Text giống nhau → BỎ QUA
                        prev_frame["segment_end_frame"] = i
                        prev_frame["segment_end_time"] = current_frame.get("timestamp", prev_frame.get("timestamp", 0))
                        if "num_duplicate_frames" not in prev_frame:
                            prev_frame["num_duplicate_frames"] = 1
                        prev_frame["num_duplicate_frames"] += 1
                        i += 1
                        continue
            
            # Frame đầu tiên hoặc không có frame trước → Giữ lại
            deduplicated.append(current_frame)
            i += 1
        
        logger.info(f"Deduplication: {len(results)} -> {len(deduplicated)} frames "
                   f"(giảm {len(results) - len(deduplicated)} frame trùng lặp, "
                   f"{100 * (len(results) - len(deduplicated)) / len(results):.1f}%)")
        return deduplicated

    def _run_vietocr(self, frame: np.ndarray) -> Optional[List]:
        """
        Run VietOCR on frame
        Note: VietOCR typically needs text detection first (can use PaddleOCR det)
        """
        if not _check_vietocr_available():
            return None
        
        from vietocr.tool.predictor import Predictor
        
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

    def _run_easyocr(self, frame: np.ndarray) -> Optional[List]:
        """
        Run EasyOCR trên frame và trả về format giống PaddleOCR:
        [[[box_coords], (text, confidence)], ...]
        """
        if not _check_easyocr_available():
            return None
        
        try:
            # EasyOCR trả về list: [ [box, text, conf], ... ]
            # box: list 4 điểm [ [x1,y1], [x2,y2], [x3,y3], [x4,y4] ]
            results = self.easyocr_reader.readtext(frame)
            if not results:
                return None
            
            converted = []
            for item in results:
                if not item or len(item) < 3:
                    continue
                box, text, conf = item
                try:
                    box_coords = [[int(p[0]), int(p[1])] for p in box]
                    if len(box_coords) != 4:
                        continue
                except Exception:
                    continue
                
                converted.append([box_coords, (str(text), float(conf))])
            
            if not converted:
                return None
            
            return [converted]
        except Exception as e:
            logger.warning(f"EasyOCR failed: {e}")
            return None

    def _process_frames_google_vision(self, frames: List[Dict[str, Any]], 
                                      enable_deduplication: bool, 
                                      dedup_threshold: float) -> List[Dict[str, Any]]:
        """
        Xử lý frames với Google Cloud Vision sử dụng batch processing
        """
        results = []
        
        # Chia frames thành các batch
        for batch_start in range(0, len(frames), self.google_batch_size):
            batch_end = min(batch_start + self.google_batch_size, len(frames))
            batch_frames = frames[batch_start:batch_end]
            
            logger.info(f"Processing Google Vision batch {batch_start//self.google_batch_size + 1}: "
                       f"frames {batch_start+1}-{batch_end}/{len(frames)}")
            
            # Xử lý batch
            batch_results = self._run_google_vision_batch(batch_frames)
            results.extend(batch_results)
        
        # Áp dụng deduplication giữa các frame
        if enable_deduplication:
            results = self._deduplicate_frames(results, dedup_threshold)
        
        logger.info(f"OCR completed: {len(results)} results")
        return results

    def _run_google_vision_batch(self, frames_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Chạy Google Cloud Vision OCR trên một batch frames
        """
        from google.cloud import vision
        import cv2
        
        results = []
        
        try:
            # Chuẩn bị images cho batch request
            images = []
            for frame_data in frames_data:
                frame = frame_data["image"]
                
                # Convert numpy array to bytes
                _, buffer = cv2.imencode('.jpg', frame)
                image_bytes = buffer.tobytes()
                
                # Tạo Image object cho Google Vision
                image = vision.Image(content=image_bytes)
                images.append(image)
            
            # Gửi batch request
            # Note: Google Vision API có thể xử lý nhiều images trong một request
            # Nhưng để đơn giản, ta xử lý từng image một
            for i, (frame_data, image) in enumerate(zip(frames_data, images)):
                try:
                    # Chạy OCR với language hints
                    image_context = vision.ImageContext(
                        language_hints=[self.google_lang] if self.google_lang else []
                    )
                    
                    response = self.vision_client.text_detection(
                        image=image,
                        image_context=image_context
                    )
                    
                    # Parse kết quả
                    ocr_result = self._parse_google_vision_response(response, frame_data["image"])
                    
                    # Xử lý tương tự như PaddleOCR
                    # ocr_result format: [[[box_coords], (text, confidence)], ...]
                    text_lines = []
                    boxes = []
                    confidences = []
                    char_positions = []
                    line_boxes = []
                    
                    # Unwrap nếu cần (format giống PaddleOCR: [[...]])
                    if ocr_result and len(ocr_result) > 0 and ocr_result[0]:
                        for line in ocr_result[0]:
                            if line is None:
                                continue
                            
                            box_coords = line[0]
                            text, confidence = line[1]
                            
                            if confidence >= self.conf_threshold:
                                center_y = sum([p[1] for p in box_coords]) / len(box_coords)
                                
                                text_lines.append({
                                    "text": text,
                                    "box": box_coords,
                                    "confidence": confidence,
                                    "center_y": center_y
                                })
                    
                    # Sắp xếp các dòng theo vị trí Y
                    text_lines.sort(key=lambda x: x["center_y"])
                    
                    # Xử lý từng dòng
                    processed_lines = []
                    for line_data in text_lines:
                        text = line_data["text"]
                        box_coords = line_data["box"]
                        confidence = line_data["confidence"]
                        
                        if text:
                            processed_lines.append(line_data)
                            boxes.append(box_coords)
                            confidences.append(confidence)
                            line_boxes.append(box_coords)
                            
                            center_x = sum([p[0] for p in box_coords]) / len(box_coords)
                            center_y = line_data["center_y"]
                            char_positions.append((center_x, center_y))
                    
                    # Join các dòng
                    text_parts = [line["text"] for line in processed_lines]
                    full_text = " ".join(text_parts)
                    
                    # Post-process text
                    full_text = self._post_process_text(full_text)
                    
                    results.append({
                        "frame_num": frame_data["frame_num"],
                        "timestamp": frame_data["timestamp"],
                        "text": full_text,
                        "text_lines": text_parts,
                        "boxes": boxes,
                        "line_boxes": line_boxes,
                        "confidences": confidences,
                        "char_positions": char_positions
                    })
                    
                except Exception as e:
                    # Kiểm tra lỗi billing cụ thể
                    error_str = str(e)
                    is_billing_error = False
                    
                    # Phát hiện lỗi billing từ Google API
                    # Kiểm tra cả trong exception message và code
                    try:
                        from google.api_core import exceptions as google_exceptions
                        if isinstance(e, google_exceptions.PermissionDenied):
                            # Kiểm tra xem có phải lỗi billing không
                            if hasattr(e, 'code') and e.code == 403:
                                is_billing_error = True
                            elif "billing" in error_str.lower() or "BILLING_DISABLED" in error_str:
                                is_billing_error = True
                    except ImportError:
                        # Nếu không import được, dùng cách kiểm tra string
                        if "BILLING_DISABLED" in error_str or "billing" in error_str.lower() or "403" in error_str:
                            is_billing_error = True
                    
                    if is_billing_error:
                        # Chỉ log một lần để tránh spam
                        if not hasattr(self, '_billing_error_logged'):
                            logger.error(
                                f"❌ Google Vision API yêu cầu bật billing!\n"
                                f"Lỗi: {error_str}\n"
                                f"Vui lòng bật billing tại: https://console.developers.google.com/billing\n"
                                f"Hoặc chuyển sang sử dụng PaddleOCR trong config.yaml (engine: paddleocr)"
                            )
                            self._billing_error_logged = True
                        else:
                            logger.debug(f"Google Vision billing error (đã log trước đó) cho frame {frame_data['frame_num']}")
                    else:
                        logger.warning(f"Google Vision failed for frame {frame_data['frame_num']}: {e}")
                    
                    # Thêm kết quả rỗng
                    results.append({
                        "frame_num": frame_data["frame_num"],
                        "timestamp": frame_data["timestamp"],
                        "text": "",
                        "boxes": [],
                        "confidences": [],
                        "char_positions": []
                    })
        
        except Exception as e:
            error_str = str(e)
            is_billing_error = False
            
            # Phát hiện lỗi billing từ Google API
            try:
                from google.api_core import exceptions as google_exceptions
                if isinstance(e, google_exceptions.PermissionDenied):
                    if hasattr(e, 'code') and e.code == 403:
                        is_billing_error = True
                    elif "billing" in error_str.lower() or "BILLING_DISABLED" in error_str:
                        is_billing_error = True
            except ImportError:
                # Nếu không import được, dùng cách kiểm tra string
                if "BILLING_DISABLED" in error_str or "billing" in error_str.lower() or "403" in error_str:
                    is_billing_error = True
            
            if is_billing_error:
                if not hasattr(self, '_billing_error_logged'):
                    logger.error(
                        f"❌ Google Vision API yêu cầu bật billing!\n"
                        f"Lỗi: {error_str}\n"
                        f"Vui lòng bật billing tại: https://console.developers.google.com/billing\n"
                        f"Hoặc chuyển sang sử dụng PaddleOCR trong config.yaml (engine: paddleocr)"
                    )
                    self._billing_error_logged = True
            else:
                logger.error(f"Google Vision batch processing failed: {e}")
            
            # Fallback: trả về kết quả rỗng cho tất cả frames
            for frame_data in frames_data:
                results.append({
                    "frame_num": frame_data["frame_num"],
                    "timestamp": frame_data["timestamp"],
                    "text": "",
                    "boxes": [],
                    "confidences": [],
                    "char_positions": []
                })
        
        return results

    def _parse_google_vision_response(self, response, frame_shape) -> List:
        """
        Parse Google Vision API response thành format giống PaddleOCR
        Format: [[[box_coords], (text, confidence)], ...]
        """
        ocr_result = []
        
        # Kiểm tra lỗi
        if hasattr(response, 'error') and response.error:
            if hasattr(response.error, 'message') and response.error.message:
                logger.error(f"Google Vision API error: {response.error.message}")
            return []
        
        if not response.text_annotations:
            return []
        
        # Bỏ qua annotation đầu tiên (full text)
        # Chỉ lấy các annotations riêng lẻ (từng dòng/từ)
        for annotation in response.text_annotations[1:]:  # Skip first (full text)
            try:
                # Lấy bounding box
                if not hasattr(annotation, 'bounding_poly') or not annotation.bounding_poly:
                    continue
                    
                vertices = annotation.bounding_poly.vertices
                if len(vertices) < 4:
                    # Nếu không đủ 4 điểm, bỏ qua
                    continue
                
                # Convert từ Google Vision format (x, y) sang PaddleOCR format [[x1,y1], [x2,y2], ...]
                # Đảm bảo x, y không None
                box_coords = []
                for vertex in vertices[:4]:
                    x = vertex.x if hasattr(vertex, 'x') and vertex.x is not None else 0
                    y = vertex.y if hasattr(vertex, 'y') and vertex.y is not None else 0
                    box_coords.append([x, y])
                
                # Lấy text
                text = annotation.description if hasattr(annotation, 'description') else ""
                if not text:
                    continue
                
                # Google Vision không trả về confidence trực tiếp, dùng giá trị mặc định
                confidence = 0.9  # Có thể cải thiện bằng cách tính từ detection confidence
                
                ocr_result.append([box_coords, (text, confidence)])
            except Exception as e:
                logger.warning(f"Error parsing Google Vision annotation: {e}")
                continue
        
        return [ocr_result]  # Wrap trong list để giống PaddleOCR format

    def _process_frames_gemini(self, frames: List[Dict[str, Any]], 
                              enable_deduplication: bool, 
                              dedup_threshold: float) -> List[Dict[str, Any]]:
        """
        Xử lý frames với Google Gemini API sử dụng batch processing
        """
        results = []
        
        # Chia frames thành các batch
        for batch_start in range(0, len(frames), self.gemini_batch_size):
            batch_end = min(batch_start + self.gemini_batch_size, len(frames))
            batch_frames = frames[batch_start:batch_end]
            
            logger.info(f"Processing Gemini batch {batch_start//self.gemini_batch_size + 1}: "
                       f"frames {batch_start+1}-{batch_end}/{len(frames)}")
            
            # Xử lý batch
            batch_results = self._run_gemini_batch(batch_frames)
            results.extend(batch_results)
        
        # Áp dụng deduplication giữa các frame
        if enable_deduplication:
            results = self._deduplicate_frames(results, dedup_threshold)
        
        logger.info(f"OCR completed: {len(results)} results")
        return results

    def _run_gemini_batch(self, frames_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Chạy Google Gemini OCR trên một batch frames
        """
        import cv2
        from PIL import Image
        
        results = []
        
        for frame_data in frames_data:
            try:
                frame = frame_data.get("image")
                
                # Kiểm tra frame có hợp lệ không
                if frame is None:
                    logger.warning(f"Frame {frame_data.get('frame_num', 'unknown')} is None, skipping")
                    results.append({
                        "frame_num": frame_data.get("frame_num", 0),
                        "timestamp": frame_data.get("timestamp", 0),
                        "text": "",
                        "text_lines": [],
                        "boxes": [],
                        "line_boxes": [],
                        "confidences": [],
                        "char_positions": []
                    })
                    continue
                
                # Kiểm tra frame có phải numpy array không
                if not isinstance(frame, np.ndarray):
                    logger.warning(f"Frame {frame_data.get('frame_num', 'unknown')} is not numpy array, skipping")
                    results.append({
                        "frame_num": frame_data.get("frame_num", 0),
                        "timestamp": frame_data.get("timestamp", 0),
                        "text": "",
                        "text_lines": [],
                        "boxes": [],
                        "line_boxes": [],
                        "confidences": [],
                        "char_positions": []
                    })
                    continue
                
                # Kiểm tra shape của frame
                if len(frame.shape) < 2:
                    logger.warning(f"Frame {frame_data.get('frame_num', 'unknown')} has invalid shape: {frame.shape}")
                    results.append({
                        "frame_num": frame_data.get("frame_num", 0),
                        "timestamp": frame_data.get("timestamp", 0),
                        "text": "",
                        "text_lines": [],
                        "boxes": [],
                        "line_boxes": [],
                        "confidences": [],
                        "char_positions": []
                    })
                    continue
                
                # Convert numpy array (BGR) sang PIL Image (RGB)
                try:
                    if len(frame.shape) == 3:
                        # Color image (BGR)
                        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    elif len(frame.shape) == 2:
                        # Grayscale image
                        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_GRAY2RGB)
                    else:
                        logger.warning(f"Frame {frame_data.get('frame_num', 'unknown')} has unexpected shape: {frame.shape}")
                        results.append({
                            "frame_num": frame_data.get("frame_num", 0),
                            "timestamp": frame_data.get("timestamp", 0),
                            "text": "",
                            "text_lines": [],
                            "boxes": [],
                            "line_boxes": [],
                            "confidences": [],
                            "char_positions": []
                        })
                        continue
                    
                    pil_image = Image.fromarray(frame_rgb)
                    
                    # Kiểm tra PIL Image có hợp lệ không
                    if pil_image is None:
                        logger.warning(f"Failed to create PIL Image from frame {frame_data.get('frame_num', 'unknown')}")
                        results.append({
                            "frame_num": frame_data.get("frame_num", 0),
                            "timestamp": frame_data.get("timestamp", 0),
                            "text": "",
                            "text_lines": [],
                            "boxes": [],
                            "line_boxes": [],
                            "confidences": [],
                            "char_positions": []
                        })
                        continue
                except Exception as e:
                    logger.warning(f"Failed to convert frame {frame_data.get('frame_num', 'unknown')} to PIL Image: {e}")
                    results.append({
                        "frame_num": frame_data.get("frame_num", 0),
                        "timestamp": frame_data.get("timestamp", 0),
                        "text": "",
                        "text_lines": [],
                        "boxes": [],
                        "line_boxes": [],
                        "confidences": [],
                        "char_positions": []
                    })
                    continue
                
                # Gọi Gemini API
                # Đảm bảo pil_image và prompt không None
                if pil_image is None:
                    raise ValueError("PIL Image is None")
                
                prompt = self.gemini_ocr_prompt or "Read all text in this image. Return only the raw text, line by line."
                
                # Rate limiting: Thêm delay giữa các requests để tránh vượt quota
                # Free tier: 5 requests/phút = 12 giây/request
                if hasattr(self, '_last_gemini_request_time'):
                    time_since_last = time.time() - self._last_gemini_request_time
                    min_delay = getattr(self, 'gemini_rate_limit_delay', 12.0)
                    if time_since_last < min_delay:
                        sleep_time = min_delay - time_since_last
                        logger.debug(f"Rate limiting: waiting {sleep_time:.2f}s before next Gemini request")
                        time.sleep(sleep_time)
                
                # Retry logic với exponential backoff cho quota errors
                max_retries = 3
                retry_delay = 30.0  # Bắt đầu với 30 giây (theo error message)
                
                response = None
                for attempt in range(max_retries):
                    try:
                        response = self.gemini_model.generate_content([
                            pil_image,
                            prompt
                        ])
                        self._last_gemini_request_time = time.time()
                        break  # Thành công, thoát khỏi retry loop
                    except Exception as e:
                        error_str = str(e)
                        
                        # Kiểm tra nếu là quota error (429)
                        if "429" in error_str or "quota" in error_str.lower() or "rate limit" in error_str.lower():
                            # Kiểm tra xem có phải daily quota limit không
                            is_daily_quota = "perday" in error_str.lower() or "per day" in error_str.lower() or "GenerateRequestsPerDay" in error_str
                            
                            if is_daily_quota:
                                # Daily quota exceeded - không nên retry vì sẽ không có ích
                                if not hasattr(self, '_daily_quota_warned'):
                                    logger.error(
                                        f"❌ Gemini API daily quota exceeded (20 requests/day for free tier).\n"
                                        f"Bạn đã dùng hết quota miễn phí hôm nay.\n"
                                        f"Giải pháp:\n"
                                        f"1. Đợi đến ngày mai để quota reset\n"
                                        f"2. Nâng cấp lên paid tier tại https://ai.google.dev/pricing\n"
                                        f"3. Chuyển sang dùng OCR engine khác (PaddleOCR/EasyOCR) trong config.yaml\n"
                                        f"   → Đổi: engine: 'paddleocr' hoặc engine: 'easyocr'"
                                    )
                                    self._daily_quota_warned = True
                                
                                # Trả về kết quả rỗng cho frame này
                                results.append({
                                    "frame_num": frame_data.get("frame_num", 0),
                                    "timestamp": frame_data.get("timestamp", 0),
                                    "text": "",
                                    "text_lines": [],
                                    "boxes": [],
                                    "line_boxes": [],
                                    "confidences": [],
                                    "char_positions": []
                                })
                                break  # Thoát khỏi retry loop, tiếp tục frame tiếp theo
                            
                            # Rate limit (per minute) - có thể retry
                            # Extract retry delay từ error message nếu có
                            if "retry in" in error_str.lower() or "retry_delay" in error_str.lower():
                                # Cố gắng extract số giây từ error message
                                match = re.search(r'(\d+\.?\d*)\s*seconds?', error_str, re.IGNORECASE)
                                if match:
                                    retry_delay = float(match.group(1)) + 2  # Thêm 2 giây buffer
                            
                            if attempt < max_retries - 1:
                                logger.warning(
                                    f"Gemini rate limit exceeded for frame {frame_data.get('frame_num', 'unknown')} "
                                    f"(attempt {attempt + 1}/{max_retries}). "
                                    f"Retrying in {retry_delay:.1f}s..."
                                )
                                time.sleep(retry_delay)
                                retry_delay *= 1.5  # Tăng delay mỗi lần retry
                                continue
                            else:
                                logger.error(
                                    f"Gemini rate limit exceeded after {max_retries} attempts for frame {frame_data.get('frame_num', 'unknown')}. "
                                    f"Please wait or upgrade your API plan."
                                )
                                raise
                        else:
                            # Lỗi khác, không retry
                            raise
                
                # Lấy text từ response
                text = response.text.strip() if hasattr(response, 'text') and response.text else ""
                
                # Gemini không trả về bounding boxes, nên ta tạo dummy boxes
                # Dùng toàn bộ vùng dưới frame (giả định text ở dưới như karaoke)
                h, w = frame.shape[:2]
                # Tạo box cho toàn bộ vùng dưới 30% của frame
                dummy_box = [
                    [0, int(h * 0.7)],      # Top-left
                    [w, int(h * 0.7)],      # Top-right
                    [w, h],                 # Bottom-right
                    [0, h]                  # Bottom-left
                ]
                
                # Parse text thành các dòng
                lines = [line.strip() for line in text.split('\n') if line.strip()]
                
                if not lines:
                    # Không có text
                    results.append({
                        "frame_num": frame_data["frame_num"],
                        "timestamp": frame_data["timestamp"],
                        "text": "",
                        "text_lines": [],
                        "boxes": [],
                        "line_boxes": [],
                        "confidences": [],
                        "char_positions": []
                    })
                    continue
                
                # Tạo kết quả với format giống PaddleOCR
                boxes = []
                confidences = []
                char_positions = []
                line_boxes = []
                
                # Chia vùng dưới thành các dòng (giả định)
                num_lines = len(lines)
                line_height = int((h * 0.3) / max(num_lines, 1))
                
                for i, line_text in enumerate(lines):
                    # Tạo box cho từng dòng (chia đều vùng dưới)
                    y_top = int(h * 0.7) + (i * line_height)
                    y_bottom = min(int(h * 0.7) + ((i + 1) * line_height), h)
                    
                    line_box = [
                        [0, y_top],
                        [w, y_top],
                        [w, y_bottom],
                        [0, y_bottom]
                    ]
                    
                    boxes.append(line_box)
                    line_boxes.append(line_box)
                    confidences.append(0.9)  # Gemini không có confidence, dùng giá trị mặc định
                    
                    center_x = w / 2
                    center_y = (y_top + y_bottom) / 2
                    char_positions.append((center_x, center_y))
                
                # Join các dòng
                full_text = " ".join(lines)
                
                # Post-process text
                full_text = self._post_process_text(full_text)
                
                results.append({
                    "frame_num": frame_data["frame_num"],
                    "timestamp": frame_data["timestamp"],
                    "text": full_text,
                    "text_lines": lines,
                    "boxes": boxes,
                    "line_boxes": line_boxes,
                    "confidences": confidences,
                    "char_positions": char_positions
                })
                
            except Exception as e:
                logger.warning(f"Gemini failed for frame {frame_data['frame_num']}: {e}")
                # Thêm kết quả rỗng
                results.append({
                    "frame_num": frame_data["frame_num"],
                    "timestamp": frame_data["timestamp"],
                    "text": "",
                    "text_lines": [],
                    "boxes": [],
                    "line_boxes": [],
                    "confidences": [],
                    "char_positions": []
                })
        
        return results


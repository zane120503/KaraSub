"""
Gemini Post-Processor - Sửa lỗi chính tả và gộp dòng bằng Gemini
Bước 2 của pipeline: Xử lý raw_log.json từ PaddleOCR
"""

import json
import logging
import time
import re
from pathlib import Path
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

# Lazy import Gemini
GEMINI_AVAILABLE = None

def _check_gemini_available():
    """Kiểm tra Gemini có sẵn không"""
    global GEMINI_AVAILABLE
    if GEMINI_AVAILABLE is not None:
        return GEMINI_AVAILABLE
    
    try:
        import google.generativeai as genai
        GEMINI_AVAILABLE = True
        logger.info("Google Gemini API is available")
    except (ImportError, OSError) as e:
        GEMINI_AVAILABLE = False
        logger.info(f"Google Gemini API not available: {e}")
    
    return GEMINI_AVAILABLE


class GeminiPostProcessor:
    """Xử lý raw_log.json bằng Gemini để sửa lỗi chính tả và gộp dòng"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        ocr_config = config.get("ocr", {})
        
        if not _check_gemini_available():
            raise ImportError(
                "Google Gemini API not installed. Install with: pip install google-generativeai"
            )
        
        import google.generativeai as genai
        import os
        
        # Load .env nếu có
        try:
            from dotenv import load_dotenv
            from pathlib import Path
            env_path = Path(__file__).parent.parent / '.env'
            load_dotenv(dotenv_path=env_path)
        except Exception:
            pass
        
        # Lấy API key
        api_key = ocr_config.get("gemini_api_key")
        if not api_key:
            api_key = os.getenv("GEMINI_API_KEY")
        
        if not api_key:
            raise ImportError(
                "Google Gemini API key not found. Set GEMINI_API_KEY environment variable "
                "or provide gemini_api_key in config.yaml"
            )
        
        genai.configure(api_key=api_key)
        
        # Chọn model
        model_name = ocr_config.get("gemini_model", "gemini-1.5-flash")
        try:
            self.model = genai.GenerativeModel(model_name)
            logger.info(f"Initialized Gemini model: {model_name}")
        except Exception as e:
            logger.warning(f"Failed to initialize {model_name}, trying gemini-1.5-flash")
            try:
                self.model = genai.GenerativeModel("gemini-1.5-flash")
            except Exception:
                raise ImportError(f"Could not initialize Gemini model: {e}")
        
        # Rate limiting
        self.rate_limit_delay = ocr_config.get("gemini_rate_limit_delay", 12.0)
        self._last_request_time = 0
        
        # Prompt mặc định
        lang = ocr_config.get("lang", "vi")
        lang_desc = "tiếng Việt" if lang in ["vi", "vietnamese"] else "the language in the data"
        
        self.prompt_template = f"""Bạn là một AI chuyên xử lý hậu kỳ cho dữ liệu OCR.

INPUT: Tôi cung cấp cho bạn một danh sách JSON chứa các dòng lyrics thô được quét từ video karaoke. Dữ liệu này chứa nhiều lỗi:
1. Lỗi sai chính tả (do OCR tiếng Việt kém, ví dụ: "sou" thay vì "sau", "nảy" thay vì "này")
2. Lỗi lặp dòng (duplicate) - các dòng liên tiếp có nội dung tương tự nhau do OCR quét nhiều lần 1 câu
3. Lỗi ngắt dòng sai

FORMAT INPUT:
Mỗi entry có format:
{{
  "line_id": 1,
  "text_content": "Mãi sou nảy anh mơi biet",
  "words_timing": [
    {{"index": 0, "end_time": "00:14.90"}},
    {{"index": 1, "end_time": "00:15.50"}},
    ...
  ]
}}

TASK:
1. Sửa lỗi chính tả: Dựa vào ngữ cảnh bài hát {lang_desc}, hãy sửa lại các từ bị sai dấu hoặc sai ký tự trong "text_content".
2. Merge (Gộp dòng): Nếu thấy các dòng liên tiếp có nội dung tương tự nhau (do OCR quét nhiều lần 1 câu), hãy gộp chúng lại thành 1 dòng duy nhất.
   - Giữ lại line_id của dòng đầu tiên
   - text_content = text đã sửa chính tả
   - words_timing = gộp timing của tất cả words từ các dòng, giữ nguyên index và end_time
3. Giữ nguyên format JSON và các key (line_id, text_content, words_timing)

OUTPUT: Trả về định dạng JSON đã làm sạch. Chỉ trả về JSON, không có giải thích hay markdown.

Dữ liệu input:
{{input_data}}
"""
    
    def process_raw_log(self, input_json_path: str, output_json_path: Optional[str] = None) -> str:
        """
        Xử lý raw_log.json bằng Gemini
        
        Args:
            input_json_path: Đường dẫn file raw_log.json
            output_json_path: Đường dẫn file output (nếu None, sẽ tạo tên tự động)
        
        Returns:
            Đường dẫn file JSON đã xử lý
        """
        input_path = Path(input_json_path)
        if not input_path.exists():
            raise FileNotFoundError(f"File không tồn tại: {input_json_path}")
        
        # Đọc raw_log.json
        logger.info(f"Đang đọc file: {input_json_path}")
        with open(input_path, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)
        
        logger.info(f"Đã đọc {len(raw_data)} entries từ raw_log.json")
        
        # Chia nhỏ dữ liệu nếu quá lớn (Gemini có giới hạn token)
        # Mỗi batch khoảng 50-100 entries
        batch_size = 50
        all_processed = []
        
        for batch_start in range(0, len(raw_data), batch_size):
            batch_end = min(batch_start + batch_size, len(raw_data))
            batch = raw_data[batch_start:batch_end]
            
            logger.info(f"Đang xử lý batch {batch_start//batch_size + 1}: entries {batch_start+1}-{batch_end}/{len(raw_data)}")
            
            # Gọi Gemini
            processed_batch = self._process_batch(batch)
            all_processed.extend(processed_batch)
            
            # Rate limiting
            if batch_end < len(raw_data):
                time_since_last = time.time() - self._last_request_time
                if time_since_last < self.rate_limit_delay:
                    sleep_time = self.rate_limit_delay - time_since_last
                    logger.info(f"Rate limiting: đợi {sleep_time:.1f}s trước batch tiếp theo...")
                    time.sleep(sleep_time)
        
        # Lưu kết quả
        if output_json_path is None:
            output_path = input_path.parent / f"{input_path.stem}_cleaned.json"
        else:
            output_path = Path(output_json_path)
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(all_processed, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Pipeline Bước 2 hoàn thành: Đã xử lý {len(all_processed)} entries (từ {len(raw_data)} entries ban đầu)")
        logger.info(f"File output: {output_path}")
        
        return str(output_path)
    
    def _process_batch(self, batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Xử lý một batch entries bằng Gemini"""
        import google.generativeai as genai
        
        # Format batch thành JSON string
        batch_json = json.dumps(batch, ensure_ascii=False, indent=2)
        
        # Tạo prompt
        prompt = self.prompt_template.format(input_data=batch_json)
        
        # Rate limiting
        time_since_last = time.time() - self._last_request_time
        if time_since_last < self.rate_limit_delay:
            sleep_time = self.rate_limit_delay - time_since_last
            logger.debug(f"Rate limiting: đợi {sleep_time:.1f}s...")
            time.sleep(sleep_time)
        
        # Gọi Gemini
        max_retries = 3
        retry_delay = 30.0
        response_text = ""
        
        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(prompt)
                self._last_request_time = time.time()
                
                # Parse response
                response_text = response.text.strip() if hasattr(response, 'text') and response.text else ""
                
                # Loại bỏ markdown code blocks nếu có
                if response_text.startswith("```"):
                    # Tìm và extract JSON từ code block
                    match = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', response_text, re.DOTALL)
                    if match:
                        response_text = match.group(1)
                    else:
                        # Thử extract JSON trực tiếp
                        match = re.search(r'(\[.*?\])', response_text, re.DOTALL)
                        if match:
                            response_text = match.group(1)
                
                # Parse JSON
                processed_data = json.loads(response_text)
                
                # Validate format
                if not isinstance(processed_data, list):
                    raise ValueError("Response không phải là list")
                
                # Validate mỗi entry có đủ fields
                for entry in processed_data:
                    if not isinstance(entry, dict):
                        raise ValueError("Entry không phải là dict")
                    if "text" not in entry or "start" not in entry or "end" not in entry:
                        raise ValueError("Entry thiếu fields: text, start, hoặc end")
                
                logger.info(f"Đã xử lý batch: {len(processed_data)} entries")
                return processed_data
                
            except json.JSONDecodeError as e:
                logger.warning(f"Lỗi parse JSON (attempt {attempt + 1}/{max_retries}): {e}")
                logger.debug(f"Response text: {response_text[:500]}...")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    retry_delay *= 1.5
                    continue
                else:
                    logger.error("Không thể parse JSON sau nhiều lần thử. Trả về dữ liệu gốc.")
                    return batch
                    
            except Exception as e:
                error_str = str(e)
                if "429" in error_str or "quota" in error_str.lower() or "rate limit" in error_str.lower():
                    if attempt < max_retries - 1:
                        logger.warning(f"Rate limit (attempt {attempt + 1}/{max_retries}), đợi {retry_delay:.1f}s...")
                        time.sleep(retry_delay)
                        retry_delay *= 1.5
                        continue
                    else:
                        logger.error("Rate limit sau nhiều lần thử. Trả về dữ liệu gốc.")
                        return batch
                else:
                    logger.error(f"Lỗi khi gọi Gemini: {e}")
                    if attempt < max_retries - 1:
                        time.sleep(retry_delay)
                        retry_delay *= 1.5
                        continue
                    else:
                        logger.error("Lỗi sau nhiều lần thử. Trả về dữ liệu gốc.")
                        return batch
        
        # Fallback: trả về dữ liệu gốc
        return batch


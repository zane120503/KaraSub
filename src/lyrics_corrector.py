"""
Lyrics Corrector - Sửa lỗi chính tả dựa trên file lyrics đúng
"""

import logging
import re
from typing import List, Dict, Any, Optional
from difflib import SequenceMatcher
from pathlib import Path

logger = logging.getLogger(__name__)


class LyricsCorrector:
    """Sửa lỗi chính tả dựa trên file lyrics đúng"""
    
    def __init__(self, lyrics_file: Optional[str] = None):
        self.lyrics_file = lyrics_file
        self.lyrics_words = []  # Danh sách tất cả từ trong lyrics
        self.lyrics_phrases = []  # Danh sách các cụm từ/câu trong lyrics
        
        if lyrics_file:
            self._load_lyrics(lyrics_file)
    
    def _load_lyrics(self, lyrics_file: str):
        """Đọc và parse file lyrics"""
        try:
            lyrics_path = Path(lyrics_file)
            if not lyrics_path.exists():
                logger.warning(f"Lyrics file not found: {lyrics_file}")
                return
            
            with open(lyrics_path, "r", encoding="utf-8") as f:
                content = f.read()
            
            # Parse lyrics: tách thành từ và cụm từ
            # Loại bỏ dòng trống và comment
            lines = [line.strip() for line in content.split("\n") 
                    if line.strip() and not line.strip().startswith("#")]
            
            # Tách thành từ (bao gồm cả từ có dấu tiếng Việt)
            all_words = []
            for line in lines:
                # Tách theo khoảng trắng (giữ nguyên dấu tiếng Việt)
                # Sử dụng split() thay vì regex để giữ nguyên dấu
                words = line.split()
                for word in words:
                    # Loại bỏ dấu câu ở đầu/cuối nhưng giữ dấu tiếng Việt
                    word_clean = word.strip('.,!?;:()[]{}\'"')
                    if word_clean:
                        all_words.append(word_clean.lower())
            
            # Loại bỏ trùng lặp nhưng giữ thứ tự
            seen = set()
            unique_words = []
            for word in all_words:
                if word not in seen:
                    seen.add(word)
                    unique_words.append(word)
            
            self.lyrics_words = unique_words
            
            # Lưu các cụm từ (2-5 từ liên tiếp) để match tốt hơn
            self.lyrics_phrases = []
            for line in lines:
                words = line.split()
                # Tạo các cụm từ 2-5 từ
                for n in range(2, min(6, len(words) + 1)):
                    for i in range(len(words) - n + 1):
                        phrase = " ".join(words[i:i+n]).lower()
                        self.lyrics_phrases.append(phrase)
            
            logger.info(f"Loaded {len(self.lyrics_words)} words and {len(self.lyrics_phrases)} phrases from lyrics file")
            
        except Exception as e:
            logger.error(f"Error loading lyrics file: {e}")
            self.lyrics_words = []
            self.lyrics_phrases = []
    
    def correct_text(self, text: str, similarity_threshold: float = 0.7) -> str:
        """
        Sửa lỗi chính tả trong text dựa trên lyrics đúng
        
        Args:
            text: Text cần sửa
            similarity_threshold: Ngưỡng similarity để coi là match (0-1)
        
        Returns:
            Text đã được sửa
        """
        if not self.lyrics_words or not text:
            return text
        
        # Tách text thành từ
        words = text.split()
        corrected_words = []
        
        for word in words:
            # Giữ nguyên dấu tiếng Việt khi so sánh
            # Chỉ loại bỏ dấu câu nhưng giữ dấu tiếng Việt
            word_clean = word.strip('.,!?;:()[]{}\'"').lower()
            
            if not word_clean:
                corrected_words.append(word)
                continue
            
            # Tìm từ gần giống nhất trong lyrics
            best_match = None
            best_similarity = 0
            
            for lyrics_word in self.lyrics_words:
                lyrics_word_clean = lyrics_word.strip('.,!?;:()[]{}\'"').lower()
                if not lyrics_word_clean:
                    continue
                
                # So sánh với cả 2 cách: có dấu và không dấu
                # 1. So sánh trực tiếp (có dấu)
                similarity1 = SequenceMatcher(None, word_clean, lyrics_word_clean).ratio()
                
                # 2. So sánh sau khi loại bỏ dấu (cho tiếng Việt)
                # Loại bỏ dấu tiếng Việt để so sánh
                import unicodedata
                word_no_diacritics = ''.join(c for c in unicodedata.normalize('NFD', word_clean) 
                                            if unicodedata.category(c) != 'Mn').lower()
                lyrics_no_diacritics = ''.join(c for c in unicodedata.normalize('NFD', lyrics_word_clean) 
                                              if unicodedata.category(c) != 'Mn').lower()
                similarity2 = SequenceMatcher(None, word_no_diacritics, lyrics_no_diacritics).ratio()
                
                # Lấy similarity cao nhất
                similarity = max(similarity1, similarity2)
                
                if similarity > best_similarity and similarity >= similarity_threshold:
                    best_similarity = similarity
                    best_match = lyrics_word
            
            if best_match and best_similarity >= similarity_threshold:
                # Giữ nguyên case và dấu câu của từ gốc
                # Giữ dấu câu ban đầu nếu có
                punctuation_start = ""
                punctuation_end = ""
                if word and word[0] in '.,!?;:()[]{}\'"':
                    punctuation_start = word[0]
                if word and word[-1] in '.,!?;:()[]{}\'"':
                    punctuation_end = word[-1]
                
                if word and word[0].isupper():
                    best_match = best_match.capitalize()
                
                corrected_word = punctuation_start + best_match + punctuation_end
                corrected_words.append(corrected_word)
            else:
                corrected_words.append(word)
        
        return " ".join(corrected_words)
    
    def correct_phrase(self, text: str, similarity_threshold: float = 0.75) -> str:
        """
        Sửa lỗi chính tả cho cả cụm từ/câu
        
        Args:
            text: Text cần sửa
            similarity_threshold: Ngưỡng similarity để coi là match
        
        Returns:
            Text đã được sửa
        """
        if not self.lyrics_phrases or not text:
            return text
        
        text_lower = text.lower()
        
        # Tìm cụm từ dài nhất match với lyrics
        best_match = None
        best_similarity = 0
        best_length = 0
        
        for phrase in self.lyrics_phrases:
            similarity = SequenceMatcher(None, text_lower, phrase).ratio()
            
            # Ưu tiên cụm từ dài hơn nếu similarity tương đương
            if (similarity > best_similarity or 
                (similarity == best_similarity and len(phrase) > best_length)):
                if similarity >= similarity_threshold:
                    best_similarity = similarity
                    best_match = phrase
                    best_length = len(phrase)
        
        if best_match and best_similarity >= similarity_threshold:
            # Giữ nguyên case của từ đầu
            if text and text[0].isupper():
                best_match = best_match.capitalize()
            return best_match
        
        return text
    
    def correct_with_context(self, text: str, context_window: int = 5) -> str:
        """
        Sửa lỗi với context (xem xét các từ xung quanh)
        Cải thiện: tìm và thay thế cả cụm từ thay vì từng từ
        
        Args:
            text: Text cần sửa
            context_window: Số từ xung quanh để xem xét
        
        Returns:
            Text đã được sửa
        """
        if not self.lyrics_phrases or not text:
            return text
        
        text_lower = text.lower()
        words = text.split()
        corrected_words = words.copy()
        
        # Tìm cụm từ dài nhất trong lyrics match với text
        # Ưu tiên cụm từ dài hơn để sửa nhiều từ cùng lúc
        best_phrase = None
        best_similarity = 0
        best_start = -1
        best_length = 0
        
        # Thử các cụm từ có độ dài từ 2 đến min(10, len(words))
        for phrase_len in range(min(10, len(words)), 1, -1):  # Từ dài đến ngắn
            for start_idx in range(len(words) - phrase_len + 1):
                text_segment = " ".join(words[start_idx:start_idx + phrase_len]).lower()
                
                # Tìm phrase trong lyrics match tốt nhất
                for phrase in self.lyrics_phrases:
                    if len(phrase.split()) != phrase_len:
                        continue
                    
                    similarity = SequenceMatcher(None, text_segment, phrase).ratio()
                    
                    if similarity > best_similarity and similarity >= 0.7:
                        best_similarity = similarity
                        best_phrase = phrase
                        best_start = start_idx
                        best_length = phrase_len
        
        # Thay thế cụm từ nếu tìm thấy match tốt
        if best_phrase and best_start >= 0:
            phrase_words = best_phrase.split()
            # Giữ nguyên case của từ đầu
            if words[best_start] and words[best_start][0].isupper():
                phrase_words[0] = phrase_words[0].capitalize()
            
            # Thay thế các từ trong cụm
            for i in range(best_length):
                if best_start + i < len(corrected_words):
                    corrected_words[best_start + i] = phrase_words[i] if i < len(phrase_words) else corrected_words[best_start + i]
        
        # Sửa các từ còn lại không nằm trong cụm đã sửa
        for i, word in enumerate(words):
            # Bỏ qua nếu đã được sửa trong cụm từ trên
            if best_start >= 0 and best_start <= i < best_start + best_length:
                continue
            
            word_clean = re.sub(r'[^\w]', '', word.lower())
            if not word_clean:
                continue
            
            # Tìm từ gần giống nhất trong lyrics
            best_match = None
            best_sim = 0
            
            for lyrics_word in self.lyrics_words:
                lyrics_word_clean = re.sub(r'[^\w]', '', lyrics_word.lower())
                if not lyrics_word_clean:
                    continue
                
                similarity = SequenceMatcher(None, word_clean, lyrics_word_clean).ratio()
                
                if similarity > best_sim and similarity >= 0.75:
                    best_sim = similarity
                    best_match = lyrics_word
            
            if best_match:
                if word[0].isupper():
                    best_match = best_match.capitalize()
                corrected_words[i] = best_match
        
        return " ".join(corrected_words)


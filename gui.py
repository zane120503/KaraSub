"""
KaraSub GUI - Giao diện đồ họa cho hệ thống KaraSub
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import sys
import os
from pathlib import Path
import queue
import io

# Load .env file early (before importing other modules)
try:
    from dotenv import load_dotenv
    # Load .env from project root
    env_path = Path(__file__).parent / '.env'
    load_dotenv(dotenv_path=env_path)
except ImportError:
    pass  # python-dotenv not installed, skip

# Import main processing functions
from src.video_processor import VideoProcessor
from src.ocr_engine import OCREngine
from src.color_tracker import ColorTracker
from src.timestamp_detector import TimestampDetector
from src.ass_generator import ASSGenerator
from src.text_region_detector import TextRegionDetector
from src.lyrics_corrector import LyricsCorrector
from src.utils import load_config, setup_logging
from src.gemini_postprocessor import GeminiPostProcessor
from src.json_to_ass import JSONToASSConverter
from src.whisperx_engine import WhisperXEngine

# Fix encoding cho Windows
if sys.platform == 'win32':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass


class KaraSubGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("KaraSub - Tạo Phụ Đề Karaoke Tự Động")
        self.root.geometry("950x750")
        self.root.resizable(True, True)
        
        # Variables
        self.video_path = tk.StringVar()
        self.audio_path = tk.StringVar()  # Dùng cho WhisperX Audio Mode
        self.lyrics_path = tk.StringVar()
        self.output_path = tk.StringVar(value=str(Path("output").absolute()))
        self.config_path = tk.StringVar(value="config.yaml")
        self.format_var = tk.StringVar(value="ass")
        self.lang_var = tk.StringVar(value="vi")
        self.whisper_lang_var = tk.StringVar(value="auto")
        self.gpu_var = tk.BooleanVar(value=True)
        self.use_lyrics_var = tk.BooleanVar(value=False)
        self.whisperx_diarization_var = tk.BooleanVar(value=False)
        
        # Pipeline mode variables
        self.mode_var = tk.StringVar(value="normal")  # "normal" or "pipeline"
        self.pipeline_step_var = tk.StringVar(value="full")  # "step1" (raw_log only) or "full" (all steps)
        
        # Processing state
        self.is_processing = False
        self.process_thread = None
        self.log_queue = queue.Queue()
        
        # Setup UI
        self.create_widgets()
        self.check_log_queue()
        
        # Center window
        self.center_window()
    
    def center_window(self):
        """Center window on screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        """Create all UI widgets"""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title
        title_label = ttk.Label(
            main_frame, 
            text="KaraSub - Tạo Phụ Đề Karaoke Tự Động",
            font=("Arial", 16, "bold")
        )
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        row = 1
        
        # Video Input
        ttk.Label(main_frame, text="Video Input:", font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        ttk.Entry(main_frame, textvariable=self.video_path, width=50).grid(
            row=row, column=1, sticky=(tk.W, tk.E), padx=5, pady=5
        )
        ttk.Button(main_frame, text="Chọn File...", command=self.browse_video).grid(
            row=row, column=2, padx=5, pady=5
        )
        row += 1
        # Audio Input (WhisperX)
        ttk.Label(main_frame, text="Audio Input (WhisperX):", font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        ttk.Entry(main_frame, textvariable=self.audio_path, width=50).grid(
            row=row, column=1, sticky=(tk.W, tk.E), padx=5, pady=5
        )
        ttk.Button(main_frame, text="Chọn Audio...", command=self.browse_audio).grid(
            row=row, column=2, padx=5, pady=5
        )
        # Lưu ý: chỉ dùng khi chọn WhisperX Audio Mode
        row += 1
        # WhisperX options (Audio mode)
        whisperx_frame = ttk.LabelFrame(main_frame, text="WhisperX Audio Options", padding="5")
        whisperx_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), padx=5, pady=5)
        whisperx_frame.columnconfigure(1, weight=1)

        ttk.Label(whisperx_frame, text="Ngôn ngữ (WhisperX):", font=("Arial", 10)).grid(
            row=0, column=0, sticky=tk.W, pady=2
        )
        whisper_lang_combo = ttk.Combobox(
            whisperx_frame,
            textvariable=self.whisper_lang_var,
            values=("auto", "vi", "en", "ch"),
            state="readonly",
            width=10
        )
        whisper_lang_combo.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)
        whisper_lang_combo.set(self.whisper_lang_var.get())
        whisper_lang_combo.bind("<<ComboboxSelected>>", lambda e: self.whisper_lang_var.set(whisper_lang_combo.get()))

        ttk.Checkbutton(
            whisperx_frame,
            text="Diarization (nhận diện người nói)",
            variable=self.whisperx_diarization_var
        ).grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=2)

        ttk.Label(whisperx_frame, text="Chỉ áp dụng khi chọn WhisperX Audio Mode", font=("Arial", 9, "italic"), foreground="gray").grid(
            row=2, column=0, columnspan=2, sticky=tk.W, pady=2
        )

        row += 1
        
        # Lyrics Input (optional)
        ttk.Label(main_frame, text="File Lyrics (tùy chọn):", font=("Arial", 10)).grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        lyrics_frame = ttk.Frame(main_frame)
        lyrics_frame.grid(row=row, column=1, columnspan=2, sticky=(tk.W, tk.E), padx=5, pady=5)
        lyrics_frame.columnconfigure(0, weight=1)
        
        self.lyrics_entry = ttk.Entry(lyrics_frame, textvariable=self.lyrics_path, width=50)
        self.lyrics_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(lyrics_frame, text="Chọn File...", command=self.browse_lyrics).grid(
            row=0, column=1, padx=2
        )
        self.use_lyrics_check = ttk.Checkbutton(
            lyrics_frame, 
            text="Sử dụng lyrics để sửa lỗi chính tả",
            variable=self.use_lyrics_var,
            command=self.toggle_lyrics
        )
        self.use_lyrics_check.grid(row=0, column=2, padx=5)
        row += 1
        
        # Output Path
        ttk.Label(main_frame, text="Thư mục Output:", font=("Arial", 10)).grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        ttk.Entry(main_frame, textvariable=self.output_path, width=50).grid(
            row=row, column=1, sticky=(tk.W, tk.E), padx=5, pady=5
        )
        ttk.Button(main_frame, text="Chọn Thư Mục...", command=self.browse_output).grid(
            row=row, column=2, padx=5, pady=5
        )
        row += 1
        
        # Processing Mode
        ttk.Label(main_frame, text="Chế Độ Xử Lý:", font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        mode_frame = ttk.Frame(main_frame)
        mode_frame.grid(row=row, column=1, sticky=tk.W, padx=5, pady=5)
        
        normal_radio = ttk.Radiobutton(
            mode_frame, 
            text="Normal Mode (Mặc định)", 
            variable=self.mode_var, 
            value="normal",
            command=self.on_mode_change
        )
        normal_radio.pack(side=tk.LEFT, padx=5)
        
        pipeline_radio = ttk.Radiobutton(
            mode_frame, 
            text="Pipeline Mode (PaddleOCR → Gemini → ASS)", 
            variable=self.mode_var, 
            value="pipeline",
            command=self.on_mode_change
        )
        pipeline_radio.pack(side=tk.LEFT, padx=5)
        whisperx_radio = ttk.Radiobutton(
            mode_frame, 
            text="WhisperX Audio Mode (Audio → ASS)", 
            variable=self.mode_var, 
            value="whisperx_audio",
            command=self.on_mode_change
        )
        whisperx_radio.pack(side=tk.LEFT, padx=5)
        row += 1
        
        # Pipeline options (hidden by default)
        self.pipeline_frame = ttk.LabelFrame(main_frame, text="Tùy Chọn Pipeline", padding="5")
        self.pipeline_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), padx=5, pady=5)
        self.pipeline_frame.columnconfigure(0, weight=1)
        
        step1_radio = ttk.Radiobutton(
            self.pipeline_frame,
            text="Chỉ tạo raw_log.json (Bước 1) - Dùng cho Gemini web",
            variable=self.pipeline_step_var,
            value="step1"
        )
        step1_radio.grid(row=0, column=0, sticky=tk.W, pady=2)
        
        full_radio = ttk.Radiobutton(
            self.pipeline_frame,
            text="Chạy toàn bộ pipeline (Bước 1 + 2 + 3) - Cần Gemini API key",
            variable=self.pipeline_step_var,
            value="full"
        )
        full_radio.grid(row=1, column=0, sticky=tk.W, pady=2)
        
        self.pipeline_frame.grid_remove()  # Hide by default
        row += 1
        
        # Separator
        ttk.Separator(main_frame, orient='horizontal').grid(
            row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10
        )
        row += 1
        
        # Format
        ttk.Label(main_frame, text="Format Output:", font=("Arial", 10)).grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        format_frame = ttk.Frame(main_frame)
        format_frame.grid(row=row, column=1, sticky=tk.W, padx=5, pady=5)
        ttk.Radiobutton(format_frame, text="ASS", variable=self.format_var, value="ass").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(format_frame, text="LRC", variable=self.format_var, value="lrc").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(format_frame, text="Cả Hai", variable=self.format_var, value="both").pack(side=tk.LEFT, padx=5)
        row += 1
        
        # Language
        ttk.Label(main_frame, text="Ngôn Ngữ OCR:", font=("Arial", 10)).grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        lang_frame = ttk.Frame(main_frame)
        lang_frame.grid(row=row, column=1, sticky=tk.W, padx=5, pady=5)
        ttk.Radiobutton(lang_frame, text="Tiếng Việt", variable=self.lang_var, value="vi").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(lang_frame, text="Tiếng Anh", variable=self.lang_var, value="en").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(lang_frame, text="Tiếng Trung", variable=self.lang_var, value="ch").pack(side=tk.LEFT, padx=5)
        row += 1
        
        # GPU/CPU
        ttk.Label(main_frame, text="Sử dụng GPU:", font=("Arial", 10)).grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        ttk.Checkbutton(main_frame, text="Sử dụng GPU (khuyến nghị)", variable=self.gpu_var).grid(
            row=row, column=1, sticky=tk.W, padx=5, pady=5
        )
        row += 1
        
        # Config File
        ttk.Label(main_frame, text="File Config:", font=("Arial", 10)).grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        config_frame = ttk.Frame(main_frame)
        config_frame.grid(row=row, column=1, columnspan=2, sticky=(tk.W, tk.E), padx=5, pady=5)
        config_frame.columnconfigure(0, weight=1)
        ttk.Entry(config_frame, textvariable=self.config_path, width=50).grid(
            row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5)
        )
        ttk.Button(config_frame, text="Chọn File...", command=self.browse_config).grid(
            row=0, column=1
        )
        row += 1
        
        # Separator
        ttk.Separator(main_frame, orient='horizontal').grid(
            row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10
        )
        row += 1
        
        # Run Button
        self.run_button = ttk.Button(
            main_frame, 
            text="Bắt Đầu Xử Lý", 
            command=self.start_processing,
            style="Accent.TButton"
        )
        self.run_button.grid(row=row, column=0, columnspan=3, pady=10)
        row += 1
        
        # Progress Bar
        self.progress_var = tk.StringVar(value="Sẵn sàng")
        ttk.Label(main_frame, textvariable=self.progress_var, font=("Arial", 9)).grid(
            row=row, column=0, columnspan=3, pady=5
        )
        row += 1
        
        self.progress_bar = ttk.Progressbar(
            main_frame, 
            mode='indeterminate',
            length=400
        )
        self.progress_bar.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), padx=5, pady=5)
        row += 1
        
        # Log Output
        ttk.Label(main_frame, text="Log Output:", font=("Arial", 10, "bold")).grid(
            row=row, column=0, columnspan=3, sticky=tk.W, pady=(10, 5)
        )
        row += 1
        
        # Scrollable text area for logs
        log_frame = ttk.Frame(main_frame)
        log_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(row, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            width=80,
            height=15,
            wrap=tk.WORD,
            font=("Consolas", 9)
        )
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure text tags for different log levels
        self.log_text.tag_config("INFO", foreground="black")
        self.log_text.tag_config("SUCCESS", foreground="green")
        self.log_text.tag_config("ERROR", foreground="red")
        self.log_text.tag_config("WARNING", foreground="orange")
        
        # Initial log message
        self.log("Chào mừng đến với KaraSub GUI!\n", "INFO")
        self.log("Vui lòng chọn file video và cấu hình, sau đó nhấn 'Bắt Đầu Xử Lý'.\n", "INFO")
    
    def toggle_lyrics(self):
        """Enable/disable lyrics entry based on checkbox"""
        if self.use_lyrics_var.get():
            self.lyrics_entry.config(state="normal")
        else:
            self.lyrics_entry.config(state="disabled")
    
    def on_mode_change(self):
        """Handle mode change (normal vs pipeline)"""
        if self.mode_var.get() == "pipeline":
            self.pipeline_frame.grid()
            # Disable lyrics correction in pipeline mode (Gemini handles it)
            self.use_lyrics_check.config(state="disabled")
            self.use_lyrics_var.set(False)
            self.lyrics_entry.config(state="disabled")
        else:
            self.pipeline_frame.grid_remove()
            self.use_lyrics_check.config(state="normal")
            self.toggle_lyrics()
        if self.mode_var.get() == "whisperx_audio":
            # Ẩn pipeline frame, tắt lyrics correction vì không dùng cho audio
            self.pipeline_frame.grid_remove()
            self.use_lyrics_check.config(state="disabled")
            self.use_lyrics_var.set(False)
            self.lyrics_entry.config(state="disabled")
    
    def browse_video(self):
        """Browse for video file"""
        filename = filedialog.askopenfilename(
            title="Chọn file video",
            filetypes=[
                ("Video files", "*.mp4 *.avi *.mkv *.mov *.flv *.wmv"),
                ("All files", "*.*")
            ]
        )
        if filename:
            self.video_path.set(filename)
            self.log(f"Đã chọn video: {filename}\n", "INFO")
    
    def browse_audio(self):
        """Browse for audio file (WhisperX)"""
        filename = filedialog.askopenfilename(
            title="Chọn file audio",
            filetypes=[
                ("Audio files", "*.mp3 *.wav *.m4a *.flac *.aac *.mp4"),
                ("All files", "*.*")
            ]
        )
        if filename:
            self.audio_path.set(filename)
            self.log(f"Đã chọn audio: {filename}\n", "INFO")

    def browse_lyrics(self):
        """Browse for lyrics file"""
        filename = filedialog.askopenfilename(
            title="Chọn file lyrics",
            filetypes=[
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ]
        )
        if filename:
            self.lyrics_path.set(filename)
            self.log(f"Đã chọn file lyrics: {filename}\n", "INFO")
    
    def browse_output(self):
        """Browse for output directory"""
        directory = filedialog.askdirectory(title="Chọn thư mục output")
        if directory:
            self.output_path.set(directory)
            self.log(f"Thư mục output: {directory}\n", "INFO")
    
    def browse_config(self):
        """Browse for config file"""
        filename = filedialog.askopenfilename(
            title="Chọn file config",
            filetypes=[
                ("YAML files", "*.yaml *.yml"),
                ("All files", "*.*")
            ]
        )
        if filename:
            self.config_path.set(filename)
    
    def log(self, message, level="INFO"):
        """Add log message to queue"""
        self.log_queue.put((message, level))
    
    def check_log_queue(self):
        """Check and display log messages from queue"""
        try:
            while True:
                message, level = self.log_queue.get_nowait()
                self.log_text.insert(tk.END, message, level)
                self.log_text.see(tk.END)
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.check_log_queue)
    
    def validate_inputs(self):
        """Validate user inputs based on mode"""
        mode = self.mode_var.get()
        
        if mode == "whisperx_audio":
            # Chỉ cần audio + config
            if not self.audio_path.get():
                messagebox.showerror("Lỗi", "Vui lòng chọn file audio (WhisperX)!")
                return False
            audio_path = Path(self.audio_path.get())
            if not audio_path.exists():
                messagebox.showerror("Lỗi", f"File audio không tồn tại:\n{self.audio_path.get()}")
                return False
        else:
            # Video modes (normal/pipeline)
            if not self.video_path.get():
                messagebox.showerror("Lỗi", "Vui lòng chọn file video!")
                return False
            video_path = Path(self.video_path.get())
            if not video_path.exists():
                messagebox.showerror("Lỗi", f"File video không tồn tại:\n{self.video_path.get()}")
                return False
            if self.use_lyrics_var.get() and self.lyrics_path.get():
                lyrics_path = Path(self.lyrics_path.get())
                if not lyrics_path.exists():
                    messagebox.showerror("Lỗi", f"File lyrics không tồn tại:\n{self.lyrics_path.get()}")
                    return False
        
        # Config file
        config_path = Path(self.config_path.get())
        if not config_path.exists():
            messagebox.showerror("Lỗi", f"File config không tồn tại:\n{self.config_path.get()}")
            return False
        
        return True

    def start_processing(self):
        """Start video processing in a separate thread"""
        if self.is_processing:
            messagebox.showwarning("Cảnh báo", "Đang xử lý video, vui lòng đợi!")
            return
        
        if not self.validate_inputs():
            return
        
        # Disable button and start processing
        self.run_button.config(state="disabled", text="Đang xử lý...")
        self.is_processing = True
        self.progress_bar.start(10)
        self.progress_var.set("Đang xử lý video...")
        self.log_text.delete(1.0, tk.END)
        self.log("Bắt đầu xử lý video...\n", "INFO")
        
        # Start processing in separate thread
        self.process_thread = threading.Thread(target=self.process_video, daemon=True)
        self.process_thread.start()
    
    def process_video(self):
        """Process video (runs in separate thread)"""
        try:
            # Chuẩn bị output
            output_dir = Path(self.output_path.get())
            output_dir.mkdir(parents=True, exist_ok=True)

            # Load config
            self.log(f"Đang tải config từ: {self.config_path.get()}\n", "INFO")
            config = load_config(self.config_path.get())

            # Chọn chế độ xử lý
            mode = self.mode_var.get()
            format_type = self.format_var.get()

            if mode == "whisperx_audio":
                audio_path = Path(self.audio_path.get())
                output_name = audio_path.stem
                output_path = output_dir / f"{output_name}.ass"
                self.log(f"Audio: {audio_path.name}\n", "INFO")
                self.log(f"Output: {output_path}\n", "INFO")
                self.log(f"Ngôn ngữ WhisperX: {self.whisper_lang_var.get()}\n", "INFO")
                self.log(f"GPU: {self.gpu_var.get()}\n", "INFO")

                # Cập nhật config WhisperX
                whisper_cfg = config.get("whisperx", {}) or {}
                whisper_cfg["language"] = self.whisper_lang_var.get()
                whisper_cfg["device"] = "auto" if self.gpu_var.get() else "cpu"
                whisper_cfg["diarization"] = self.whisperx_diarization_var.get()
                whisper_cfg["batch_size"] = whisper_cfg.get("batch_size", 16)
                config["whisperx"] = whisper_cfg

                # Chạy WhisperX
                engine = WhisperXEngine(config)
                json_converter = JSONToASSConverter(config)
                raw_json_path = output_dir / f"{output_name}_whisperx_raw.json"
                self.progress_var.set("WhisperX: đang nhận diện...")
                self.log("\nĐang chạy WhisperX (audio -> JSON)...\n", "INFO")
                raw_json = engine.transcribe_to_json(str(audio_path), str(raw_json_path))
                self.log(f"[OK] WhisperX hoàn thành: {raw_json}\n", "SUCCESS")

                # Convert JSON -> ASS
                self.progress_var.set("Đang convert JSON sang ASS...")
                json_converter.convert(str(raw_json), str(output_path))
                self.log(f"[OK] Đã tạo file ASS: {output_path}\n", "SUCCESS")
                self.progress_var.set("Hoàn thành!")
                self.root.after(0, lambda: messagebox.showinfo(
                    "Thành công",
                    f"Đã tạo file phụ đề thành công!\n\nOutput: {output_path}"
                ))
                return

            # Video paths (cho normal/pipeline)
            video_path = Path(self.video_path.get())
            output_name = video_path.stem
            if format_type == "ass":
                output_path = output_dir / f"{output_name}.ass"
            elif format_type == "lrc":
                output_path = output_dir / f"{output_name}.lrc"
            else:  # both
                output_path = output_dir / output_name

            # Override config with GUI settings
            config["ocr"]["lang"] = self.lang_var.get()
            config["ocr"]["use_gpu"] = self.gpu_var.get()

            # Check processing mode
            mode = self.mode_var.get()
            pipeline_step = self.pipeline_step_var.get()
            
            if mode == "pipeline":
                # Pipeline Mode
                self.log("=" * 60 + "\n", "INFO")
                self.log("CHẾ ĐỘ PIPELINE\n", "INFO")
                self.log("=" * 60 + "\n", "INFO")
                
                # Đảm bảo dùng PaddleOCR
                config["ocr"]["engine"] = "paddleocr"
                
                # Initialize components
                self.log("Khởi tạo các component...\n", "INFO")
                video_processor = VideoProcessor(config)
                ocr_engine = OCREngine(config)
                text_region_detector = TextRegionDetector(config)
                
                # Process video với FPS thấp cho pipeline
                self.progress_var.set("Đang xử lý video (extract frames với FPS thấp)...")
                self.log(f"\nĐang xử lý video: {video_path.name}\n", "INFO")
                frames_data = video_processor.process_video(str(video_path), target_fps=2.5)
                
                # Detect text region
                self.progress_var.set("Đang phát hiện vùng chữ...")
                self.log("\nĐang phát hiện vùng chữ...\n", "INFO")
                text_region = text_region_detector.detect(
                    frames_data.get("frames", []),
                    ocr_engine=ocr_engine
                )
                
                if text_region:
                    self.log(f"Vùng chữ đã phát hiện: x={text_region['x']}, y={text_region['y']}, "
                            f"width={text_region['width']}, height={text_region['height']}\n", "SUCCESS")
                    frames_data["frames"] = video_processor.apply_text_region_crop(
                        frames_data["frames"], text_region
                    )
                else:
                    self.log("Không phát hiện được vùng chữ, xử lý toàn bộ frame\n", "WARNING")
                
                # Bước 1: PaddleOCR tạo raw_log.json
                self.progress_var.set("Bước 1: PaddleOCR đang quét video...")
                self.log("\n" + "=" * 60 + "\n", "INFO")
                self.log("BƯỚC 1: PaddleOCR tạo raw_log.json\n", "INFO")
                self.log("=" * 60 + "\n", "INFO")
                
                raw_log_path = output_dir / f"{output_name}_raw_log.json"
                # Bật color tracking để có word-level timing
                raw_log_path = ocr_engine.process_frames_pipeline_mode(
                    frames_data, 
                    str(raw_log_path),
                    use_color_tracking=True
                )
                self.log(f"[OK] Bước 1 hoàn thành: {raw_log_path}\n", "SUCCESS")
                
                if pipeline_step == "step1":
                    # Chỉ tạo raw_log.json
                    self.log(f"\n{'='*60}\n", "INFO")
                    self.log("[OK] Đã tạo raw_log.json!\n", "SUCCESS")
                    self.log(f"{'='*60}\n", "INFO")
                    self.progress_var.set("Hoàn thành!")
                    
                    self.root.after(0, lambda: messagebox.showinfo(
                        "Thành công",
                        f"Đã tạo file raw_log.json!\n\n"
                        f"File: {raw_log_path}\n\n"
                        f"Bạn có thể:\n"
                        f"1. Copy nội dung file JSON này\n"
                        f"2. Dán vào Gemini web interface\n"
                        f"3. Yêu cầu Gemini sửa lỗi chính tả và gộp dòng\n"
                        f"4. Lưu kết quả và dùng script json_to_ass_standalone.py để convert sang .ass"
                    ))
                    return
                
                # Bước 2: Gemini xử lý raw_log.json
                self.progress_var.set("Bước 2: Gemini đang xử lý...")
                self.log("\n" + "=" * 60 + "\n", "INFO")
                self.log("BƯỚC 2: Gemini sửa lỗi chính tả và gộp dòng\n", "INFO")
                self.log("=" * 60 + "\n", "INFO")
                
                try:
                    gemini_processor = GeminiPostProcessor(config)
                    cleaned_json_path = gemini_processor.process_raw_log(str(raw_log_path))
                    self.log(f"[OK] Bước 2 hoàn thành: {cleaned_json_path}\n", "SUCCESS")
                except Exception as e:
                    error_msg = f"Lỗi khi xử lý bằng Gemini: {str(e)}\n"
                    self.log(error_msg, "ERROR")
                    self.log("Có thể do thiếu Gemini API key hoặc quota đã hết.\n", "WARNING")
                    self.log("Bạn có thể dùng file raw_log.json với Gemini web thủ công.\n", "INFO")
                    raise
                
                # Bước 3: Convert JSON sang ASS
                self.progress_var.set("Bước 3: Đang convert JSON sang ASS...")
                self.log("\n" + "=" * 60 + "\n", "INFO")
                self.log("BƯỚC 3: Convert JSON sang file ASS\n", "INFO")
                self.log("=" * 60 + "\n", "INFO")
                
                json_converter = JSONToASSConverter(config)
                ass_path = str(output_path) if format_type == "ass" else str(output_path) + ".ass"
                json_converter.convert(cleaned_json_path, ass_path)
                self.log(f"[OK] Bước 3 hoàn thành: {ass_path}\n", "SUCCESS")
                
                self.log(f"\n{'='*60}\n", "INFO")
                self.log("[OK] Hoàn thành pipeline!\n", "SUCCESS")
                self.log(f"{'='*60}\n", "INFO")
                self.progress_var.set("Hoàn thành!")
                
                # Show success message
                self.root.after(0, lambda: messagebox.showinfo(
                    "Thành công",
                    f"Đã tạo file phụ đề thành công!\n\nOutput: {ass_path}"
                ))
                
            else:
                # Normal Mode (code cũ)
                if self.use_lyrics_var.get() and self.lyrics_path.get():
                    config["lyrics_correction"] = config.get("lyrics_correction", {})
                    config["lyrics_correction"]["lyrics_file"] = self.lyrics_path.get()
                    config["lyrics_correction"]["enabled"] = True
                    self.log(f"Sử dụng file lyrics để sửa lỗi: {self.lyrics_path.get()}\n", "INFO")
                
                self.log(f"Video: {video_path.name}\n", "INFO")
                self.log(f"Output: {output_path}\n", "INFO")
                self.log(f"Ngôn ngữ: {config['ocr']['lang']}\n", "INFO")
                self.log(f"GPU: {config['ocr']['use_gpu']}\n", "INFO")
                self.log("-" * 50 + "\n", "INFO")
                
                # Initialize components
                self.log("Khởi tạo các component...\n", "INFO")
                video_processor = VideoProcessor(config)
                ocr_engine = OCREngine(config)
                text_region_detector = TextRegionDetector(config)
                color_tracker = ColorTracker(config)
                timestamp_detector = TimestampDetector(config)
                ass_generator = ASSGenerator(config)
                
                # Initialize LyricsCorrector if enabled
                lyrics_corrector = None
                lyrics_config = config.get("lyrics_correction", {})
                if lyrics_config.get("enabled", False):
                    lyrics_file = lyrics_config.get("lyrics_file")
                    if lyrics_file:
                        self.log(f"Đang tải file lyrics: {lyrics_file}\n", "INFO")
                        lyrics_corrector = LyricsCorrector(lyrics_file)
                        self.log("[OK] LyricsCorrector đã được khởi tạo\n", "SUCCESS")
                
                # Process video
                self.progress_var.set("Đang xử lý video (extract frames)...")
                self.log(f"\nĐang xử lý video: {video_path.name}\n", "INFO")
                frames_data = video_processor.process_video(str(video_path))
                
                # Detect text region
                self.progress_var.set("Đang phát hiện vùng chữ...")
                self.log("\nĐang phát hiện vùng chữ...\n", "INFO")
                text_region = text_region_detector.detect(
                    frames_data.get("frames", []),
                    ocr_engine=ocr_engine
                )
                
                if text_region:
                    self.log(f"Vùng chữ đã phát hiện: x={text_region['x']}, y={text_region['y']}, "
                            f"width={text_region['width']}, height={text_region['height']}\n", "SUCCESS")
                    frames_data["frames"] = video_processor.apply_text_region_crop(
                        frames_data["frames"], text_region
                    )
                else:
                    self.log("Không phát hiện được vùng chữ, xử lý toàn bộ frame\n", "WARNING")
                
                # OCR frames
                self.progress_var.set("Đang nhận diện text (OCR)...")
                self.log("\nĐang nhận diện text...\n", "INFO")
                ocr_results = ocr_engine.process_frames(frames_data)
                
                # Correct lyrics if enabled
                if lyrics_corrector:
                    self.progress_var.set("Đang sửa lỗi chính tả...")
                    self.log("\nĐang sửa lỗi chính tả dựa trên file lyrics...\n", "INFO")
                    similarity_threshold = lyrics_config.get("similarity_threshold", 0.7)
                    for i, ocr_result in enumerate(ocr_results):
                        original_text = ocr_result.get("text", "")
                        if original_text:
                            corrected_text = lyrics_corrector.correct_with_context(
                                original_text,
                                context_window=lyrics_config.get("context_window", 5)
                            )
                            if corrected_text != original_text:
                                self.log(f"Frame {i}: '{original_text}' -> '{corrected_text}'\n", "INFO")
                            ocr_result["text"] = corrected_text
                    self.log("[OK] Đã hoàn thành sửa lỗi chính tả\n", "SUCCESS")
                
                # Track colors
                self.progress_var.set("Đang theo dõi thay đổi màu chữ...")
                self.log("\nĐang theo dõi thay đổi màu chữ (HSV color space)...\n", "INFO")
                color_timeline = color_tracker.track_colors(frames_data, ocr_results)
                
                # Detect color transitions
                if config.get("timestamp", {}).get("use_color_transitions", True):
                    self.log("Đang phát hiện sự thay đổi màu liên tục...\n", "INFO")
                    transitions = color_tracker.detect_color_transitions(color_timeline)
                    self.log(f"Phát hiện {len(transitions)} lần thay đổi màu\n", "INFO")
                
                # Detect timestamps
                self.progress_var.set("Đang xác định timestamp...")
                self.log("\nĐang xác định timestamp dựa trên color transitions...\n", "INFO")
                fps = frames_data.get("fps") or frames_data.get("actual_processing_fps")
                char_timestamps = timestamp_detector.detect_timestamps(
                    ocr_results, color_timeline, fps=fps
                )
                
                # Generate output files
                self.progress_var.set("Đang tạo file output...")
                
                if format_type in ["ass", "both"]:
                    ass_path = str(output_path) if format_type == "ass" else str(output_path) + ".ass"
                    self.log("\nĐang tạo file ASS...\n", "INFO")
                    ass_generator.generate(
                        char_timestamps,
                        ass_path,
                        video_duration=frames_data.get("duration", 0)
                    )
                    self.log(f"[OK] File ASS đã được lưu tại: {ass_path}\n", "SUCCESS")
                
                if format_type in ["lrc", "both"]:
                    from src.lrc_generator import LRCGenerator
                    lrc_generator = LRCGenerator(config)
                    lrc_path = str(output_path) if format_type == "lrc" else str(output_path) + ".lrc"
                    self.log("\nĐang tạo file LRC...\n", "INFO")
                    lrc_generator.generate(
                        char_timestamps,
                        lrc_path,
                        video_duration=frames_data.get("duration", 0)
                    )
                    self.log(f"[OK] File LRC đã được lưu tại: {lrc_path}\n", "SUCCESS")
                
                self.log(f"\n{'='*50}\n", "INFO")
                self.log("[OK] Hoàn thành xử lý video!\n", "SUCCESS")
                self.log(f"{'='*50}\n", "INFO")
                self.progress_var.set("Hoàn thành!")
                
                # Show success message
                self.root.after(0, lambda: messagebox.showinfo(
                    "Thành công",
                    f"Đã tạo file phụ đề thành công!\n\nOutput: {output_path}"
                ))
            
        except Exception as e:
            error_msg = f"Lỗi xử lý video: {str(e)}\n"
            self.log(error_msg, "ERROR")
            import traceback
            traceback_str = traceback.format_exc()
            self.log(traceback_str + "\n", "ERROR")
            # Tránh lỗi free variable trong lambda: bind message vào default arg
            self.root.after(0, lambda msg=error_msg: messagebox.showerror("Lỗi", msg))
        
        finally:
            # Re-enable button
            self.root.after(0, self.processing_complete)
    
    def processing_complete(self):
        """Called when processing is complete"""
        self.is_processing = False
        self.progress_bar.stop()
        self.run_button.config(state="normal", text="Bắt Đầu Xử Lý")
        self.progress_var.set("Sẵn sàng")


def main():
    root = tk.Tk()
    
    # Set style
    style = ttk.Style()
    style.theme_use('clam')  # Use a modern theme
    
    app = KaraSubGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
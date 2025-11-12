"""
Utility functions
"""

import logging
import yaml
from pathlib import Path
from typing import Dict, Any


def setup_logging(verbose: bool = False):
    """Setup logging configuration"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )


def load_config(config_path: str) -> Dict[str, Any]:
    """Load configuration from YAML file"""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    
    return config


def rgb_to_bgr(rgb: tuple) -> tuple:
    """Convert RGB to BGR"""
    return (rgb[2], rgb[1], rgb[0])


def rgb_to_ass_color(rgb: tuple) -> str:
    """Convert RGB tuple to ASS color format (&HBBGGRR&)"""
    b, g, r = rgb_to_bgr(rgb)
    return f"&H{b:02X}{g:02X}{r:02X}"


def frames_to_timestamp(frame: int, fps: float) -> str:
    """Convert frame number to SRT timestamp format (HH:MM:SS,mmm)"""
    total_seconds = frame / fps
    hours = int(total_seconds // 3600)
    minutes = int((total_seconds % 3600) // 60)
    seconds = int(total_seconds % 60)
    milliseconds = int((total_seconds % 1) * 1000)
    
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}"


def timestamp_to_seconds(timestamp: str) -> float:
    """Convert ASS timestamp (H:MM:SS.cc) to seconds"""
    parts = timestamp.split(":")
    hours = int(parts[0])
    minutes = int(parts[1])
    seconds_parts = parts[2].split(".")
    seconds = int(seconds_parts[0])
    centiseconds = int(seconds_parts[1]) if len(seconds_parts) > 1 else 0
    
    return hours * 3600 + minutes * 60 + seconds + centiseconds / 100.0


def seconds_to_ass_timestamp(seconds: float) -> str:
    """Convert seconds to ASS timestamp format (H:MM:SS.cc)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centiseconds = int((seconds % 1) * 100)
    
    return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"


def seconds_to_lrc_timestamp(seconds: float) -> str:
    """Convert seconds to LRC timestamp format (mm:ss.xx)"""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    centiseconds = int((seconds % 1) * 100)
    
    return f"{minutes:02d}:{secs:02d}.{centiseconds:02d}"


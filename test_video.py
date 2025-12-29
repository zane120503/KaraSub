"""Test script để kiểm tra video processing"""
import sys
import traceback
from src.video_processor import VideoProcessor
from src.utils import load_config

try:
    print("Loading config...")
    config = load_config('config.yaml')
    
    print("Initializing VideoProcessor...")
    vp = VideoProcessor(config)
    
    print("Processing video...")
    video_path = 'video test/karaoke bong hoa dep nhat.mp4'
    data = vp.process_video(video_path)
    
    print(f"✅ Success! Extracted {len(data['frames'])} frames")
    print(f"FPS: {data.get('fps')}")
    print(f"Duration: {data.get('duration')}s")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    print("\n" + "="*50)
    print("Traceback:")
    print("="*50)
    traceback.print_exc()
    sys.exit(1)


"""
Script debug color tracking để kiểm tra xem màu có được phát hiện đúng không
"""

import cv2
import numpy as np
import sys
from pathlib import Path

# Import từ project
sys.path.insert(0, str(Path(__file__).parent))
from src.color_tracker import ColorTracker
from src.utils import load_config


def debug_color_tracking(video_path, frame_num=100, x=None, y=None):
    """
    Debug color tracking trên một frame cụ thể
    """
    print("🔍 Debug Color Tracking")
    print("=" * 60)
    
    # Load config
    config = load_config("config.yaml")
    color_config = config.get("color_tracking", {})
    
    print(f"\n📋 Config hiện tại:")
    print(f"   default_color: {color_config.get('default_color', [255, 255, 255])}")
    print(f"   highlight_color: {color_config.get('highlight_color', [0, 255, 255])}")
    print(f"   use_hsv: {color_config.get('use_hsv', True)}")
    print(f"   hue_threshold: {color_config.get('hue_threshold', 15)}")
    print(f"   saturation_threshold: {color_config.get('saturation_threshold', 50)}")
    print(f"   value_threshold: {color_config.get('value_threshold', 100)}")
    
    # Khởi tạo ColorTracker
    color_tracker = ColorTracker(config)
    
    # Đọc frame từ video
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"❌ Không thể mở video: {video_path}")
        return
    
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
    ret, frame = cap.read()
    
    if not ret:
        print(f"❌ Không đọc được frame {frame_num}")
        cap.release()
        return
    
    cap.release()
    
    # Chuyển sang HSV và RGB
    frame_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    h, w = frame.shape[:2]
    
    # Tự động chọn vị trí nếu không chỉ định
    if x is None or y is None:
        y = int(h * 0.85)  # Bottom 15%
        x = int(w / 2)     # Giữa
    
    x = max(0, min(x, w - 1))
    y = max(0, min(y, h - 1))
    
    # Lấy màu tại điểm đó
    color_hsv = frame_hsv[y, x]
    color_rgb = frame_rgb[y, x]
    
    print(f"\n📍 Frame {frame_num}, vị trí ({x}, {y}):")
    print(f"   RGB: [{color_rgb[0]}, {color_rgb[1]}, {color_rgb[2]}]")
    print(f"   HSV: [{color_hsv[0]}, {color_hsv[1]}, {color_hsv[2]}]")
    
    # Kiểm tra xem có phải highlight không
    is_highlight = color_tracker._is_highlight_color(
        color_hsv.astype(np.uint8),
        color_rgb.astype(np.uint8)
    )
    
    print(f"\n🔍 Phân tích chi tiết:")
    
    if color_tracker.use_hsv:
        highlight_hsv = color_tracker.highlight_color_hsv
        h, s, v = color_hsv
        h_h, s_h, v_h = highlight_hsv
        
        # Tính độ lệch Hue
        hue_diff = min(abs(h - h_h), 180 - abs(h - h_h))
        
        print(f"   Highlight HSV: [{h_h}, {s_h}, {v_h}]")
        print(f"   Current HSV: [{h}, {s}, {v}]")
        print(f"   Hue difference: {hue_diff} (threshold: {color_tracker.hue_threshold})")
        print(f"   Saturation: {s} >= {color_tracker.saturation_threshold * 0.7}? {s >= color_tracker.saturation_threshold * 0.7}")
        print(f"   Value: {v} >= {color_tracker.value_threshold * 0.8}? {v >= color_tracker.value_threshold * 0.8}")
        
        # Kiểm tra từng điều kiện
        hue_ok = hue_diff <= color_tracker.hue_threshold
        s_ok = s >= color_tracker.saturation_threshold * 0.7
        v_ok = v >= color_tracker.value_threshold * 0.8
        
        print(f"\n   Điều kiện HSV:")
        print(f"     Hue OK: {hue_ok} (diff={hue_diff}, threshold={color_tracker.hue_threshold})")
        print(f"     Saturation OK: {s_ok} (s={s}, threshold={color_tracker.saturation_threshold * 0.7:.1f})")
        print(f"     Value OK: {v_ok} (v={v}, threshold={color_tracker.value_threshold * 0.8:.1f})")
    else:
        highlight_rgb = color_tracker.highlight_color_rgb
        color_diff = np.linalg.norm(color_rgb - highlight_rgb)
        
        print(f"   Highlight RGB: {highlight_rgb}")
        print(f"   Current RGB: {color_rgb}")
        print(f"   Color difference: {color_diff:.1f} (threshold: {color_tracker.color_threshold})")
    
    print(f"\n{'='*60}")
    if is_highlight:
        print(f"✅ Kết quả: Màu này ĐƯỢC phát hiện là highlight")
    else:
        print(f"❌ Kết quả: Màu này KHÔNG được phát hiện là highlight")
        print(f"\n💡 Gợi ý:")
        print(f"   1. Kiểm tra màu highlight trong config có đúng không")
        print(f"   2. Thử điều chỉnh threshold trong config.yaml:")
        print(f"      - Tăng hue_threshold (từ {color_tracker.hue_threshold} lên {color_tracker.hue_threshold + 10})")
        print(f"      - Giảm saturation_threshold (từ {color_tracker.saturation_threshold} xuống {int(color_tracker.saturation_threshold * 0.6)})")
        print(f"      - Giảm value_threshold (từ {color_tracker.value_threshold} xuống {int(color_tracker.value_threshold * 0.7)})")
        print(f"   3. Hoặc đổi highlight_color thành: [{color_rgb[0]}, {color_rgb[1]}, {color_rgb[2]}]")
    print(f"{'='*60}")


def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python debug_color_tracking.py <video_path> [frame_num] [x] [y]")
        print("\nExample:")
        print("  python debug_color_tracking.py video.mp4 100")
        print("  python debug_color_tracking.py video.mp4 100 640 400")
        sys.exit(1)
    
    video_path = Path(sys.argv[1])
    frame_num = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    x = int(sys.argv[3]) if len(sys.argv) > 3 else None
    y = int(sys.argv[4]) if len(sys.argv) > 4 else None
    
    if not video_path.exists():
        print(f"❌ File không tồn tại: {video_path}")
        sys.exit(1)
    
    debug_color_tracking(video_path, frame_num, x, y)


if __name__ == "__main__":
    main()


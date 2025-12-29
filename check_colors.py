"""
Script để xác định màu highlight trong video karaoke
Giúp config đúng màu highlight trong config.yaml
"""

import cv2
import numpy as np
import sys
from pathlib import Path

def get_highlight_color_from_video(video_path, frame_num=100, x=None, y=None):
    """
    Lấy màu highlight từ một frame cụ thể trong video
    
    Args:
        video_path: Đường dẫn video
        frame_num: Số frame cần xem (mặc định: 100)
        x, y: Tọa độ pixel cụ thể (None = tự động chọn giữa màn hình, dưới cùng)
    """
    cap = cv2.VideoCapture(str(video_path))
    
    if not cap.isOpened():
        print(f"❌ Không thể mở video: {video_path}")
        return None
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    print(f"📹 Video: {video_path}")
    print(f"   Tổng số frame: {total_frames}")
    print(f"   FPS: {fps:.2f}")
    print(f"   Đang xem frame: {frame_num}")
    
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
    ret, frame = cap.read()
    
    if not ret:
        print(f"❌ Không đọc được frame {frame_num}")
        cap.release()
        return None
    
    # Chuyển BGR sang RGB
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    frame_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    
    h, w = frame.shape[:2]
    
    # Tự động chọn vị trí nếu không chỉ định
    if x is None or y is None:
        # Vùng chữ karaoke thường ở dưới cùng (bottom 30%)
        y = int(h * 0.85)
        x = int(w / 2)
    
    # Đảm bảo tọa độ hợp lệ
    x = max(0, min(x, w - 1))
    y = max(0, min(y, h - 1))
    
    # Lấy màu tại điểm đó
    color_rgb = frame_rgb[y, x]
    color_hsv = frame_hsv[y, x]
    
    print(f"\n📍 Vị trí: ({x}, {y})")
    print(f"   RGB: [{color_rgb[0]}, {color_rgb[1]}, {color_rgb[2]}]")
    print(f"   HSV: [{color_hsv[0]}, {color_hsv[1]}, {color_hsv[2]}]")
    
    # Kiểm tra xem có phải màu sáng (có thể là highlight) không
    brightness = np.mean(color_rgb)
    saturation = color_hsv[1]
    
    print(f"\n📊 Phân tích:")
    print(f"   Độ sáng (brightness): {brightness:.1f} / 255")
    print(f"   Độ bão hòa (saturation): {saturation} / 255")
    
    if brightness > 200 and saturation > 50:
        print(f"   ✅ Có thể là màu highlight (sáng và bão hòa)")
    elif brightness > 150:
        print(f"   ⚠️  Có thể là màu highlight (hơi sáng)")
    else:
        print(f"   ❌ Có thể KHÔNG phải màu highlight (quá tối)")
    
    print(f"\n💡 Cấu hình cho config.yaml:")
    print(f"   color_tracking:")
    print(f"     highlight_color: [{color_rgb[0]}, {color_rgb[1]}, {color_rgb[2]}]  # RGB")
    print(f"     # Điều chỉnh threshold nếu cần:")
    print(f"     hue_threshold: 25")
    print(f"     saturation_threshold: 30")
    print(f"     value_threshold: 80")
    
    # Lấy nhiều điểm xung quanh để xem màu có đồng nhất không
    print(f"\n🔍 Kiểm tra màu xung quanh (5x5 pixels):")
    colors_around = []
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            ny = y + dy
            nx = x + dx
            if 0 <= ny < h and 0 <= nx < w:
                c = frame_rgb[ny, nx]
                colors_around.append(c)
    
    if colors_around:
        avg_color = np.mean(colors_around, axis=0)
        std_color = np.std(colors_around, axis=0)
        print(f"   Trung bình RGB: [{avg_color[0]:.0f}, {avg_color[1]:.0f}, {avg_color[2]:.0f}]")
        print(f"   Độ lệch chuẩn: [{std_color[0]:.1f}, {std_color[1]:.1f}, {std_color[2]:.1f}]")
        
        if np.max(std_color) < 20:
            print(f"   ✅ Màu đồng nhất (tốt cho tracking)")
        else:
            print(f"   ⚠️  Màu không đồng nhất (có thể cần điều chỉnh threshold)")
    
    cap.release()
    return color_rgb.tolist()


def interactive_color_picker(video_path):
    """
    Chế độ tương tác: click vào frame để xem màu tại điểm đó
    """
    cap = cv2.VideoCapture(str(video_path))
    
    if not cap.isOpened():
        print(f"❌ Không thể mở video: {video_path}")
        return
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    current_frame = min(100, total_frames // 2)
    
    cap.set(cv2.CAP_PROP_POS_FRAMES, current_frame)
    ret, frame = cap.read()
    
    if not ret:
        print("❌ Không đọc được frame")
        cap.release()
        return
    
    frame_display = frame.copy()
    
    def mouse_callback(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            color_rgb = frame_rgb[y, x]
            
            print(f"\n📍 Click tại ({x}, {y}):")
            print(f"   RGB: [{color_rgb[0]}, {color_rgb[1]}, {color_rgb[2]}]")
            print(f"   → highlight_color: [{color_rgb[0]}, {color_rgb[1]}, {color_rgb[2]}]")
            
            # Vẽ điểm đã click
            cv2.circle(frame_display, (x, y), 5, (0, 255, 0), -1)
            cv2.imshow("Video - Click để chọn màu highlight", frame_display)
    
    cv2.namedWindow("Video - Click để chọn màu highlight")
    cv2.setMouseCallback("Video - Click để chọn màu highlight", mouse_callback)
    
    print("\n🖱️  Chế độ tương tác:")
    print("   - Click vào vùng chữ được highlight (màu sáng) để xem màu RGB")
    print("   - Nhấn 'q' để thoát")
    print("   - Nhấn 'n' để frame tiếp theo")
    print("   - Nhấn 'p' để frame trước")
    
    while True:
        cv2.imshow("Video - Click để chọn màu highlight", frame_display)
        key = cv2.waitKey(0) & 0xFF
        
        if key == ord('q'):
            break
        elif key == ord('n'):
            current_frame = min(current_frame + 10, total_frames - 1)
            cap.set(cv2.CAP_PROP_POS_FRAMES, current_frame)
            ret, frame = cap.read()
            if ret:
                frame_display = frame.copy()
                print(f"Frame {current_frame}")
        elif key == ord('p'):
            current_frame = max(current_frame - 10, 0)
            cap.set(cv2.CAP_PROP_POS_FRAMES, current_frame)
            ret, frame = cap.read()
            if ret:
                frame_display = frame.copy()
                print(f"Frame {current_frame}")
    
    cv2.destroyAllWindows()
    cap.release()


def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python check_colors.py <video_path> [frame_num] [x] [y]")
        print("  python check_colors.py <video_path> --interactive")
        print("\nExamples:")
        print("  python check_colors.py video.mp4")
        print("  python check_colors.py video.mp4 200")
        print("  python check_colors.py video.mp4 100 640 400")
        print("  python check_colors.py video.mp4 --interactive")
        sys.exit(1)
    
    video_path = Path(sys.argv[1])
    
    if not video_path.exists():
        print(f"❌ File không tồn tại: {video_path}")
        sys.exit(1)
    
    if len(sys.argv) > 2 and sys.argv[2] == "--interactive":
        interactive_color_picker(video_path)
    else:
        frame_num = int(sys.argv[2]) if len(sys.argv) > 2 else 100
        x = int(sys.argv[3]) if len(sys.argv) > 3 else None
        y = int(sys.argv[4]) if len(sys.argv) > 4 else None
        get_highlight_color_from_video(video_path, frame_num, x, y)


if __name__ == "__main__":
    main()


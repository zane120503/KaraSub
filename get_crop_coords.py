"""
Script để tự động detect và hiển thị tọa độ crop từ ảnh
Sử dụng: python get_crop_coords.py <image_path>
"""

import cv2
import numpy as np
import sys
from pathlib import Path

def detect_text_region(image_path):
    """Tự động detect vùng text trong ảnh"""
    img = cv2.imread(str(image_path))
    if img is None:
        print(f"Error: Cannot read image: {image_path}")
        return None
    
    h, w = img.shape[:2]
    
    # Chuyển sang grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Tìm edges
    edges = cv2.Canny(gray, 50, 150)
    
    # Tìm contours
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # Tìm bounding box bao quanh tất cả contours lớn
    all_x = []
    all_y = []
    
    for contour in contours:
        area = cv2.contourArea(contour)
        if area > 100:  # Bỏ qua noise nhỏ
            x, y, w_contour, h_contour = cv2.boundingRect(contour)
            all_x.extend([x, x + w_contour])
            all_y.extend([y, y + h_contour])
    
    if not all_x or not all_y:
        # Fallback: lấy phần dưới 35% của ảnh
        print("Không detect được text, sử dụng phần dưới 35% của ảnh")
        return {
            "x": 0,
            "y": int(h * 0.65),
            "width": w,
            "height": int(h * 0.35)
        }
    
    x_min = max(0, min(all_x) - 20)
    x_max = min(w, max(all_x) + 20)
    y_min = max(0, min(all_y) - 20)
    y_max = min(h, max(all_y) + 20)
    
    return {
        "x": x_min,
        "y": y_min,
        "width": x_max - x_min,
        "height": y_max - y_min
    }

def analyze_bottom_region(image_path, percent=35):
    """Phân tích phần dưới của ảnh (thường là vùng text karaoke)"""
    img = cv2.imread(str(image_path))
    if img is None:
        return None
    
    h, w = img.shape[:2]
    
    # Lấy phần dưới
    y_start = int(h * (1 - percent / 100.0))
    bottom_region = img[y_start:h, :]
    
    # Chuyển sang grayscale
    gray = cv2.cvtColor(bottom_region, cv2.COLOR_BGR2GRAY)
    
    # Tìm vùng có nhiều text (dựa trên edge density)
    edges = cv2.Canny(gray, 50, 150)
    
    # Tính edge density theo chiều ngang
    edge_density_y = np.sum(edges, axis=1)
    
    # Tìm vùng có edge density cao
    threshold = np.max(edge_density_y) * 0.3
    y_indices = np.where(edge_density_y > threshold)[0]
    
    if len(y_indices) > 0:
        y_local_min = y_indices[0]
        y_local_max = y_indices[-1]
        
        # Chuyển về tọa độ gốc
        y_global_min = y_start + y_local_min
        y_global_max = y_start + y_local_max
        
        return {
            "x": 0,
            "y": max(0, y_global_min - 20),
            "width": w,
            "height": min(h - max(0, y_global_min - 20), y_global_max - y_global_min + 40)
        }
    
    # Fallback: toàn bộ phần dưới
    return {
        "x": 0,
        "y": y_start,
        "width": w,
        "height": int(h * percent / 100.0)
    }

def main():
    if len(sys.argv) < 2:
        print("Usage: python get_crop_coords.py <image_path>")
        print("\nScript này sẽ tự động detect vùng text và hiển thị tọa độ crop")
        sys.exit(1)
    
    image_path = Path(sys.argv[1])
    if not image_path.exists():
        print(f"Error: Image not found: {image_path}")
        sys.exit(1)
    
    print(f"Đang phân tích ảnh: {image_path}")
    print("-" * 50)
    
    # Phương pháp 1: Phân tích phần dưới (phù hợp cho karaoke)
    region = analyze_bottom_region(image_path, percent=35)
    
    if region:
        print("\nVùng crop được đề xuất (phần dưới 35%):")
        print(f"  x: {region['x']}")
        print(f"  y: {region['y']}")
        print(f"  width: {region['width']}")
        print(f"  height: {region['height']}")
        print("\nCấu hình cho config.yaml:")
        print(f"  text_region_method: \"fixed\"")
        print(f"  crop_region: [{region['x']}, {region['y']}, {region['width']}, {region['height']}]")
        print("-" * 50)
        
        # Lưu vào file để dễ copy
        output_file = image_path.parent / f"{image_path.stem}_crop_coords.txt"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("# Crop Region Coordinates\n")
            f.write(f"# Generated from: {image_path.name}\n\n")
            f.write(f"text_region_method: \"fixed\"\n")
            f.write(f"crop_region: [{region['x']}, {region['y']}, {region['width']}, {region['height']}]\n")
        
        print(f"\nĐã lưu tọa độ vào: {output_file}")
        print("\nBạn có thể copy cấu hình trên vào file config.yaml")
    
    # Phương pháp 2: Tự động detect (backup)
    print("\n" + "=" * 50)
    print("Phương pháp 2: Tự động detect text region")
    region2 = detect_text_region(image_path)
    if region2:
        print(f"  x: {region2['x']}")
        print(f"  y: {region2['y']}")
        print(f"  width: {region2['width']}")
        print(f"  height: {region2['height']}")

if __name__ == "__main__":
    main()

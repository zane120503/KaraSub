"""
Script tự động cải thiện config để giải quyết các vấn đề phổ biến
- Cải thiện deduplication
- Điều chỉnh color tracking threshold
- Cải thiện lyrics correction
"""

import yaml
from pathlib import Path
import sys


def fix_config_common_issues(config_path="config.yaml"):
    """
    Tự động sửa các vấn đề phổ biến trong config
    """
    config_file = Path(config_path)
    
    if not config_file.exists():
        print(f"❌ File config không tồn tại: {config_path}")
        return False
    
    # Đọc config
    with open(config_file, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    print("🔧 Đang cải thiện config...")
    changes = []
    
    # 1. Cải thiện deduplication (giảm threshold để loại bỏ nhiều frame trùng lặp hơn)
    ocr_config = config.get("ocr", {})
    current_threshold = ocr_config.get("dedup_similarity_threshold", 0.95)
    if current_threshold > 0.85:
        ocr_config["dedup_similarity_threshold"] = 0.85
        changes.append(f"   ✅ Giảm dedup_similarity_threshold từ {current_threshold} xuống 0.85")
    
    # 2. Cải thiện color tracking (tăng threshold để dễ phát hiện hơn)
    color_config = config.get("color_tracking", {})
    current_hue_threshold = color_config.get("hue_threshold", 15)
    if current_hue_threshold < 25:
        color_config["hue_threshold"] = 25
        changes.append(f"   ✅ Tăng hue_threshold từ {current_hue_threshold} lên 25")
    
    current_sat_threshold = color_config.get("saturation_threshold", 50)
    if current_sat_threshold > 30:
        color_config["saturation_threshold"] = 30
        changes.append(f"   ✅ Giảm saturation_threshold từ {current_sat_threshold} xuống 30")
    
    current_val_threshold = color_config.get("value_threshold", 100)
    if current_val_threshold > 80:
        color_config["value_threshold"] = 80
        changes.append(f"   ✅ Giảm value_threshold từ {current_val_threshold} xuống 80")
    
    # 3. Cải thiện lyrics correction
    lyrics_config = config.get("lyrics_correction", {})
    current_sim_threshold = lyrics_config.get("similarity_threshold", 0.7)
    if current_sim_threshold > 0.65:
        lyrics_config["similarity_threshold"] = 0.65
        changes.append(f"   ✅ Giảm similarity_threshold từ {current_sim_threshold} xuống 0.65")
    
    current_context = lyrics_config.get("context_window", 5)
    if current_context < 10:
        lyrics_config["context_window"] = 10
        changes.append(f"   ✅ Tăng context_window từ {current_context} lên 10")
    
    # Lưu config
    with open(config_file, 'w', encoding='utf-8') as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
    
    if changes:
        print(f"\n✅ Đã cải thiện {len(changes)} tham số:")
        for change in changes:
            print(change)
        print(f"\n💡 Config đã được cập nhật: {config_path}")
        print(f"   Vui lòng KIỂM TRA và ĐIỀU CHỈNH highlight_color nếu cần!")
    else:
        print("\n✅ Config đã ở mức tối ưu, không cần thay đổi")
    
    return True


def suggest_color_config(video_path=None):
    """
    Đề xuất cấu hình màu highlight
    """
    print("\n💡 Hướng dẫn xác định màu highlight:")
    print("   1. Chạy script: python check_colors.py <video_path>")
    print("   2. Hoặc chạy chế độ interactive: python check_colors.py <video_path> --interactive")
    print("   3. Xem màu RGB tại vùng chữ được highlight")
    print("   4. Cập nhật highlight_color trong config.yaml")
    
    if video_path:
        print(f"\n   Ví dụ:")
        print(f"   python check_colors.py {video_path}")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Tự động cải thiện config để giải quyết vấn đề phổ biến")
    parser.add_argument("--config", "-c", default="config.yaml", help="Đường dẫn file config")
    parser.add_argument("--video", "-v", help="Đường dẫn video (để gợi ý check màu)")
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("🔧 TỰ ĐỘNG CẢI THIỆN CONFIG")
    print("=" * 60)
    
    success = fix_config_common_issues(args.config)
    
    if success and args.video:
        suggest_color_config(args.video)
    elif success:
        suggest_color_config()
    
    print("\n" + "=" * 60)
    print("✅ Hoàn thành!")
    print("=" * 60)
    print("\n📋 Các bước tiếp theo:")
    print("   1. Kiểm tra và cập nhật highlight_color trong config.yaml (QUAN TRỌNG!)")
    print("   2. Chuẩn bị file lyrics.txt nếu có (để sửa lỗi chính tả)")
    print("   3. Chạy lại processing: python main.py --input video.mp4 --output output.ass")
    print("\n💡 Xem TROUBLESHOOTING_GUIDE.md để biết thêm chi tiết")


if __name__ == "__main__":
    main()


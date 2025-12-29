#!/bin/bash
# Script kiểm tra GPU và Python trên máy remote

echo "=== Kiểm tra GPU ==="
nvidia-smi

echo ""
echo "=== Kiểm tra Python ==="
if command -v python3 &> /dev/null; then
    echo "✓ python3 tìm thấy: $(which python3)"
    python3 --version
elif command -v python &> /dev/null; then
    echo "✓ python tìm thấy: $(which python)"
    python --version
else
    echo "✗ Python không tìm thấy"
    echo "Cần cài đặt: sudo apt install python3 python3-pip"
fi

echo ""
echo "=== Kiểm tra Conda ==="
if command -v conda &> /dev/null; then
    echo "✓ conda tìm thấy: $(which conda)"
    conda --version
    conda env list
else
    echo "✗ conda không tìm thấy"
fi

echo ""
echo "=== Kiểm tra PyTorch ==="
if python3 -c "import torch" 2>/dev/null; then
    echo "✓ PyTorch đã cài đặt"
    python3 -c "import torch; print(f'PyTorch version: {torch.__version__}')"
    python3 -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
    if python3 -c "import torch; exit(0 if torch.cuda.is_available() else 1)" 2>/dev/null; then
        python3 -c "import torch; print(f'GPU: {torch.cuda.get_device_name(0)}')"
        python3 -c "import torch; print(f'CUDA version: {torch.version.cuda}')"
    else
        echo "✗ CUDA không khả dụng"
    fi
elif python -c "import torch" 2>/dev/null; then
    echo "✓ PyTorch đã cài đặt"
    python -c "import torch; print(f'PyTorch version: {torch.__version__}')"
    python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
    if python -c "import torch; exit(0 if torch.cuda.is_available() else 1)" 2>/dev/null; then
        python -c "import torch; print(f'GPU: {torch.cuda.get_device_name(0)}')"
        python -c "import torch; print(f'CUDA version: {torch.version.cuda}')"
    else
        echo "✗ CUDA không khả dụng"
    fi
else
    echo "✗ PyTorch chưa cài đặt"
    echo "Cài đặt: pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121"
fi

echo ""
echo "=== Thông tin hệ thống ==="
uname -a
cat /etc/os-release 2>/dev/null | grep -E "PRETTY_NAME|VERSION_ID" || echo "Không thể đọc OS info"


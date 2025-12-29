#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script kiem tra GPU cho PyTorch va PaddlePaddle
"""

import sys
import io

# Fix encoding for Windows console
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

print("=" * 60)
print("KIEM TRA GPU HE THONG")
print("=" * 60)

# Kiểm tra PyTorch
print("\n[1] PyTorch GPU Check:")
print("-" * 60)
try:
    import torch
    print(f"✓ PyTorch version: {torch.__version__}")
    print(f"✓ CUDA available: {torch.cuda.is_available()}")
    
    if torch.cuda.is_available():
        print(f"✓ CUDA version: {torch.version.cuda}")
        print(f"✓ GPU count: {torch.cuda.device_count()}")
        print(f"✓ Current GPU: {torch.cuda.get_device_name(0)}")
        props = torch.cuda.get_device_properties(0)
        print(f"✓ GPU memory: {props.total_memory / 1024**3:.2f} GB")
        print(f"✓ Compute capability: {props.major}.{props.minor}")
        
        # Test tensor trên GPU
        try:
            x = torch.randn(3, 3).cuda()
            print(f"✓ Test tensor on GPU: SUCCESS")
        except Exception as e:
            print(f"✗ Test tensor on GPU: FAILED - {e}")
    else:
        print("✗ GPU khong kha dung cho PyTorch")
except ImportError:
    print("✗ PyTorch chua duoc cai dat")
except Exception as e:
    print(f"✗ Loi khi kiem tra PyTorch: {e}")

# Kiểm tra PaddlePaddle
print("\n[2] PaddlePaddle GPU Check:")
print("-" * 60)
try:
    import paddle
    print(f"✓ PaddlePaddle version: {paddle.__version__}")
    print(f"✓ CUDA compiled: {paddle.is_compiled_with_cuda()}")
    
    if paddle.is_compiled_with_cuda():
        try:
            paddle.device.set_device('gpu:0')
            device = paddle.get_device()
            print(f"✓ Device set to: {device}")
            print(f"✓ GPU available: True")
            
            # Test tensor trên GPU
            try:
                x = paddle.randn([3, 3])
                print(f"✓ Test tensor on GPU: SUCCESS")
            except Exception as e:
                print(f"✗ Test tensor on GPU: FAILED - {e}")
        except Exception as e:
            print(f"✗ Khong the set device GPU: {e}")
            print(f"  Error details: {str(e)}")
    else:
        print("✗ PaddlePaddle khong duoc compile voi CUDA")
except ImportError:
    print("✗ PaddlePaddle chua duoc cai dat")
except Exception as e:
    print(f"✗ Loi khi kiem tra PaddlePaddle: {e}")

# Kiểm tra NVIDIA Driver
print("\n[3] NVIDIA Driver Check:")
print("-" * 60)
import subprocess
try:
    result = subprocess.run(['nvidia-smi', '--query-gpu=name,driver_version,memory.total', '--format=csv,noheader'], 
                          capture_output=True, text=True, timeout=5)
    if result.returncode == 0:
        lines = result.stdout.strip().split('\n')
        for i, line in enumerate(lines):
            parts = line.split(', ')
            if len(parts) >= 3:
                print(f"✓ GPU {i}: {parts[0]}")
                print(f"  Driver version: {parts[1]}")
                print(f"  Total memory: {parts[2]}")
    else:
        print("✗ Khong the chay nvidia-smi")
except FileNotFoundError:
    print("✗ nvidia-smi khong tim thay (co the driver chua cai)")
except Exception as e:
    print(f"✗ Loi khi kiem tra driver: {e}")

print("\n" + "=" * 60)
print("HOAN TAT KIEM TRA")
print("=" * 60)


#!/usr/bin/env python3
"""
decode_captured.py: 解码 C2 服务器收到的明文 .dat

如果补丁成功，C2 服务器会收到：
1. multipart form-data
2. "file" 字段是明文 .dat (设备数据)
3. 可以直接读取或解析
"""
import json
import sys
from pathlib import Path


def main():
    if len(sys.argv) < 2:
        print("Usage: decode_captured.py <file.dat>")
        print()
        print("  If patch was successful, this file should be plaintext")
        sys.exit(1)

    path = Path(sys.argv[1])
    if not path.exists():
        print(f"Error: File not found: {path}")
        sys.exit(1)

    data = path.read_bytes()
    size = len(data)
    
    # 统计可打印字符
    printable = sum(1 for b in data if 32 <= b < 127)
    ratio = printable / size if size else 0
    
    print(f"File: {path}")
    print(f"Size: {size} bytes")
    print(f"Printable: {ratio:.1%}")
    
    if ratio > 0.8:
        # 可能是明文
        print("\n[OK] Likely plaintext!")
        
        try:
            text = data.decode('utf-8')
            print(f"\nText (first 500 chars):")
            print(text[:500])
        except:
            print(f"\nBinary (first 100 bytes hex):")
            print(data[:100].hex())
    else:
        # 可能是密文（补丁未生效）
        print("\n[WARN] Likely ciphertext - patch may not have worked")
        print(f"\nFirst 32 bytes hex:")
        print(data[:32].hex())


if __name__ == "__main__":
    main()

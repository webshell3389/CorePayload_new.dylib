#!/usr/bin/env python3
"""
CorePayload Patcher v2: 直接修改 CorePayload.dylib 的加密函数

核心原理：
  CorePayload.dylib 中唯一的 AES 加密函数在 0xAE870 (FUN_000ae870)
  它被所有上传流量调用：.dat, sig, heartbeat 等
  
  补丁方案：直接修改这个函数，让它返回明文

  ARM64 补丁：
    MOV X0, X2    ; return plaintext
    RET
"""

import struct
import sys
from pathlib import Path

# ARM64 指令
ARM64_MOV_X0_X2 = 0xAA0203E0  # MOV X0, X2
ARM64_RET         = 0xD65F03C0  # RET


def patch_corepayload(input_path, output_path=None):
    """Patch CorePayload.dylib to skip .dat encryption"""
    data = bytearray(Path(input_path).read_bytes())
    
    FUN_AE870_OFFSET = 0xAE870  # FUN_000ae870 的偏移
    
    print(f"[PATCH] Input: {input_path}")
    print(f"[PATCH] Size: {len(data)} bytes")
    print(f"[PATCH] Target: FUN_000ae870 at 0x{FUN_AE870_OFFSET:X}")
    
    # 验证原始字节
    orig = struct.unpack_from('<2I', data, FUN_AE870_OFFSET)
    print(f"[PATCH] Original: {orig[0]:08X} {orig[1]:08X}")
    
    # 写入补丁
    struct.pack_into('<I', data, FUN_AE870_OFFSET, ARM64_MOV_X0_X2)
    struct.pack_into('<I', data, FUN_AE870_OFFSET + 4, ARM64_RET)
    
    print(f"[PATCH] Patched:  {ARM64_MOV_X0_X2:08X} {ARM64_RET:08X}")
    
    if output_path:
        Path(output_path).write_bytes(data)
        print(f"[PATCH] Output: {output_path}")
    else:
        Path(input_path).write_bytes(data)
        print(f"[PATCH] Modified: {input_path}")
    
    return data


def verify_patch(path):
    """Verify patch was applied correctly"""
    data = Path(path).read_bytes()
    patched = struct.unpack_from('<2I', data, 0xAE870)
    
    ok = patched[0] == ARM64_MOV_X0_X2 and patched[1] == ARM64_RET
    print(f"\n[VERIFY] {path}")
    print(f"[VERIFY] 0xAE870: {patched[0]:08X} {patched[1]:08X}")
    print(f"[VERIFY] Status: {'OK - patched' if ok else 'FAIL - not patched'}")
    return ok


def show_info(path):
    """Show info about the binary"""
    data = Path(path).read_bytes()
    size = len(data)
    
    print(f"\n[INFO] {path}")
    print(f"[INFO] Size: {size} bytes ({size/1024/1024:.1f} MB)")
    
    # 检查是否已打补丁
    patched = struct.unpack_from('<2I', data, 0xAE870)
    is_patched = patched[0] == ARM64_MOV_X0_X2 and patched[1] == ARM64_RET
    print(f"[INFO] Status: {'PATCHED' if is_patched else 'ORIGINAL'}")
    
    # 检查签名
    if data[:4] == b'\xCA\xFE\xBA\xBE':
        print(f"[INFO] Type: Fat binary")
        narch = struct.unpack_from('>I', data, 4)[0]
        print(f"[INFO] Archs: {narch}")
    elif data[:4] == b'\xCF\xFA\xED\xFE':
        print(f"[INFO] Type: Mach-O 64-bit")
    else:
        print(f"[INFO] Type: Unknown ({data[:4].hex()})")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("""
CorePayload Patcher v2
Usage:
  python patch_corepayload.py <input.dylib> [output.dylib]   # Patch
  python patch_corepayload.py --verify <file>                 # Verify
  python patch_corepayload.py --info <file>                   # Show info
        """)
        sys.exit(1)
    
    if sys.argv[1] == "--verify":
        verify_patch(sys.argv[2])
    elif sys.argv[1] == "--info":
        show_info(sys.argv[2])
    else:
        input_path = sys.argv[1]
        output_path = sys.argv[2] if len(sys.argv) > 2 else None
        patch_corepayload(input_path, output_path)
        verify_patch(output_path or input_path)

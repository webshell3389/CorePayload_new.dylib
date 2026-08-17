# CorePayload_new — 直接重写 CorePayload 加密

## 目标

直接修改 CorePayload.dylib 的二进制，让 .dat 以明文上传到 C2。

## 原理

CorePayload.dylib 中唯一的 AES 加密函数 `FUN_000ae870` 在 offset `0xAE870`：

```c
// 原始代码
ID FUN_000ae870(ID param_1, ID param_2) {
    // param_1: key material (含 "Ek8pl31K2yeHgQwy")
    // param_2: plaintext (.dat 数据)
    
    // 1. 提取字符串
    FUN_000c4700(param_1, &local_70, 0x21, 4);
    
    // 2. SHA256 → 32 字节 key
    _CC_SHA256(&local_70, strlen(&local_70), local_90);
    
    // 3. AES-256-ECB 加密
    _CCCrypt(0, 0, 3, local_90, 0x20, NULL, dataIn, len, dataOut, len+16, &moved);
    
    // 4. 返回密文
    return [NSData dataWithBytesNoCopy:dataOut length:moved freeWhenDone:YES];
}
```

**补丁方案**：直接替换为返回明文：

```arm64
MOV X0, X2    ; return param_2 (plaintext) directly
RET           ; skip all encryption
```

## 步骤

### 1. 从设备获取 CorePayload.dylib

```bash
# SSH 到越狱设备
ssh root@<device-ip>

# 找到 CorePayload.dylib
find /var/mobile/Containers/Data -name "CorePayload.dylib"
# 通常在:
# /var/mobile/Containers/Data/Application/<UUID>/Documents/CorePayload.dylib

# 下载到本地
scp root@<device-ip>:<path>/CorePayload.dylib .
```

### 2. Patch CorePayload

```bash
python scripts/patch_corepayload.py CorePayload.dylib CorePayload_new.dylib
```

### 3. 验证

```bash
python scripts/patch_corepayload.py --info CorePayload_new.dylib
python scripts/patch_corepayload.py --verify CorePayload_new.dylib
```

### 4. 打包到 F00DBEEF

```bash
# 需要原始 payload.bin (从 mitmproxy 捕获)
python scripts/pack_f00dbeeef.py payload.bin CorePayload_new.dylib output.js
```

### 5. 替换 C2 的 800d 文件

```bash
# 把 output.js 复制到 C2\dist\static\800d...js
```

### 6. 在设备上验证

```bash
# SSH 到设备
ssh root@<device-ip>

# 监控上传流量
# 或检查 C2 服务器日志
```

## 验证方法

### 方法 1: mitmproxy 检查

```bash
# 启动 mitmproxy
mitmproxy -p 18081

# 在设备上触发上传
# 检查 /t 请求的 "file" 字段
# 如果补丁成功，应该是明文 (可读的 JSON/二进制)
```

### 方法 2: C2 服务器日志

```bash
# 检查 coruna_server.py 的日志
# 看是否收到明文 .dat
```

### 方法 3: 解码捕获的 .dat

```bash
python scripts/decode_captured.py captured_file.dat
```

## 文件结构

```
CorePayload_new/
├── scripts/
│   ├── patch_corepayload.py    # 二进制补丁工具
│   ├── pack_f00dbeeef.py       # F00DBEEF 容器打包
│   └── decode_captured.py      # 解码捕获的明文 .dat
├── README.md
└── .github/workflows/build.yml  # (可选) CI 配置
```

## 注意事项

1. **需要越狱设备**：才能替换 CorePayload.dylib
2. **C2 会收到明文**：服务器可能拒绝
3. **Sig 也会变成明文**：但我们已经破解 sig 加密
4. **测试环境**：建议先在测试设备上验证
5. **备份**：替换前备份原始 CorePayload.dylib

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""剪映专业版草稿 AES-256-GCM 自派生密钥加解密（纯离线、只读/回环自检）。

密文为单行 base64 文本，12 个固定偏移各夹带 4 个字符共 48 字符：
  前 32 字符 = AES-256 key（ASCII 字节），后 16 字符 = GCM nonce（ASCII 字节）
  剔除这 48 个字符后 base64 解码 = 密文 || 16 字节 GCM tag

离线算法逆向自剪映 VideoFusion 内核，已在用户的剪映专业版 12.1.0 实测解开。
本模块仅用于读写用户本人创作的本地草稿；写回前强制回环自检，不改动源文件除非显式写入。
"""
import base64
import json
import os
import random
import string
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gyro_i18n import T, init_lang  # noqa: E402

init_lang(sys.argv)

OFFSETS = [0, 7, 20, 33, 40, 47, 59, 66, 76, 89, 99, 127]
ALPHABET = string.ascii_letters + string.digits + "+/"


def _get_aes():
    try:
        from Crypto.Cipher import AES
        return AES
    except ImportError:
        raise RuntimeError(T(
            "缺少 pycryptodome 组件，请运行：python3 -m pip install pycryptodome（Windows 用 python -m pip install pycryptodome）",
            "Missing package pycryptodome. Please run: python3 -m pip install pycryptodome (on Windows: python -m pip install pycryptodome)"))


def is_encrypted(path):
    with open(path, "r", encoding="utf-8") as f:
        return not f.read(1).startswith("{")


def decrypt_text(s):
    """密文字符串 -> 明文字符串（明文直接原样返回）。"""
    s = s.strip()
    if s.startswith("{"):
        return s
    AES = _get_aes()
    keyiv = "".join(s[o:o + 4] for o in OFFSETS)
    if len(keyiv) != 48:
        raise ValueError(T("草稿密文格式无法识别（长度或偏移不符）——当前剪映版本可能不支持离线解密", "Unrecognized draft encryption format (length/offset mismatch) — this Jianying version may not support offline decryption"))
    rm = set(i for o in OFFSETS for i in range(o, o + 4))
    clean = "".join(ch for i, ch in enumerate(s) if i not in rm)
    raw = base64.b64decode(clean, validate=True)
    if len(raw) < 17:
        raise ValueError(T("草稿密文过短或已损坏（当前剪映版本可能不支持离线解密）", "Draft ciphertext is too short or corrupted (this Jianying version may not support offline decryption)"))
    key = keyiv[:32].encode("ascii")
    nonce = keyiv[32:48].encode("ascii")
    pt = AES.new(key, AES.MODE_GCM, nonce=nonce).decrypt_and_verify(raw[:-16], raw[-16:])
    return pt.decode("utf-8")


def encrypt_text(plain):
    """明文字符串 -> 剪映密文字符串（随机 key/nonce，可回环解密）。"""
    AES = _get_aes()
    keyiv = "".join(random.choice(ALPHABET) for _ in range(48))
    key = keyiv[:32].encode("ascii")
    nonce = keyiv[32:48].encode("ascii")
    ct, tag = AES.new(key, AES.MODE_GCM, nonce=nonce).encrypt_and_digest(plain.encode("utf-8"))
    b64 = base64.b64encode(ct + tag).decode("ascii")
    # OFFSETS 是最终字符串中的绝对下标；第 i 段在 b64 中的插入点为 OFFSETS[i] - 4*i
    chunks = []
    prev = 0
    for i, off in enumerate(OFFSETS):
        pos = off - 4 * i
        if pos < prev or pos > len(b64):
            raise ValueError(T("内部加密偏移错误", "Internal encryption offset error"))
        chunks.append(b64[prev:pos])
        chunks.append(keyiv[4 * i:4 * i + 4])
        prev = pos
    chunks.append(b64[prev:])
    out = "".join(chunks)
    assert decrypt_text(out) == plain, T("加密回环自检失败", "Encryption round-trip self-check failed")
    return out


def load_json(path):
    """自动识别明文/密文草稿文件并解析为 dict。"""
    with open(path, "r", encoding="utf-8") as f:
        return json.loads(decrypt_text(f.read()))


def save_json_atomic(path, obj, encrypted=True, pretty=False):
    """原子写回 JSON 文件；encrypted=True 时按剪映密文格式写出并回环自检。"""
    plain = json.dumps(obj, ensure_ascii=not pretty, separators=(",", ":") if not pretty else None)
    data = encrypt_text(plain) if encrypted else plain
    tmp = path + ".gyro_tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(data)
    os.replace(tmp, path)
    assert load_json(path) == obj, T("写回后回读校验失败", "Read-back verification after write failed")

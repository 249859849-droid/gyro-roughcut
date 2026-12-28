# -*- coding: utf-8 -*-
"""Zero-dependency bilingual (Chinese / English) helper for GyroRoughCut.

Language resolution order (highest priority first):
  1. Command line flag:  --lang en  or  --lang=en
  2. Environment var:    GYRO_LANG=en
  3. System locale:      LC_ALL / LC_MESSAGES / LANG (e.g. en_US.UTF-8 -> en, zh_CN.UTF-8 -> zh)
  4. Fallback:           zh (keeps backwards compatibility for existing Chinese users)

Usage:
    from gyro_i18n import T, set_lang, detect_lang
    set_lang(detect_lang(sys.argv))
    print(T("中文提示", "English message"))
"""
import os
import sys

_LANG = "zh"


def _normalize(value):
    v = (value or "").strip().lower()
    if v.startswith("zh"):
        return "zh"
    if v.startswith("en"):
        return "en"
    return None


def detect_lang(argv=None):
    args = list(sys.argv if argv is None else argv)
    for i, a in enumerate(args):
        if a == "--lang" and i + 1 < len(args):
            n = _normalize(args[i + 1])
            if n:
                return n
        elif isinstance(a, str) and a.startswith("--lang="):
            n = _normalize(a.split("=", 1)[1])
            if n:
                return n
    for k in ("GYRO_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        n = _normalize(os.environ.get(k))
        if n:
            return n
    return "zh"


_EXPLICIT_SET = False


def set_lang(lang):
    global _LANG, _EXPLICIT_SET
    _LANG = "en" if _normalize(lang) == "en" else "zh"
    _EXPLICIT_SET = True
    return _LANG


def init_lang(argv=None):
    """Initial default language at startup; does not override an explicit set_lang() call."""
    global _EXPLICIT_SET
    if not _EXPLICIT_SET:
        set_lang(detect_lang(argv))
        _EXPLICIT_SET = False  # allow later entry-point overrides via set_lang()
    return _LANG


def get_lang():
    return _LANG


def T(zh, en=None):
    """Return Chinese text in zh mode, or English text in en mode."""
    if _LANG == "en":
        return en if en is not None else zh
    return zh

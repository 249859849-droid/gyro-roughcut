"""一镜一主段初剪决策器（宏观运镜块版）"""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from gyro_i18n import T

DEFAULTS = dict(
    smooth_s=0.45,
    thr_in=2.2,            # 进入运镜净角速度 (deg/s)
    thr_out=1.5,           # 退出运镜净角速度 (deg/s)
    bridge_gap_s=1.1,      # 运镜中间减速/停顿短于此秒数桥接合并（同一条镜头）
    min_move_block_s=2.2,  # 宏观运镜块最短时长(s)
    inst_max=28.0,         # 0.25s 平均瞬时角速度超此值视为甩镜/猛调机位
    shake_max=0.65,        # 帧内角速度离散度上限 (deg/s)
    # 用户经验边距：开始运镜后往里走 0.6s，结束前提前 0.5s
    lead_in=0.6,
    tail_out=0.5,
    head_margin=0.15,
    tail_margin=0.20,
    # 成片长度偏好（用户经验：运镜2~6s，去掉边距后理想 2.2~6.0s）
    target_min_len=2.2,
    min_ok_len=2.0,        # 低于 2s 的候选不单独保留（除非源片段本身极短）
    target_max_len=6.0,
    # 定机位判定与保留
    static_med_nr=2.2,
    static_sh_max=0.65,
    static_min_len=4.0,
    static_max_len=6.0,
)


def _med(x, w):
    w = int(w)
    if w <= 1:
        return x
    half = w // 2
    p = np.pad(x, (half, half), mode="edge")
    return np.median(sliding_window_view(p, w), axis=-1)


def _box(x, w):
    w = int(w)
    if w <= 1:
        return x
    ker = np.ones(w) / w
    p = np.pad(x.astype(float), (w // 2, w - 1 - w // 2), mode="edge")
    return np.convolve(p, ker, mode="valid")


def _dilate(mask, radius):
    if radius <= 0:
        return mask
    x = np.concatenate(([0], np.cumsum(mask.astype(np.int32))))
    n = len(mask)
    idx = np.arange(n)
    lo = np.maximum(0, idx - radius)
    hi = np.minimum(n, idx + radius + 1)
    return (x[hi] - x[lo]) > 0


def _runs(mask, t, dt):
    out = []
    n = len(mask)
    i = 0
    while i < n:
        if not mask[i]:
            i += 1
            continue
        j = i + 1
        while j < n and mask[j]:
            j += 1
        out.append((float(t[i]), float(t[j - 1] + dt)))
        i = j
    return out


def _pick_calmest_window(t, cs, ce, length, sh, ir, nr, fps):
    t0, t1 = cs, ce - length
    if t1 <= t0:
        return cs, ce
    st0 = int(np.searchsorted(t, t0))
    en0 = min(len(t), int(np.searchsorted(t, t1, side="right")))
    win_f = max(1, int(round(length * fps)))
    step = max(1, int(round(0.2 * fps)))
    best_s, best_sc = cs, -1e18
    for st in range(st0, max(st0 + 1, en0), step):
        sl = slice(st, st + win_f)
        seg_sh = float(np.mean(sh[sl]))
        seg_ir = float(np.mean(ir[sl]))
        seg_nr = float(np.mean(nr[sl]))
        whip_pen = np.maximum(0.0, ir[sl] - 20.0).mean()
        sc = -seg_sh * 6.0 - max(0.0, seg_ir - 16.0) * 0.25 - whip_pen * 2.0 - abs(seg_nr - 6.5) * 0.06
        if sc > best_sc:
            best_sc = sc
            best_s = float(t[min(st, len(t) - 1)])
    return max(cs, best_s), min(ce, max(cs, best_s) + length)


def decide_primary_segment(sig, cfg=None):
    """输入 extract_motion_signals 的返回字典（t 相对源区间起点），
    返回 in_s/out_s（同样相对源区间起点），调用方负责加上源区间起点偏移并取整帧。"""
    c = dict(DEFAULTS)
    if cfg:
        c.update(cfg)
    t = sig["t"]
    dur = float(sig["dur"])
    fps = float(sig["fps"])
    dt = 1.0 / fps

    nr = _box(sig["net_rate"], max(3, int(round(c["smooth_s"] * fps))))
    ir = _box(sig["inst_rate"], max(3, int(round(0.25 * fps))))
    sh = _med(sig["shake"], max(3, int(round(0.3 * fps)) | 1))

    if dur <= c["min_ok_len"]:
        return dict(in_s=0.0, out_s=round(dur, 4), category="too_short",
                    confidence=0.4, reason=T("源片段本身极短原样保留", "Very short clip; kept as-is"))

    bad_q = _dilate((ir > c["inst_max"]) | (sh > c["shake_max"]), int(round(0.2 * fps)))

    moving = np.zeros(len(t), dtype=bool)
    state = False
    hold_in = max(1, int(round(0.25 * fps)))
    hold_out = max(1, int(round(0.30 * fps)))
    ci = co = 0
    for i in range(len(t)):
        ok = not bad_q[i]
        if not state:
            if nr[i] >= c["thr_in"] and ok:
                ci += 1
                if ci >= hold_in:
                    state = True
                    moving[max(0, i - hold_in + 1):i + 1] = True
                    ci = co = 0
            else:
                ci = 0
        else:
            moving[i] = True
            if nr[i] < c["thr_out"] or not ok:
                co += 1
                if co >= hold_out:
                    state = False
                    moving[max(0, i - hold_out + 1):i + 1] = False
                    ci = co = 0
            else:
                co = 0

    raw_runs = _runs(moving, t, dt)
    blocks = []
    for s, e in raw_runs:
        if blocks and s - blocks[-1][1] <= c["bridge_gap_s"]:
            gm = (t >= blocks[-1][1]) & (t < s)
            bad_in_gap = float(np.mean(bad_q[gm])) if gm.any() else 1.0
            if bad_in_gap < 0.35:
                blocks[-1] = (blocks[-1][0], e)
                continue
        blocks.append((s, e))

    candidates = []
    for s, e in blocks:
        raw_len = e - s
        if raw_len < c["min_move_block_s"] * 0.85:
            continue

        margin_sets = [
            (c["lead_in"], c["tail_out"]),
            (0.45, 0.35),
            (0.30, 0.25),
            (0.15, 0.15),
            (0.0, 0.0),
        ]
        chosen = None
        for li, to in margin_sets:
            lead = min(li, raw_len * 0.28)
            tail = min(to, raw_len * 0.24)
            cs = max(c["head_margin"], s + lead)
            ce = min(dur - c["tail_margin"], e - tail)
            if ce - cs >= c["min_ok_len"]:
                chosen = (cs, ce, (li, to))
                break
        if chosen is None:
            cs = max(c["head_margin"], s)
            ce = min(dur - c["tail_margin"], e)
            if ce - cs < c["min_ok_len"]:
                continue
            chosen = (cs, ce, (0.0, 0.0))

        cs, ce, (li_used, to_used) = chosen
        seg_len = ce - cs

        mid = (t >= cs) & (t <= ce)
        mean_sh = float(np.mean(sh[mid])) if mid.any() else 1.0
        mean_nr = float(np.mean(nr[mid])) if mid.any() else 0.0
        mean_ir = float(np.mean(ir[mid])) if mid.any() else 0.0

        if seg_len > c["target_max_len"]:
            cs2, ce2 = _pick_calmest_window(t, cs, ce, c["target_max_len"], sh, ir, nr, fps)
            cs, ce = cs2, ce2
            seg_len = ce - cs
            capped = True
            mid = (t >= cs) & (t <= ce)
            mean_sh = float(np.mean(sh[mid]))
            mean_nr = float(np.mean(nr[mid]))
        else:
            capped = False

        if seg_len < c["target_min_len"]:
            len_score = 3.2 * (seg_len / c["target_min_len"])
        else:
            len_score = 5.5 - abs(seg_len - 4.2) * 0.4

        if s <= 3.0:
            early_bonus = 1.0
        elif s <= 6.0:
            early_bonus = 1.0 - (s - 3.0) * 0.12
        else:
            early_bonus = max(-1.5, 0.64 - (s - 6.0) * 0.12)

        smooth_sc = max(0.0, 2.0 - mean_sh * 5.0)
        margin_pen = max(0.0, (0.6 - li_used) * 2.0)
        score = len_score + early_bonus + smooth_sc - margin_pen - (0.8 if capped else 0.0)

        candidates.append(dict(
            in_s=round(cs, 4), out_s=round(ce, 4), raw_s=round(s, 3), raw_e=round(e, 3),
            len=round(seg_len, 3), score=round(score, 3), mean_nr=mean_nr, mean_sh=mean_sh
        ))

    if candidates:
        best = max(candidates, key=lambda x: x["score"])
        cs, ce = best["in_s"], best["out_s"]
        conf = min(1.0, max(0.1, (best["score"] - 2.5) / 5.0))
        # Guard: very short low-energy "motion" is usually operator adjustment, not real camera move
        if not (ce - cs < c["target_min_len"] and best["mean_nr"] < 3.5):
            return dict(
                in_s=cs, out_s=ce, category="motion",
                confidence=round(conf, 2),
                reason=T(f"运镜块{best['raw_s']:.1f}~{best['raw_e']:.1f}s往内收(净转{best['mean_nr']:.1f}°/s,抖{best['mean_sh']:.2f})",
                     f"Motion block {best['raw_s']:.1f}~{best['raw_e']:.1f}s inset (net rate {best['mean_nr']:.1f} deg/s, shake {best['mean_sh']:.2f})"),
            )

    m0 = t >= dur * 0.2
    m1 = t <= dur * 0.85
    mid = m0 & m1
    med_nr = float(np.median(nr[mid])) if mid.any() else float(np.median(nr))
    med_sh = float(np.median(sh[mid])) if mid.any() else float(np.median(sh))

    if med_nr < c["static_med_nr"] and med_sh < c["static_sh_max"]:
        hs = max(c["head_margin"], min(2.0, dur * 0.15))
        he = min(dur - c["tail_margin"], max(hs + 1.5, dur - min(2.2, dur * 0.18)))
        avail = he - hs
        want_len = min(max(c["static_min_len"], min(5.0, avail)), c["static_max_len"], avail)
        if want_len >= 1.8:
            cs, ce = _pick_calmest_window(t, hs, he, want_len, sh, ir, nr, fps)
            return dict(in_s=round(cs, 4), out_s=round(ce, 4), category="static",
                        confidence=0.55, reason=T(f"定机位保留中段平稳部分(净转{med_nr:.2f}°/s)", f"Static shot: kept calmest middle part (net rate {med_nr:.2f} deg/s)"))

    want_len = min(2.8, max(1.5, dur * 0.4))
    hs = max(c["head_margin"], dur * 0.05)
    he = min(dur - c["tail_margin"], dur * 0.95)
    want_len = min(want_len, max(1.0, he - hs))
    cs, ce = _pick_calmest_window(t, hs, he, want_len, sh, ir, nr, fps)
    return dict(in_s=round(cs, 4), out_s=round(ce, 4), category="shaky_review",
                confidence=0.1, reason=T(f"【需人工复核】全程偏抖/甩镜，暂留最稳{ce-cs:.1f}s(抖{med_sh:.2f})",
                         f"[REVIEW NEEDED] Mostly shaky/whip-pan; kept calmest {ce-cs:.1f}s (shake {med_sh:.2f})"))

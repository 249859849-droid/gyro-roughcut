"""Sony 机内陀螺仪元数据（MP4 rtmd 轨）直读模块
只通过 os.pread 读取 MP4 索引和元数据包，完全不解码视频像素。
支持只读取指定源时间区间 [t_start, t_end]（前后各留 pad_s 滤波余量）。
"""
import os
import struct
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def _iter_boxes(fd, lo, hi):
    p = lo
    out = []
    while p + 8 <= hi:
        hdr = os.pread(fd, 16, p)
        if len(hdr) < 8:
            break
        sz, typ = struct.unpack(">I4s", hdr[:8])
        hsz = 8
        if sz == 1:
            if len(hdr) < 16:
                break
            sz = struct.unpack(">Q", hdr[8:16])[0]
            hsz = 16
        elif sz == 0:
            sz = hi - p
        if sz < hsz:
            break
        out.append((typ, p + hsz, p + sz))
        p += sz
    return out


def _find_boxes(fd, lo, hi, path):
    cur = [(lo, hi)]
    for name in path:
        nxt = []
        for a, b in cur:
            for t, s, e in _iter_boxes(fd, a, b):
                if t == name:
                    nxt.append((s, e))
        cur = nxt
        if not cur:
            return []
    return cur


def open_rtmd_index(path):
    """返回 (fd, offsets, sizes, starts_sec, fps_est)；无 rtmd 轨返回 None（并关闭 fd）。"""
    fd = os.open(path, os.O_RDONLY)
    try:
        fsize = os.fstat(fd).st_size
        for ts, te in _find_boxes(fd, 0, fsize, [b"moov", b"trak"]):
            h = _find_boxes(fd, ts, te, [b"mdia", b"hdlr"])
            if not h:
                continue
            hs, _ = h[0]
            hd = os.pread(fd, 24, hs)
            if hd[8:12] != b"meta":
                continue
            stsd = _find_boxes(fd, ts, te, [b"mdia", b"minf", b"stbl", b"stsd"])
            if stsd:
                ss, _ = stsd[0]
                if os.pread(fd, 4, ss + 12) != b"rtmd":
                    continue
            st = _find_boxes(fd, ts, te, [b"mdia", b"minf", b"stbl"])
            if not st:
                continue
            ss, se = st[0]
            stbl = {t: (a, b) for t, a, b in _iter_boxes(fd, ss, se)}
            if not all(k in stbl for k in (b"stsz", b"stts", b"stsc")):
                continue

            a, _ = stbl[b"stsz"]
            ssz, cnt = struct.unpack(">II", os.pread(fd, 8, a + 4))
            if cnt == 0:
                continue
            sizes = np.full(cnt, ssz, dtype=np.int64) if ssz else np.frombuffer(
                os.pread(fd, 4 * cnt, a + 12), dtype=">u4").astype(np.int64)

            if b"stco" in stbl:
                a, _ = stbl[b"stco"]
                nch = struct.unpack(">I", os.pread(fd, 4, a + 4))[0]
                chunk_off = np.frombuffer(os.pread(fd, 4 * nch, a + 8), dtype=">u4").astype(np.int64)
            elif b"co64" in stbl:
                a, _ = stbl[b"co64"]
                nch = struct.unpack(">I", os.pread(fd, 4, a + 4))[0]
                chunk_off = np.frombuffer(os.pread(fd, 8 * nch, a + 8), dtype=">u8").astype(np.int64)
            else:
                continue

            a, _ = stbl[b"stsc"]
            nsc = struct.unpack(">I", os.pread(fd, 4, a + 4))[0]
            sc = np.frombuffer(os.pread(fd, 12 * nsc, a + 8), dtype=">u4").astype(np.int64).reshape(nsc, 3)

            mdhd = _find_boxes(fd, ts, te, [b"mdia", b"mdhd"])
            timescale = 60000
            if mdhd:
                ms, _ = mdhd[0]
                ver = os.pread(fd, 1, ms)[0]
                timescale = struct.unpack(">I", os.pread(fd, 4, ms + (20 if ver == 1 else 12)))[0]

            a, _ = stbl[b"stts"]
            nst = struct.unpack(">I", os.pread(fd, 4, a + 4))[0]
            stts = np.frombuffer(os.pread(fd, 8 * nst, a + 8), dtype=">u4").astype(np.int64).reshape(nst, 2)

            offsets = np.empty(cnt, dtype=np.int64)
            idx = 0
            sc_ptr = 0
            for ci in range(nch):
                while sc_ptr + 1 < nsc and sc[sc_ptr + 1, 0] <= ci + 1:
                    sc_ptr += 1
                spc = int(sc[sc_ptr, 1])
                o = int(chunk_off[ci])
                for _ in range(spc):
                    if idx >= cnt:
                        break
                    offsets[idx] = o
                    o += int(sizes[idx])
                    idx += 1

            starts = np.zeros(cnt, dtype=np.float64)
            acc = 0
            pos = 0
            for c, d in stts:
                n = min(int(c), cnt - pos)
                if n <= 0:
                    break
                starts[pos:pos + n] = (acc + np.arange(n) * int(d)) / timescale
                acc += n * int(d)
                pos += n
            dt_med = float(np.median(np.diff(starts))) if cnt > 1 else (1.0 / 59.94)
            fps_est = round(1.0 / dt_med, 3) if dt_med > 0 else 59.94
            return fd, offsets, sizes, starts, fps_est
    except Exception:
        os.close(fd)
        raise
    os.close(fd)
    return None


def _median_filter(x, w):
    w = int(w)
    if w <= 1:
        return x
    half = w // 2
    pad = np.pad(x, (half, half), mode="edge")
    return np.median(sliding_window_view(pad, w), axis=-1)


def _box_smooth(x, w):
    w = int(w)
    if w <= 1:
        return x
    ker = np.ones(w) / w
    pad = np.pad(x, (w // 2, w - 1 - w // 2), mode="edge")
    return np.convolve(pad, ker, mode="valid")


def extract_motion_signals(path, t_start=0.0, t_end=None, fps=None, pad_s=0.8):
    """读取源文件 [t_start, t_end] 区间的陀螺仪信号，返回字典：
      t: 相对于 t_start 的秒数数组（0 .. dur）
      dur: t_end - t_start
      net_rate: 0.5s 窗口相干净旋转速度 (deg/s)
      inst_rate: 瞬时角速度 (deg/s)
      shake: 帧内角速度离散度 (deg/s)
      fps: 实际网格帧率
      gyro_scale: 陀螺仪比例尺
    若文件没有 rtmd 陀螺仪数据则返回 None。
    """
    res = open_rtmd_index(path)
    if not res:
        return None
    fd, offs, szs, starts, fps_est = res
    try:
        fps_use = float(fps) if fps and fps > 1 else float(fps_est)
        # avoid micro-mismatch like 59.939999 -> snap to standard rates when close
        for std in (23.976, 24.0, 25.0, 29.97, 30.0, 50.0, 59.94, 60.0, 120.0):
            if abs(fps_use - std) / std < 0.002:
                fps_use = std
                break
        dt_frame = 1.0 / fps_use
        dur_total = float(starts[-1] + (starts[1] - starts[0] if len(starts) > 1 else dt_frame))
        t_start = max(0.0, float(t_start))
        t_end = dur_total if t_end is None else min(float(t_end), dur_total)
        if t_end - t_start < 0.03:
            return None

        r0 = max(0.0, t_start - pad_s)
        r1 = min(dur_total, t_end + pad_s)
        i0 = max(0, int(np.searchsorted(starts, r0, side="left")) - 1)
        i1 = min(len(starts), int(np.searchsorted(starts, r1, side="right")) + 1)
        if i1 <= i0:
            return None

        sub_off = offs[i0:i1]
        sub_sz = szs[i0:i1]
        breaks = np.where(np.diff(sub_off) != sub_sz[:-1])[0] + 1
        groups = np.split(np.arange(i0, i1), breaks)

        n_pkt = i1 - i0
        w_mean = np.zeros((n_pkt, 3), dtype=np.float64)
        w_jit = np.zeros(n_pkt, dtype=np.float64)
        found = np.zeros(n_pkt, dtype=bool)
        gyro_scale = None

        for idxs in groups:
            if len(idxs) == 0:
                continue
            s = int(offs[idxs[0]])
            e = int(offs[idxs[-1]] + szs[idxs[-1]])
            raw = os.pread(fd, e - s, s)
            for i in idxs:
                p0 = int(offs[i]) - s
                pk = raw[p0:p0 + int(szs[i])]
                o = pk.find(b"\xe4\x3b")
                if o >= 0 and o + 12 <= len(pk):
                    cnt = struct.unpack(">i", pk[o + 4:o + 8])[0]
                    if 0 < cnt <= 500 and o + 12 + cnt * 6 <= len(pk):
                        arr = np.frombuffer(pk, dtype=">i2", count=cnt * 3, offset=o + 12).reshape(cnt, 3).astype(np.float64)
                        m = arr.mean(axis=0)
                        j = i - i0
                        w_mean[j] = m
                        w_jit[j] = np.sqrt(((arr - m) ** 2).sum(axis=1).mean())
                        found[j] = True
                        if gyro_scale is None:
                            os_tag = pk.find(b"\xe4\x39")
                            sc_val = 65.5
                            if os_tag >= 0 and os_tag + 8 <= len(pk):
                                try:
                                    sv = struct.unpack(">f", pk[os_tag + 4:os_tag + 8])[0]
                                    if 1.0 < sv < 1e6:
                                        sc_val = sv
                                except Exception:
                                    pass
                            gyro_scale = sc_val
        if not found.any() or gyro_scale is None:
            return None

        w_mean /= gyro_scale
        w_jit /= gyro_scale

        t_grid = np.arange(r0, r1, dt_frame)
        t_pkt = starts[i0:i1][found]
        n_t = len(t_grid)
        # NOTE: n_t 与 n_pkt 不一定相等（尾部包数取整），必须新建数组而不是就地写入
        w_i = np.empty((n_t, 3), dtype=np.float64)
        for ax in range(3):
            w_i[:, ax] = np.interp(t_grid, t_pkt, w_mean[found, ax])
        w_jit_s = np.interp(t_grid, t_pkt, w_jit[found])
        w_mean = w_i

        # Bias from quietest 25% samples within range
        norms = np.sqrt((w_mean ** 2).sum(axis=1))
        q25 = np.percentile(norms, 25)
        quiet = norms <= max(q25, 0.1)
        bias = np.median(w_mean[quiet], axis=0) if quiet.any() else np.zeros(3)
        w_clean = w_mean - bias

        w_sm = np.zeros_like(w_clean)
        bw = max(3, int(round(0.2 * fps_use)))
        for ax in range(3):
            w_sm[:, ax] = _box_smooth(w_clean[:, ax], bw)

        win_net = max(2, int(round(0.5 * fps_use)))
        n_t = len(t_grid)
        csum = np.zeros((n_t + 1, 3))
        csum[1:] = np.cumsum(w_sm, axis=0) / fps_use
        half = win_net // 2
        idx_arr = np.arange(n_t)
        lo_i = np.clip(idx_arr - half, 0, n_t)
        hi_i = np.clip(idx_arr + (win_net - half), 0, n_t)
        span = np.maximum((hi_i - lo_i) / fps_use, 1e-6)
        dvec = csum[hi_i] - csum[lo_i]
        net_rate_raw = np.sqrt((dvec ** 2).sum(axis=1)) / span
        net_rate = _median_filter(net_rate_raw, max(3, int(round(0.3 * fps_use)) | 1))
        inst_rate = np.sqrt((w_sm ** 2).sum(axis=1))
        shake = _median_filter(w_jit_s, max(3, int(round(0.3 * fps_use)) | 1))

        keep = (t_grid >= t_start - 1e-6) & (t_grid <= t_end + 1e-6)
        if keep.sum() < 2:
            return None
        return dict(
            t=t_grid[keep] - t_start,
            net_rate=net_rate[keep],
            inst_rate=inst_rate[keep],
            shake=shake[keep],
            fps=fps_use,
            dur=t_end - t_start,
            gyro_scale=gyro_scale,
        )
    finally:
        os.close(fd)

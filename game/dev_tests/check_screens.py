#!/usr/bin/env python3
"""
AFU FX 截图回归检查（可选，需要 Pillow + numpy）。
用法: python check_screens.py <run_tests.ps1 的 out 目录>

检查不依赖测试运行时的内部变量，只验证像素级结果：
- 渐变遮罩方向、径向/图片遮罩的局部性（相对“全量效果参考图”归一化）
- 每层 opacity 的线性混合、multiply shader 的 alpha 混合
- 调色 desaturate、剪影颜色、描边、投影
- reset 后画面范围与基线一致、循环各阶段画面不同
"""
import os
import sys

import numpy as np
from PIL import Image

BG = np.array([48.0, 52.0, 58.0])


def main(outdir):
    fails = []
    passed = []

    def load(name):
        path = os.path.join(outdir, name + ".png")
        if not os.path.exists(path):
            raise FileNotFoundError(name + ".png")
        return Image.open(path).convert("RGB")

    def arr(name, size):
        im = load(name)
        if im.size != size:
            im = im.resize(size, Image.BILINEAR)
        return np.asarray(im, dtype=np.float64)

    def check(name, cond, detail=""):
        if cond:
            passed.append(name)
            print("PASS  screenshot:", name, detail)
        else:
            fails.append(name + " " + detail)
            print("FAIL  screenshot:", name, detail)

    base_im = load("s2_base_plain")
    size = base_im.size
    W, H = size
    base = arr("s2_base_plain", size)
    spr = np.abs(base - BG).sum(axis=2) > 12.0
    ys, xs = np.nonzero(spr)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())

    def diff(a, b=None):
        if b is None:
            b = base
        return np.abs(a - b).sum(axis=2)

    # ---- 渐变 / 径向 / 图片遮罩：相对“全量效果参考图”的归一化 alpha ----
    ref = arr("s2_mask_reference_full", size)
    ref_d = diff(ref) * spr
    valid = (ref_d > 30.0) & spr

    def ratio_map(name):
        a = arr(name, size)
        d = diff(a) * spr
        return np.where(valid, d / np.maximum(ref_d, 1.0), np.nan)

    def rmean(r, x0f, x1f, y0f, y1f, extra=None):
        sl = np.s_[int(H * y0f):int(H * y1f), int(W * x0f):int(W * x1f)]
        sub = r[sl]
        if extra is not None:
            sub = np.where(extra[sl], sub, np.nan)
        if np.all(np.isnan(sub)):
            return float("nan")
        return float(np.nanmean(sub))

    r_down = ratio_map("s2_mask_gradient_down")
    r_up = ratio_map("s2_mask_gradient_up")
    r_left = ratio_map("s2_mask_gradient_left")
    r_right = ratio_map("s2_mask_gradient_right")
    r_45 = ratio_map("s2_mask_gradient_45")
    # 以 sprite 的屏幕归一化区域 (x0..x1)/W, (y0..y1)/H 取样
    sx0, sx1 = x0 / W, x1 / W
    sy0, sy1 = y0 / H, y1 / H

    def band(frac0, frac1, axis="y"):
        if axis == "y":
            return (sx0, sx1, sy0 + (sy1 - sy0) * frac0, sy0 + (sy1 - sy0) * frac1)
        return (sx0 + (sx1 - sx0) * frac0, sx0 + (sx1 - sx0) * frac1, sy0, sy1)

    def rb(r, frac0, frac1, axis):
        f = band(frac0, frac1, axis)
        return rmean(r, f[0], f[1], f[2], f[3])

    check("gradient down (opaque top, fade bottom)", rb(r_down, 0.1, 0.35, "y") > 0.55 and rb(r_down, 0.72, 0.92, "y") < 0.4,
          "top=%.2f bottom=%.2f" % (rb(r_down, 0.1, 0.35, "y"), rb(r_down, 0.72, 0.92, "y")))
    check("gradient up (opaque bottom, fade top)", rb(r_up, 0.72, 0.92, "y") > 0.55 and rb(r_up, 0.1, 0.35, "y") < 0.4,
          "bottom=%.2f top=%.2f" % (rb(r_up, 0.72, 0.92, "y"), rb(r_up, 0.1, 0.35, "y")))
    check("gradient left (opaque right, fade left)", rb(r_left, 0.72, 0.94, "x") > 0.55 and rb(r_left, 0.06, 0.28, "x") < 0.45,
          "left=%.2f right=%.2f" % (rb(r_left, 0.06, 0.28, "x"), rb(r_left, 0.72, 0.94, "x")))
    check("gradient right (opaque left, fade right)", rb(r_right, 0.06, 0.28, "x") > 0.55 and rb(r_right, 0.72, 0.94, "x") < 0.45,
          "left=%.2f right=%.2f" % (rb(r_right, 0.06, 0.28, "x"), rb(r_right, 0.72, 0.94, "x")))
    tl = rmean(r_45, sx0 + (sx1 - sx0) * 0.05, sx0 + (sx1 - sx0) * 0.35, sy0 + (sy1 - sy0) * 0.05, sy0 + (sy1 - sy0) * 0.35)
    br = rmean(r_45, sx0 + (sx1 - sx0) * 0.62, sx0 + (sx1 - sx0) * 0.92, sy0 + (sy1 - sy0) * 0.62, sy0 + (sy1 - sy0) * 0.92)
    check("gradient 45deg (top-left stronger than bottom-right)", tl > 0.55 and br < 0.5, "tl=%.2f br=%.2f" % (tl, br))

    r_rad = ratio_map("s2_mask_radial")
    # 径向遮罩坐标相对虚拟屏幕画布（1920x1080 归一化）：radial:0.5,0.35
    center = rmean(r_rad, 0.48, 0.52, 0.32, 0.38)
    bottom = rmean(r_rad, sx0, sx1, 0.8, 0.95)
    check("radial mask centered and fades outward", center > 0.6 and bottom < 0.35, "center=%.2f bottom=%.2f" % (center, bottom))

    r_rad2 = ratio_map("s2_mask_radial_small")
    mean_small = float(np.nanmean(r_rad2))
    cx2, cy2 = sx0 + (sx1 - sx0) * 0.5, sy0 + (sy1 - sy0) * 0.5
    center2 = rmean(r_rad2, cx2 - 0.02, cx2 + 0.02, cy2 - 0.03, cy2 + 0.03)
    check("small radial mask covers little area", mean_small < 0.35 and center2 > 0.45,
          "mean=%.2f center=%.2f" % (mean_small, center2))

    r_img = ratio_map("s2_mask_image")
    strong_img = int((np.nan_to_num(r_img, nan=0.0) > 0.5).sum())
    check("image mask limits effect to small region", strong_img < spr.sum() * 0.03 and strong_img > 200,
          "strong=%d sprite=%d" % (strong_img, int(spr.sum())))

    # ---- opacity / multiply ----
    full = arr("s2_multiply_full", size)
    half = arr("s2_multiply_half", size)
    full_diff = diff(full) * spr
    half_diff = diff(half) * spr
    m_full = full_diff.sum() / spr.sum()
    m_half = half_diff.sum() / spr.sum()
    check("opacity=0.5 multiply lies between base and full", 0.35 * m_full < m_half < 0.68 * m_full, "half=%.2f full=%.2f" % (m_half, m_full))
    exp_half = base * 0.5 + full * 0.5
    err_half = (np.abs(half - exp_half).sum(axis=2) * spr).sum() / spr.sum()
    check("multiply alpha blend matches linear mix", err_half < 4.0, "err=%.2f" % err_half)

    op = arr("s2_opacity_045", size)
    op_diff = diff(op) * spr
    check("static opacity 0.45 changed sprite", op_diff.sum() / spr.sum() > 0.5)

    # ---- 调色 ----
    def mean_chroma(a):
        sub = a[spr]
        return float((sub.max(axis=1) - sub.min(axis=1)).mean())

    desat = arr("s2_adjust_desat", size)
    check("saturation=0 adjustment is grayscale", mean_chroma(desat) < 2.0 and mean_chroma(desat) < mean_chroma(base) * 0.4,
          "desat=%.2f base=%.2f" % (mean_chroma(desat), mean_chroma(base)))

    # ---- 剪影 / 描边 / 投影 ----
    sil = arr("s2_silhouette", size)
    inner = spr.copy()
    inner[: y0 + 8] = False
    inner[y1 - 8:] = False
    inner[:, : x0 + 8] = False
    inner[:, x1 - 8:] = False
    target = np.array([32.0, 16.0, 24.0])
    # 新演示素材是半透明抗锯齿较软的矢量图形；内部颜色与目标的差值约 8~20（alpha 略 <1
    # 时与背景混合会抬高几级），用 24 的合计容差仍能排除“不是纯色剪影”的失败情况。
    frac = (np.abs(sil - target).sum(axis=2) <= 24.0)[inner].mean()
    check("silhouette uses solid color inside alpha", frac > 0.9, "frac=%.3f" % frac)

    def bright_outside(a):
        outside = ~spr
        return int(((a.min(axis=2) > 180.0) & outside).sum())

    out = arr("s2_outline", size)
    check("outline adds bright pixels outside silhouette", bright_outside(out) > 500, "count=%d" % bright_outside(out))
    out2 = arr("smoke_outline", size)
    check("smoke outline adds bright pixels outside silhouette", bright_outside(out2) > 500, "count=%d" % bright_outside(out2))

    def dark_outside(a):
        outside = ~spr
        lum = a.sum(axis=2)
        return int(((lum < BG.sum() - 15.0) & outside).sum())

    sh = arr("smoke_shadow", size)
    check("shadow darkens pixels outside silhouette", dark_outside(sh) > 1000, "count=%d" % dark_outside(sh))

    # ---- reset 后与基线对齐 ----
    rst = arr("core_reset_with_blend", size)
    m = np.abs(rst - BG).sum(axis=2) > 12.0
    ys2, xs2 = np.nonzero(m)
    if len(xs2):
        bx0, bx1, by0, by1 = int(xs2.min()), int(xs2.max()), int(ys2.min()), int(ys2.max())
        ok = max(abs(bx0 - x0), abs(bx1 - x1), abs(by0 - y0), abs(by1 - y1)) <= 14
        check("reset with blend restores baseline bounds", ok, "base=(%d,%d,%d,%d) reset=(%d,%d,%d,%d)" % (x0, y0, x1, y1, bx0, by0, bx1, by1))
    else:
        check("reset with blend restores baseline bounds", False, "empty screenshot")

    # ---- 循环画面确实变化 ----
    cyc = [arr(n, size) for n in ("s3_cycle_a", "s3_cycle_b", "s3_cycle_c")]
    d_ab = float(np.abs(cyc[0] - cyc[1]).mean())
    d_bc = float(np.abs(cyc[1] - cyc[2]).mean())
    check("afufx_loop cycle frames differ", max(d_ab, d_bc) > 1.0, "d_ab=%.2f d_bc=%.2f" % (d_ab, d_bc))
    check("cycle stop leaves a rendered preset", os.path.exists(os.path.join(outdir, "s3_cycle_stop.png")))

    # ---- 回归：满强度 multiply 满层（无透明度）边缘不能比正确结果更亮 ----
    # 用同一立绘在深/白两种背景上的截图反解每个像素的 alpha，再算正确的 multiply 输出对照。
    try:
        dim = load("edge_base_dark")
        esize = dim.size
        D = arr("edge_base_dark", esize)
        Wt = arr("edge_base_white", esize)
        Am = arr("edge_multiply", esize)
        bgd = np.array([48.0, 52.0, 58.0])
        bgw = np.array([255.0, 255.0, 255.0])
        den = bgw - bgd
        # over 合成：W - D = (bgw - bgd) * (1 - alpha)
        alpha = 1.0 - ((Wt - D) / den).mean(axis=2)
        alpha = np.clip(alpha, 0.0, 1.0)
        a3 = alpha[..., None]
        C = np.where(a3 > 1e-3, (D - bgd * (1.0 - a3)) / np.maximum(a3, 1e-3), 0.0)
        col = np.array([0x2f, 0x25, 0x1e]) / 255.0
        expected = bgd * (1.0 - a3) + a3 * C * col
        err = np.abs(Am - expected).sum(axis=2)
        band = (alpha > 0.05) & (alpha < 0.95) & (np.abs(Wt - D).sum(axis=2) > 5)
        inner = alpha > 0.97
        edge_err = float(err[band].mean()) if band.any() else 999.0
        edge_p99 = float(np.percentile(err[band], 99)) if band.any() else 999.0
        inner_err = float(err[inner].mean()) if inner.any() else 999.0
        check("multiply full has no bright anti-aliased edge",
              int(band.sum()) > 500 and edge_err < 8.0 and edge_p99 < 30.0 and inner_err < 6.0,
              "edge mean=%.2f p99=%.2f inner=%.2f band=%d" % (edge_err, edge_p99, inner_err, int(band.sum())))
        # screen 模式在 sprite alpha=0 的画布区域必须保持背景（不能被 screen RGB 泄漏铺满）
        S = arr("edge_screen", esize)
        outside = np.abs(D - bgd).sum(axis=2) < 1.0
        # 排除 sprite 轮廓外 6px 的抗锯齿/缩放插值过渡带（直接画原图与画合成层的
        # 重采样在 alpha≈0 的最外圈会有极小差异，不属于“screen 泄漏铺满画布”）。
        near = alpha > 0.02
        dil = near.copy()
        for dy in (-6, -3, 0, 3, 6):
            for dx in (-6, -3, 0, 3, 6):
                dil |= np.roll(near, (dy, dx), (0, 1))
        outside_far = outside & (~dil)
        leak = np.abs(S - bgd).sum(axis=2)
        leak_max = float(leak[outside_far].max()) if outside_far.any() else 999.0
        leak_cnt = int((leak[outside_far] > 8.0).sum())
        inside = alpha > 0.97
        changed = float(np.abs(S - D).sum(axis=2)[inside].mean()) if inside.any() else 0.0
        check("screen blend full is clipped to sprite alpha (no canvas leak)",
              int(outside_far.sum()) > 100000 and leak_max <= 4.0 and leak_cnt == 0 and changed > 5.0,
              "far leak max=%.2f count=%d inside change=%.2f far=%d" % (leak_max, leak_cnt, changed, int(outside_far.sum())))
    except FileNotFoundError as e:
        check("multiply full has no bright anti-aliased edge", False, "missing screenshots: %s" % e)

    print("")
    print("screenshot checks: %d passed, %d failed" % (len(passed), len(fails)))
    return 0 if not fails else 1


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: python check_screens.py <outdir>")
        sys.exit(2)
    sys.exit(main(sys.argv[1]))

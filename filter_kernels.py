"""Shared compiled sequential kernels; dependent pixels are never parallelized."""
import numpy as np
from numba import njit


@njit(cache=True)
def scan_kernel(xp, original, available, h, w, p, row_reverse, col_reverse,
                original_window):
    reliability = np.ones((h, w), dtype=np.float64)
    values = np.empty((2 * p + 1) ** 2, dtype=np.float64)
    for ri in range(h):
        i = h - 1 - ri if row_reverse else ri
        for cj in range(w):
            j = w - 1 - cj if col_reverse else cj
            pi, pj = i + p, j + p
            if original[pi, pj]:
                continue
            chosen = p
            for radius in range(1, p + 1):
                found = False
                for u in range(pi - radius, pi + radius + 1):
                    for v in range(pj - radius, pj + radius + 1):
                        if original_window:
                            found = found or original[u, v]
                        else:
                            found = found or available[u, v]
                if found:
                    chosen = radius
                    break
            count, clean_count = 0, 0
            for u in range(pi - chosen, pi + chosen + 1):
                for v in range(pj - chosen, pj + chosen + 1):
                    clean_count += int(original[u, v])
                    if available[u, v]:
                        values[count] = xp[u, v]
                        count += 1
            if count == 0:
                for u in range(pi - chosen, pi + chosen + 1):
                    for v in range(pj - chosen, pj + chosen + 1):
                        values[count] = xp[u, v]
                        count += 1
            xp[pi, pj] = int(np.rint(np.median(values[:count])))
            available[pi, pj] = True
            reliability[i, j] = clean_count / ((2 * chosen + 1) ** 2)
    return xp[p:p + h, p:p + w].copy(), reliability


@njit(cache=True)
def refinement_sweep(xp, rp, clean, eligible, spatial, delta, power, reverse):
    """Gauss-Seidel sweep: later pixels see earlier image/reliability updates."""
    h, w = clean.shape
    changed = 0
    values = np.empty(8, dtype=np.float64)
    weights = np.empty(8, dtype=np.float64)
    for ri in range(h):
        i = h - 1 - ri if reverse else ri
        for cj in range(w):
            j = w - 1 - cj if reverse else cj
            if clean[i, j] or not eligible[i, j]:
                continue
            pi, pj = i + 1, j + 1
            count, support = 0, 0.0
            for dy in range(-1, 2):
                for dx in range(-1, 2):
                    if dy == 0 and dx == 0:
                        continue
                    if i + dy < 0 or i + dy >= h or j + dx < 0 or j + dx >= w:
                        continue
                    value = xp[pi + dy, pj + dx]
                    if value <= 0 or value >= 255:
                        continue
                    r = rp[pi + dy, pj + dx]
                    values[count] = value
                    weights[count] = max(0.05, r) ** power * spatial[dy + 1, dx + 1]
                    support += r
                    count += 1
            if count == 0:
                continue
            for k in range(1, count):
                value, weight = values[k], weights[k]
                l = k - 1
                while l >= 0 and values[l] > value:
                    values[l + 1], weights[l + 1] = values[l], weights[l]
                    l -= 1
                values[l + 1], weights[l + 1] = value, weight
            half = 0.5 * np.sum(weights[:count])
            cumulative, value = 0.0, values[count - 1]
            for k in range(count):
                cumulative += weights[k]
                if cumulative >= half:
                    value = values[k]
                    break
            if abs(value - xp[pi, pj]) > delta:
                xp[pi, pj] = int(np.rint(value))
                rp[pi, pj] = max(rp[pi, pj], min(0.95, support / count))
                changed += 1
    return changed

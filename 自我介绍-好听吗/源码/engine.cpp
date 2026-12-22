// 字的渲染器。画面里几乎所有东西都是字形贴片：一帧几万个，带深度、带各向异性采样。
// 缓冲区一律是线性光、预乘 alpha 的 RGBA float32。
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <immintrin.h>
#include <vector>
#define API extern "C"

static inline float clampf(float v, float a, float b) { return v < a ? a : (v > b ? b : v); }

static inline void blend(float *d, __m128 c, float a, int mode) {
    __m128 D = _mm_loadu_ps(d);
    if (mode == 1) {                                             // 加光
        _mm_storeu_ps(d, _mm_add_ps(D, _mm_mul_ps(_mm_blend_ps(c, _mm_setzero_ps(), 8), _mm_set1_ps(a))));
    } else if (mode == 2) {                                      // 正片叠底（影子、墨）
        __m128 one = _mm_set1_ps(1.f);
        __m128 m = _mm_sub_ps(one, _mm_mul_ps(_mm_set1_ps(a), _mm_sub_ps(one, c)));
        _mm_storeu_ps(d, _mm_mul_ps(D, _mm_blend_ps(m, one, 8)));
    } else {                                                     // 覆盖
        __m128 A = _mm_set1_ps(a);
        __m128 src = _mm_mul_ps(_mm_blend_ps(c, _mm_set1_ps(1.f), 8), A);
        _mm_storeu_ps(d, _mm_add_ps(src, _mm_mul_ps(D, _mm_sub_ps(_mm_set1_ps(1.f), A))));
    }
}

struct Mip { const uint8_t *p; int dim; };

static inline float tap(const Mip &m, float s, float t) {        // s,t in [-1,1]，双线性
    float fx = clampf((s * .5f + .5f) * m.dim - .5f, 0.f, m.dim - 1.001f);
    float fy = clampf((t * .5f + .5f) * m.dim - .5f, 0.f, m.dim - 1.001f);
    int ix = (int)fx, iy = (int)fy;
    float ax = fx - ix, ay = fy - iy;
    if (m.dim < 2) return m.p[0];
    const uint8_t *q = m.p + iy * m.dim + ix;
    float a = q[0] + (q[1] - q[0]) * ax, b = q[m.dim] + (q[m.dim + 1] - q[m.dim]) * ax;
    return a + (b - a) * ay;
}

// 字形贴片。q: 每个 6 个数 (中心 x,y, 半轴 u, 半轴 v)；col: 每个 4 个数；iz: 1/深度，可空
API void draw_sprites(float *buf, int W, int H, const float *zbuf, const uint8_t *atlas, int S, int L, int64_t stride,
                      int n, const int32_t *gid, const float *q, const float *col, const float *iz, float zbias,
                      float lodbias, int mode, float gamma) {
    int off[16], dim[16];
    for (int l = 0, o = 0; l < L; l++) { dim[l] = S >> l; off[l] = o; o += dim[l] * dim[l]; }
    float lut[257];
    for (int i = 0; i < 257; i++) lut[i] = powf(std::min(i, 255) / 255.f, gamma);
    for (int i = 0; i < n; i++) {
        if (gid[i] < 0) continue;
        const float *Q = q + i * 6, *C = col + i * 4;
        float ca = C[3];
        if (ca <= .002f) continue;
        float cx = Q[0], cy = Q[1], ux = Q[2], uy = Q[3], vx = Q[4], vy = Q[5];
        float ex = fabsf(ux) + fabsf(vx), ey = fabsf(uy) + fabsf(vy);
        if (!(cx + ex > 0 && cx - ex < W && cy + ey > 0 && cy - ey < H) || ex > 20000) continue;
        float det = ux * vy - uy * vx;
        const uint8_t *base = atlas + stride * gid[i];
        if (fabsf(det) < .09f) {                                 // 小到只剩一个点
            int x = (int)floorf(cx), y = (int)floorf(cy);
            if (x < 0 || y < 0 || x >= W || y >= H) continue;
            if (zbuf && iz && iz[i] * (1 + zbias) < zbuf[y * W + x]) continue;
            float m = base[off[L - 1]] / 255.f * std::min(1.f, 4 * fabsf(det)) * ca;
            blend(buf + (y * W + x) * 4, _mm_loadu_ps(C), m, mode);
            continue;
        }
        float inv = 1.f / det;
        float dsx = vy * inv, dsy = -vx * inv, dtx = -uy * inv, dty = ux * inv;
        float rs = .5f * S * sqrtf(dsx * dsx + dsy * dsy), rt = .5f * S * sqrtf(dtx * dtx + dty * dty);
        float hi = std::max(rs, rt), lo = std::max(1e-3f, std::min(rs, rt));
        int N = 1;
        if (hi > 1.2f && hi / lo > 1.6f) N = std::min(5, (int)ceilf(hi / lo));
        float lod = clampf(log2f(std::max(hi / N, lo)) + lodbias, 0.f, L - 1.001f);
        int l0 = (int)lod;
        float lf = lod - l0;
        Mip m0{base + off[l0], dim[l0]}, m1{base + off[l0 + 1], dim[l0 + 1]};
        bool alongS = rs >= rt;
        float foot = alongS ? sqrtf(dsx * dsx + dsy * dsy) : sqrtf(dtx * dtx + dty * dty);
        __m128 cc = _mm_loadu_ps(C);
        int y0 = std::max(0, (int)floorf(cy - ey)), y1 = std::min(H - 1, (int)ceilf(cy + ey));
        for (int y = y0; y <= y1; y++) {
            float py = y + .5f - cy;
            // 这一行里 |s|<=1 且 |t|<=1 的范围
            float xa = -1e9f, xb = 1e9f;
            float b0 = py * dsy, b1 = py * dty;
            if (fabsf(dsx) > 1e-9f) { float a = (-1 - b0) / dsx, b = (1 - b0) / dsx; xa = std::max(xa, std::min(a, b)); xb = std::min(xb, std::max(a, b)); }
            else if (fabsf(b0) > 1) continue;
            if (fabsf(dtx) > 1e-9f) { float a = (-1 - b1) / dtx, b = (1 - b1) / dtx; xa = std::max(xa, std::min(a, b)); xb = std::min(xb, std::max(a, b)); }
            else if (fabsf(b1) > 1) continue;
            int x0 = std::max(0, (int)ceilf(cx + xa - .5f)), x1 = std::min(W - 1, (int)floorf(cx + xb - .5f));
            float *d = buf + (int64_t)(y * W + x0) * 4;
            const float *zr = zbuf ? zbuf + (int64_t)y * W : nullptr;
            float px = x0 + .5f - cx;
            float s = px * dsx + b0, t = px * dtx + b1;
            for (int x = x0; x <= x1; x++, d += 4, s += dsx, t += dtx) {
                if (zr && iz && iz[i] * (1 + zbias) < zr[x]) continue;
                float v = 0;
                if (N == 1) {
                    v = tap(m0, s, t);
                    if (lf > .02f) v += (tap(m1, s, t) - v) * lf;
                } else {
                    for (int k = 0; k < N; k++) {
                        float o = ((k + .5f) / N - .5f) * foot;
                        float S1 = alongS ? s + o : s, T1 = alongS ? t : t + o;
                        float a = tap(m0, S1, T1);
                        if (lf > .02f) a += (tap(m1, S1, T1) - a) * lf;
                        v += a;
                    }
                    v /= N;
                }
                if (v < .6f) continue;
                int iv = (int)v;
                float a = (lut[iv] + (lut[iv + 1] - lut[iv]) * (v - iv)) * ca;
                blend(d, cc, a, mode);
            }
        }
    }
}

// 变粗细的笔画（折线）。先在一张覆盖率草稿上取最大值，再一次性上色，接头处不会变深。
// soft<=0 是抗锯齿的实边，soft>0 是那么宽的高斯晕。
API void draw_strokes(float *buf, int W, int H, int n, const int32_t *start, const float *pts, const float *col,
                      const float *soft, int mode) {
    static thread_local std::vector<float> cov;
    if ((int)cov.size() < W * H) cov.assign((size_t)W * H, 0.f);
    for (int i = 0; i < n; i++) {
        int a = start[i], b = start[i + 1];
        const float *C = col + i * 4;
        if (b - a < 1 || C[3] <= .001f) continue;
        float sf = soft[i];
        int X0 = W, X1 = -1, Y0 = H, Y1 = -1;
        for (int k = a; k < std::max(b - 1, a + 1); k++) {
            const float *P = pts + k * 3, *Q = pts + std::min(k + 1, b - 1) * 3;
            float ext = std::max(P[2], Q[2]) + (sf > 0 ? sf * 2.6f : 1.f);
            int x0 = std::max(0, (int)floorf(std::min(P[0], Q[0]) - ext)), x1 = std::min(W - 1, (int)ceilf(std::max(P[0], Q[0]) + ext));
            int y0 = std::max(0, (int)floorf(std::min(P[1], Q[1]) - ext)), y1 = std::min(H - 1, (int)ceilf(std::max(P[1], Q[1]) + ext));
            if (x0 > x1 || y0 > y1) continue;
            X0 = std::min(X0, x0); X1 = std::max(X1, x1); Y0 = std::min(Y0, y0); Y1 = std::max(Y1, y1);
            float dx = Q[0] - P[0], dy = Q[1] - P[1], L2 = dx * dx + dy * dy, il = L2 > 1e-9f ? 1.f / L2 : 0.f, dr = Q[2] - P[2];
            for (int y = y0; y <= y1; y++) {
                float *c = cov.data() + (int64_t)y * W;
                for (int x = x0; x <= x1; x++) {
                    float px = x + .5f - P[0], py = y + .5f - P[1];
                    float t = clampf((px * dx + py * dy) * il, 0.f, 1.f);
                    float ex = px - t * dx, ey = py - t * dy;
                    float d = sqrtf(ex * ex + ey * ey) - (P[2] + t * dr);
                    float v;
                    if (sf > 0) { v = d <= 0 ? 1.f : expf(-(d * d) / (sf * sf)); if (v < .004f) v = 0; }
                    else {
                        v = clampf(.5f - d, 0.f, 1.f);
                        float r = P[2] + t * dr;
                        if (r < .5f) v *= clampf(r * 2, 0.f, 1.f);
                    }
                    if (v > c[x]) c[x] = v;
                }
            }
        }
        __m128 cc = _mm_loadu_ps(C);
        for (int y = Y0; y <= Y1; y++) {
            float *c = cov.data() + (int64_t)y * W, *d = buf + (int64_t)y * W * 4;
            for (int x = X0; x <= X1; x++)
                if (c[x] > 0) { blend(d + x * 4, cc, c[x] * C[3], mode); c[x] = 0; }
        }
    }
}

// 圆角矩形。r: 每个 5 个数 (cx, cy, 半宽, 半高, 圆角)；soft 同上
API void draw_rrects(float *buf, int W, int H, int n, const float *r, const float *col, const float *soft, int mode) {
    for (int i = 0; i < n; i++) {
        const float *R = r + i * 5, *C = col + i * 4;
        if (C[3] <= .001f || R[2] <= 0 || R[3] <= 0) continue;
        float sf = soft[i], ext = sf > 0 ? sf * 2.6f : 1.f;
        int x0 = std::max(0, (int)floorf(R[0] - R[2] - ext)), x1 = std::min(W - 1, (int)ceilf(R[0] + R[2] + ext));
        int y0 = std::max(0, (int)floorf(R[1] - R[3] - ext)), y1 = std::min(H - 1, (int)ceilf(R[1] + R[3] + ext));
        float rad = std::min(R[4], std::min(R[2], R[3]));
        __m128 cc = _mm_loadu_ps(C);
        for (int y = y0; y <= y1; y++) {
            float *d = buf + (int64_t)(y * W + x0) * 4;
            float qy = fabsf(y + .5f - R[1]) - R[3] + rad;
            for (int x = x0; x <= x1; x++, d += 4) {
                float qx = fabsf(x + .5f - R[0]) - R[2] + rad;
                float mx = std::max(qx, 0.f), my = std::max(qy, 0.f);
                float D = sqrtf(mx * mx + my * my) + std::min(std::max(qx, qy), 0.f) - rad;
                float v = sf > 0 ? (D <= 0 ? 1.f : expf(-(D * D) / (sf * sf))) : clampf(.5f - D, 0.f, 1.f);
                if (v > .003f) blend(d, cc, v * C[3], mode);
            }
        }
    }
}

// 高度场网格：R 行 C 列顶点，带 1/深度，写颜色和深度缓冲
API void draw_grid(float *buf, float *zbuf, int W, int H, int R, int C, const float *sx, const float *sy, const float *iz,
                   const float *rgb) {
    auto tri = [&](int a, int b, int c) {
        if (iz[a] <= 0 || iz[b] <= 0 || iz[c] <= 0) return;
        float x0 = sx[a], y0 = sy[a], x1 = sx[b], y1 = sy[b], x2 = sx[c], y2 = sy[c];
        float ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0);
        if (fabsf(ar) < 1e-7f) return;
        int X0 = std::max(0, (int)ceilf(std::min({x0, x1, x2}) - .5f)), X1 = std::min(W - 1, (int)floorf(std::max({x0, x1, x2}) - .5f));
        int Y0 = std::max(0, (int)ceilf(std::min({y0, y1, y2}) - .5f)), Y1 = std::min(H - 1, (int)floorf(std::max({y0, y1, y2}) - .5f));
        float inv = 1.f / ar;
        float e = -1e-4f;
        for (int y = Y0; y <= Y1; y++)
            for (int x = X0; x <= X1; x++) {
                float px = x + .5f, py = y + .5f;
                float w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) * inv;
                float w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) * inv;
                float w2 = 1.f - w0 - w1;
                if (w0 < e || w1 < e || w2 < e) continue;
                float z = w0 * iz[a] + w1 * iz[b] + w2 * iz[c];
                int64_t k = (int64_t)y * W + x;
                if (z <= zbuf[k]) continue;
                zbuf[k] = z;
                float *d = buf + k * 4;
                for (int j = 0; j < 3; j++) d[j] = w0 * rgb[a * 3 + j] + w1 * rgb[b * 3 + j] + w2 * rgb[c * 3 + j];
                d[3] = 1.f;
            }
    };
    for (int r = 0; r + 1 < R; r++)
        for (int c = 0; c + 1 < C; c++) {
            int a = r * C + c;
            tri(a, a + 1, a + C);
            tri(a + 1, a + C + 1, a + C);
        }
}

// 收尾：暗角、肩部压缩、线性 -> sRGB、抖动，写成 8 位
API void finish(const float *buf, int W, int H, uint8_t *out, float exposure, float vig, uint32_t seed, float grain) {
    static float lut[4097];
    static bool ok = false;
    if (!ok) {
        for (int i = 0; i <= 4096; i++) {
            float v = i / 4096.f;
            lut[i] = 255.f * (v <= .0031308f ? 12.92f * v : 1.055f * powf(v, 1 / 2.4f) - .055f);
        }
        ok = true;
    }
    uint32_t st = seed * 747796405u + 2891336453u;
    auto rnd = [&]() { st ^= st << 13; st ^= st >> 17; st ^= st << 5; return (st & 0xFFFFFF) * (1.f / 16777216.f); };
    float cx = W * .5f, cy = H * .5f, ir = 1.f / (cx * cx + cy * cy);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            const float *s = buf + (int64_t)(y * W + x) * 4;
            uint8_t *o = out + (int64_t)(y * W + x) * 3;
            float r2 = ((x - cx) * (x - cx) + (y - cy) * (y - cy)) * ir;
            float g = exposure * (1.f - vig * r2 * r2);
            float c[3] = {std::max(0.f, s[0] * g), std::max(0.f, s[1] * g), std::max(0.f, s[2] * g)};
            float mx = std::max(c[0], std::max(c[1], c[2]));
            if (mx > .92f) {                                     // 高光慢慢压上去，并略微往白里走
                float nm = .92f + .08f * (1.f - expf(-(mx - .92f) / .40f));
                float k = nm / mx, w = clampf((mx - 1.f) * .22f, 0.f, .75f);
                for (float &v : c) v = v * k * (1 - w) + nm * w;
            }
            float nz = (rnd() + rnd() - 1.f) * grain;
            for (int j = 0; j < 3; j++) {
                float f = clampf(c[j], 0.f, 1.f) * 4096.f;
                int i = std::min(4095, (int)f);
                float v = lut[i] + (lut[i + 1] - lut[i]) * (f - i) + nz + rnd() + rnd() - 1.f + .5f;
                o[j] = (uint8_t)clampf(v, 0.f, 255.f);
            }
        }
}

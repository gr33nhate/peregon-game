// Offline ray marcher for figures and weapons: a list of soft shapes, one lamp by the viewer, one behind. Called by art/models.py.
#include <math.h>
typedef struct { int type, op, mat; float k, c[3], r[9], s[3], e; } Shape; // 0 ellipsoid, 1 cone with round ends (c, s = ends; e, k2 radii), 2 box, 3 cylinder along local z
typedef struct { float albedo, gloss, amp, freq, stretch, glow; } Skin;
typedef struct { float x, y, z; } V;
static V v(float a, float b, float c) { V q = { a, b, c }; return q; }
static V add(V a, V b, float t) { return v(a.x + b.x * t, a.y + b.y * t, a.z + b.z * t); }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V unit(V a) { float l = sqrtf(dot(a, a)) + 1e-12f; return v(a.x / l, a.y / l, a.z / l); }
static float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static float hash(int x, int y, int z) { unsigned h = x * 374761393u + y * 668265263u + z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffff) / 65535.f; }
static float noise(V p) {
  int x = (int)floorf(p.x), y = (int)floorf(p.y), z = (int)floorf(p.z); float a = p.x - x, b = p.y - y, c = p.z - z, r = 0;
  a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); c = c * c * (3 - 2 * c);
  for (int i = 0; i < 8; i++) r += hash(x + (i & 1), y + (i >> 1 & 1), z + (i >> 2)) * ((i & 1) ? a : 1 - a) * ((i & 2) ? b : 1 - b) * ((i & 4) ? c : 1 - c);
  return r;
}
static float shape(const Shape *q, V p) {
  if (q->type == 1) {
    V a = v(q->c[0], q->c[1], q->c[2]), ba = v(q->s[0] - a.x, q->s[1] - a.y, q->s[2] - a.z), pa = add(p, a, -1);
    float h = clampf(dot(pa, ba) / (dot(ba, ba) + 1e-9f), 0, 1); V w = add(pa, ba, -h);
    return sqrtf(dot(w, w)) - (q->e * (1 - h) + q->r[0] * h);
  }
  V d = v(p.x - q->c[0], p.y - q->c[1], p.z - q->c[2]);
  V l = v(d.x * q->r[0] + d.y * q->r[1] + d.z * q->r[2], d.x * q->r[3] + d.y * q->r[4] + d.z * q->r[5], d.x * q->r[6] + d.y * q->r[7] + d.z * q->r[8]);
  if (q->type == 0) {
    V a = v(l.x / q->s[0], l.y / q->s[1], l.z / q->s[2]), b = v(a.x / q->s[0], a.y / q->s[1], a.z / q->s[2]);
    float k = sqrtf(dot(a, a)), g = sqrtf(dot(b, b)); return k < 1e-4f ? -q->s[0] : k * (k - 1) / g;
  }
  if (q->type == 2) {
    V a = v(fabsf(l.x) - q->s[0] + q->e, fabsf(l.y) - q->s[1] + q->e, fabsf(l.z) - q->s[2] + q->e), b = v(fmaxf(a.x, 0), fmaxf(a.y, 0), fmaxf(a.z, 0));
    return sqrtf(dot(b, b)) + fminf(fmaxf(a.x, fmaxf(a.y, a.z)), 0) - q->e;
  }
  float r = sqrtf(l.x * l.x + l.y * l.y) - q->s[0] + q->e, h = fabsf(l.z) - q->s[2] + q->e, x = fmaxf(r, 0), y = fmaxf(h, 0);
  return sqrtf(x * x + y * y) + fminf(fmaxf(r, h), 0) - q->e;
}
static float field(const Shape *s, int n, const Skin *m, V p, int *mat, int *id, int fine) {
  float d = 1e9f; int bm = 0, bi = 0;
  for (int i = 0; i < n; i++) {
    float e = shape(s + i, p), k = s[i].k;
    if (s[i].op) { if (-e > d) { d = -e; bm = s[i].mat; bi = i; } continue; }
    if (e < d) { bm = s[i].mat; bi = i; }
    if (k > 0 && d < 1e8f) { float h = fmaxf(k - fabsf(d - e), 0) / k; d = fminf(d, e) - h * h * k * .25f; } else d = fminf(d, e);
  }
  if (mat) *mat = bm;
  if (id) *id = bi;
  const Skin *q = m + bm;
  if (fine && q->amp > 0 && d < q->amp * 4) { V w = v(p.x * q->freq, p.y * q->freq * q->stretch, p.z * q->freq); d += q->amp * (noise(w) + .5f * noise(v(w.x * 2.1f, w.y * 2.1f, w.z * 2.1f)) - .75f); }
  return d;
}
// cam, right, up, fwd: vectors; f: focal length in pixels (0: parallel rays, then zoom = pixels per unit); unit: size of the model for the steps
void sculpt(const Shape *s, int n, const Skin *m, const float *cam, const float *R, const float *U, const float *F, float f, float zoom, int w, int h, float far, float unit_,
            const float *lamp, const float *back, float *lum, unsigned char *mask, float *depth, int *ids) {
  V O = v(cam[0], cam[1], cam[2]), r = v(R[0], R[1], R[2]), u = v(U[0], U[1], U[2]), fw = v(F[0], F[1], F[2]), L0 = v(lamp[0], lamp[1], lamp[2]), B = unit(v(back[0], back[1], back[2]));
  float eps = unit_ * .0006f;
#pragma omp parallel for
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
    float sx = x + .5f - w * .5f, sy = h * .5f - y - .5f; V o = O, d = fw; int i = y * w + x;
    if (f > 0) d = unit(add(add(fw, r, sx / f), u, sy / f)); else o = add(add(O, r, sx / zoom), u, sy / zoom);
    float t = 0; int hit = 0, mt = 0, id = 0; lum[i] = 0; mask[i] = 0; depth[i] = 1e6f; ids[i] = -1;
    for (int k = 0; k < 220 && t < far; k++) { float e = field(s, n, m, add(o, d, t), &mt, &id, 1); if (e < eps) { hit = 1; break; } t += e * .7f; }
    if (!hit) continue;
    V p = add(o, d, t); float q = eps * 1.5f;
    V N = unit(v(field(s, n, m, add(p, v(1, 0, 0), q), 0, 0, 1) - field(s, n, m, add(p, v(1, 0, 0), -q), 0, 0, 1), field(s, n, m, add(p, v(0, 1, 0), q), 0, 0, 1) - field(s, n, m, add(p, v(0, 1, 0), -q), 0, 0, 1),
                 field(s, n, m, add(p, v(0, 0, 1), q), 0, 0, 1) - field(s, n, m, add(p, v(0, 0, 1), -q), 0, 0, 1)));
    float ao = 1; for (int k = 1; k < 6; k++) { float a = unit_ * .012f * k * k * .5f; ao -= (a - field(s, n, m, add(p, N, a), 0, 0, 0)) / (a * (1 << k)) * .9f; } ao = clampf(ao, .12f, 1);
    V l = add(L0, p, -1); float far2 = sqrtf(dot(l, l)); l = unit(l);
    float sh = 1; for (float a = unit_ * .01f; a < far2 && a < unit_; ) { float e = field(s, n, m, add(p, l, a), 0, 0, 0); if (e < eps) { sh = 0; break; } sh = fminf(sh, 10 * e / a); a += fmaxf(e, unit_ * .004f); }
    const Skin *k = m + mt; V hv = unit(add(l, d, -1));
    float c = fmaxf(dot(N, l), 0) * (.25f + .75f * sh), sp = powf(fmaxf(dot(N, hv), 0), 36) * k->gloss * sh, rim = powf(1 - fmaxf(-dot(N, d), 0), 3) * fmaxf(dot(N, B) + .35f, 0);
    lum[i] = k->glow + k->albedo * ao * (.10f + .95f * c + .7f * rim) + sp; mask[i] = 1; depth[i] = t; ids[i] = id;
  }
}

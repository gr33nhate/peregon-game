// Offline ray tracer for the pre-rendered views. Built and called by art/render.py.
#include <math.h>
#include <string.h>
typedef struct { int type, mat; float a[7]; } Prim;     // 0 wall quad, 1 box, 2 cylinder
typedef struct { int tex; float albedo, emit, gloss; } Mat;
typedef struct { float x, y, z, power, range, near, fade; } Light;
typedef struct {
  const Prim *p; int np; const Mat *m; const unsigned char *tex; int ts;
  const char *grid; int gw, gh; const unsigned char *floor_mat, *ceil_mat; float H;
} Scene;
typedef struct { float t; int prim, mat, face; float n[3], u, v; } Hit;
#define EPS 1e-4f

static int solid(const Scene *s, int x, int y) {
  return x < 0 || y < 0 || x >= s->gw || y >= s->gh || s->grid[y * s->gw + x] == '#';
}
static int box(const float *o, const float *d, const float *a, Hit *h, float tmin) {
  float t0 = -1e9f, t1 = 1e9f; int ax = 0;
  for (int i = 0; i < 3; i++) {
    float inv = 1.f / (fabsf(d[i]) < 1e-9f ? 1e-9f : d[i]);
    float p = (a[i] - o[i]) * inv, q = (a[i + 3] - o[i]) * inv;
    if (p > q) { float w = p; p = q; q = w; }
    if (p > t0) { t0 = p; ax = i; }
    if (q < t1) t1 = q;
  }
  if (t0 > t1 || t0 < tmin || t0 >= h->t) return 0;
  h->t = t0; h->n[0] = h->n[1] = h->n[2] = 0; h->n[ax] = d[ax] > 0 ? -1 : 1;
  float P[3] = { o[0] + d[0] * t0, o[1] + d[1] * t0, o[2] + d[2] * t0 };
  int ua = ax == 0 ? 1 : 0, va = ax == 2 ? 1 : 2;
  h->u = (P[ua] - a[ua]) / (a[ua + 3] - a[ua]);
  h->v = 1 - (P[va] - a[va]) / (a[va + 3] - a[va]);
  if ((ax == 0 && d[0] < 0) || (ax == 1 && d[1] > 0)) h->u = 1 - h->u;  // read left to right from outside
  h->face = ax * 2 + (d[ax] > 0);
  return 1;
}
static int cyl(const float *o, const float *d, const float *a, Hit *h, float tmin) {
  int ax = (int)a[5], i = (ax + 1) % 3, j = (ax + 2) % 3;
  float ox = o[i] - a[0], oy = o[j] - a[1], dx = d[i], dy = d[j], r = a[2];
  float A = dx * dx + dy * dy, B = ox * dx + oy * dy, C = ox * ox + oy * oy - r * r, D = B * B - A * C;
  int hit = 0;
  if (D > 0 && A > 1e-12f) {
    float t = (-B - sqrtf(D)) / A, w = o[ax] + d[ax] * t;
    if (t > tmin && t < h->t && w > a[3] && w < a[4]) {
      h->t = t; h->n[ax] = 0; h->n[i] = (ox + dx * t) / r; h->n[j] = (oy + dy * t) / r;
      h->u = atan2f(h->n[j], h->n[i]) / 6.2831853f + .5f; h->v = (w - a[3]) / (a[4] - a[3]); h->face = 6; hit = 1;
    }
  }
  if (fabsf(d[ax]) > 1e-9f) for (int k = 0; k < 2; k++) {
    float t = (a[3 + k] - o[ax]) / d[ax], x = ox + dx * t, y = oy + dy * t;
    if (t > tmin && t < h->t && x * x + y * y < r * r) {
      h->t = t; h->n[i] = h->n[j] = 0; h->n[ax] = d[ax] > 0 ? -1 : 1;
      h->u = x / r * .5f + .5f; h->v = y / r * .5f + .5f; h->face = 7 + k; hit = 1;
    }
  }
  return hit;
}
static int trace(const Scene *s, const float *o, const float *d, Hit *h, float tmin, int shadow) {
  int any = 0;
  for (int k = 0; k < s->np; k++) {
    const Prim *p = s->p + k; const float *a = p->a; int hit = 0;
    if (shadow && s->m[p->mat].emit > 0) continue;
    if (p->type == 0) {                 // a[0] axis, a[1] plane, a[2] cell, a[3] normal sign
      int ax = (int)a[0], ot = 1 - ax;
      if (d[ax] * a[3] >= 0) continue;
      float t = (a[1] - o[ax]) / d[ax];
      if (t <= tmin || t >= h->t) continue;
      float u = o[ot] + d[ot] * t - a[2], z = o[2] + d[2] * t;
      if (u < 0 || u >= 1 || z < 0 || z > s->H) continue;
      h->t = t; h->n[0] = h->n[1] = h->n[2] = 0; h->n[ax] = a[3];
      h->u = ((ax == 0) == (a[3] > 0)) ? 1 - u : u; h->v = 1 - z / s->H; h->face = 0; hit = 1;
    } else if (p->type == 1) hit = box(o, d, a, h, tmin);
    else hit = cyl(o, d, a, h, tmin);
    if (hit) { h->prim = k; h->mat = p->mat; any = 1; if (shadow) return 1; }
  }
  for (int k = 0; k < 2 && !shadow; k++) {
    float z = k ? s->H : 0;
    if ((d[2] > 0) != k || fabsf(d[2]) < 1e-9f) continue;
    float t = (z - o[2]) / d[2];
    if (t <= tmin || t >= h->t) continue;
    float x = o[0] + d[0] * t, y = o[1] + d[1] * t; int cx = (int)floorf(x), cy = (int)floorf(y);
    if (solid(s, cx, cy)) continue;
    h->t = t; h->n[0] = h->n[1] = 0; h->n[2] = k ? -1 : 1; h->u = x - cx; h->v = y - cy; h->face = 0;
    h->prim = -1 - k; h->mat = (k ? s->ceil_mat : s->floor_mat)[cy * s->gw + cx]; any = 1;
  }
  return any;
}
static float texel(const Scene *s, const Mat *m, float u, float v) {
  if (m->tex < 0) return m->albedo;
  int n = s->ts; float x = u * n - .5f, y = v * n - .5f; int i = (int)floorf(x), j = (int)floorf(y);
  float fx = x - i, fy = y - j; const unsigned char *t = s->tex + (size_t)m->tex * n * n;
#define T(a, b) t[((b) < 0 ? 0 : (b) >= n ? n - 1 : (b)) * n + ((a) < 0 ? 0 : (a) >= n ? n - 1 : (a))]
  float c = (T(i, j) * (1 - fx) + T(i + 1, j) * fx) * (1 - fy) + (T(i, j + 1) * (1 - fx) + T(i + 1, j + 1) * fx) * fy;
  return m->albedo * c / 255.f;
}
// contact darkening: how close other walls, the floor and the ceiling are
static float occlusion(const Scene *s, const float *P, const float *n) {
  float x = P[0] + n[0] * .14f, y = P[1] + n[1] * .14f, z = P[2] + n[2] * .14f, best = .14f; int cx = (int)floorf(x), cy = (int)floorf(y);
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) if (solid(s, cx + i, cy + j)) {
    float ex = fmaxf(fmaxf(cx + i - x, x - cx - i - 1), 0), ey = fmaxf(fmaxf(cy + j - y, y - cy - j - 1), 0), e = sqrtf(ex * ex + ey * ey);
    if (e < best) best = e;
  }
  best = fminf(best, fminf(z, s->H - z)); if (best < 0) best = 0;
  return .38f + .62f * sqrtf(best / .14f);
}
static float light(const Scene *s, const float *P, const float *N, const float *V, const Light *l, float gloss) {
  float L[3] = { l->x - P[0], l->y - P[1], l->z - P[2] }, q = L[0] * L[0] + L[1] * L[1] + L[2] * L[2], e = sqrtf(q);
  if (e > l->range) return 0;
  for (int i = 0; i < 3; i++) L[i] /= e;
  float c = N[0] * L[0] + N[1] * L[1] + N[2] * L[2]; if (c <= 0) return 0;
  float O[3] = { P[0] + N[0] * .002f, P[1] + N[1] * .002f, P[2] + N[2] * .002f };
  Hit h; h.t = e - .03f;
  if (trace(s, O, L, &h, EPS, 1)) return 0;
  float H[3] = { L[0] - V[0], L[1] - V[1], L[2] - V[2] }, k = sqrtf(H[0] * H[0] + H[1] * H[1] + H[2] * H[2]) + 1e-6f;
  float sp = (N[0] * H[0] + N[1] * H[1] + N[2] * H[2]) / k; sp = sp > 0 ? powf(sp, 40) * gloss : 0;
  float edge = 1 - e / l->range;
  return l->power * (c + sp) * edge / (l->near + l->fade * q);
}
// out: 3 planes w*h (torch, powered or emergency light, unlit albedo), then depth and an id for the outlines
void render(const Scene *s, const float *cam, const float *fwd, const float *right, float f, int w, int h, int ss,
            const Light *torch, const Light *ls, int nl, float ambient, float *lit, float *room, float *depth, int *id) {
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
    float A = 0, B = 0;
    for (int k = 0; k < ss * ss; k++) {
      float sx = (x + ((k % ss) + .5f) / ss - w * .5f) / f, sy = (h * .5f - y - ((k / ss) + .5f) / ss) / f;
      float d[3] = { fwd[0] + right[0] * sx, fwd[1] + right[1] * sx, sy };
      Hit t; t.t = 60; t.prim = 0; t.mat = 0;
      float a = 0, b = 0;
      if (trace(s, cam, d, &t, .06f, 0)) {
        const Mat *m = s->m + t.mat; float P[3], len = sqrtf(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]), V[3];
        for (int i = 0; i < 3; i++) { P[i] = cam[i] + d[i] * t.t; V[i] = d[i] / len; }
        float c = texel(s, m, t.u, t.v), ao = occlusion(s, P, t.n);
        float beam = 1 / sqrtf(1 + sx * sx + sy * sy); beam = (beam - .70f) / .24f; beam = beam < 0 ? 0 : beam > 1 ? 1 : beam; beam = beam * beam * (3 - 2 * beam);
        a = c * ao * (.035f + light(s, P, t.n, V, torch, m->gloss) * (.16f + .84f * beam));
        float r = ambient * (.55f + .45f * fabsf(t.n[0]) + .2f * t.n[2]);
        for (int i = 0; i < nl; i++) r += light(s, P, t.n, V, ls + i, m->gloss);
        b = c * ao * r; a += m->emit * c; b += m->emit * c;
      }
      if (k == (ss * ss) / 2) { depth[y * w + x] = t.t; id[y * w + x] = t.prim * 16 + t.face; }
      A += a; B += b;
    }
    lit[y * w + x] = A / (ss * ss); room[y * w + x] = B / (ss * ss);
  }
}

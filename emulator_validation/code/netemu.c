// Userspace packet emulator: device --access link-- edge --wide-area link-- cloud.
// A discrete-event model of both links, kept in step with the wall clock. Packets are real
// (TUN devices, one per network namespace); rate, delay, loss, queues and outages are emulated.
// Usage: netemu <schedule file> <seconds> <stats.json>
// Schedule lines: "<time_s> <link> <parameter> <value>", sorted by time. Links:
//   0 access up, 1 access down, 2 wide-area up, 3 wide-area down
// Parameters: rate (bit/s), delay (ms), jitter (ms, sd of per-packet normal, order kept),
//   loss (independent probability), ge_enter / ge_leave (per-packet two-state loss; all packets
//   in the bad state are lost), queue (bytes), bg (bit/s of virtual 1500-byte background packets),
//   up (1 or 0; when 0 the queue is emptied and arrivals are dropped), seed.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/if.h>
#include <linux/if_tun.h>
#include <math.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

typedef int64_t ns;
enum { ARRIVE, DONE, OUT, SCHED, BG };
typedef struct { int len, real; ns t_in; unsigned char d[]; } Pkt;
typedef struct { ns t; uint64_t id; int type, link; uint64_t gen; Pkt *p; } Ev;
typedef struct Node { Pkt *p; struct Node *next; } Node;
typedef struct {
  double rate, delay, jitter, loss, enter, leave, bg; long limit; int up, bad;
  Node *head, *tail; long backlog; double bits; ns last; uint64_t gen, bgen; ns last_out;
  uint64_t rl, rj;
  uint64_t in, in_bytes, fwd, fwd_bytes, d_queue, d_loss, d_down, bg_in, bg_fwd, bg_drop; long max_backlog;
} Link;
typedef struct { ns t; int link; char par[16]; double v; } Sch;

static Link L[4]; static Ev *H; static size_t hn, hc; static uint64_t ids;
static Sch *S; static size_t sn, si; static ns T0; static int fd[3];
static uint64_t write_fail, unroutable, late_1ms, nout, maxgap_n; static ns late_max, gap_max;
#define NB 100000
static uint32_t late_hist[NB]; // 1 microsecond bins
static volatile sig_atomic_t stop;
static void on_sig(int s) { (void)s; stop = 1; }
static ns now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000000000LL + t.tv_nsec; }
static double uni(uint64_t *s) { // splitmix64, [0,1)
  uint64_t z = (*s += 0x9E3779B97F4A7C15ULL);
  z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL; z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
  return ((z ^ (z >> 31)) >> 11) * 0x1.0p-53;
}
static int before(Ev a, Ev b) { return a.t < b.t || (a.t == b.t && a.id < b.id); }
static void push(ns t, int type, int link, uint64_t gen, Pkt *p) {
  if (hn == hc) { hc = hc ? hc * 2 : 1024; H = realloc(H, hc * sizeof *H); if (!H) abort(); }
  Ev e = { t, ids++, type, link, gen, p }; size_t i = hn++;
  while (i && before(e, H[(i - 1) / 2])) { H[i] = H[(i - 1) / 2]; i = (i - 1) / 2; }
  H[i] = e;
}
static Ev pop(void) {
  Ev r = H[0], e = H[--hn]; size_t i = 0, c;
  while ((c = 2 * i + 1) < hn) { if (c + 1 < hn && before(H[c + 1], H[c])) c++; if (!before(H[c], e)) break; H[i] = H[c]; i = c; }
  H[i] = e; return r;
}
static void plan_done(int k, ns t) {
  Link *l = &L[k]; l->gen++; l->last = t;
  if (l->head && l->rate > 0) push(t + (ns)llround(l->bits / l->rate * 1e9), DONE, k, l->gen, NULL);
}
static void enqueue(int k, Pkt *p, ns t) {
  Link *l = &L[k];
  if (p->real) { l->in++; l->in_bytes += p->len; } else l->bg_in++;
  if (!l->up) { if (p->real) l->d_down++; else l->bg_drop++; free(p); return; }
  if (l->backlog + p->len > l->limit) { if (p->real) l->d_queue++; else l->bg_drop++; free(p); return; }
  Node *n = malloc(sizeof *n); if (!n) abort();
  n->p = p; n->next = NULL; l->backlog += p->len;
  if (l->backlog > l->max_backlog) l->max_backlog = l->backlog;
  if (l->tail) { l->tail->next = n; l->tail = n; }
  else { l->head = l->tail = n; l->bits = p->len * 8.0; plan_done(k, t); }
}
static int lost(Link *l) {
  double u = uni(&l->rl);
  if (l->enter > 0) { l->bad = l->bad ? u >= l->leave : u < l->enter; if (l->bad) return 1; }
  return l->loss > 0 && uni(&l->rl) < l->loss;
}
static int dst(Pkt *p) { return p->len >= 20 && p->d[0] >> 4 == 4 && p->d[16] == 10 && p->d[17] == 9 && p->d[18] == 0 ? p->d[19] - 1 : -1; }
static void done(int k, ns t) {
  Link *l = &L[k]; Node *n = l->head; Pkt *p = n->p;
  l->head = n->next; if (!l->head) l->tail = NULL; free(n); l->backlog -= p->len;
  if (l->head) l->bits = l->head->p->len * 8.0;
  plan_done(k, t);
  if (!p->real) { l->bg_fwd++; free(p); return; }
  if (lost(l)) { l->d_loss++; free(p); return; }
  l->fwd++; l->fwd_bytes += p->len;
  double d = l->delay;
  if (l->jitter > 0) d += l->jitter * sqrt(-2 * log(1 - uni(&l->rj))) * cos(2 * M_PI * uni(&l->rj));
  ns o = t + (ns)(fmax(d, 0) * 1e6); if (o < l->last_out) o = l->last_out;
  l->last_out = o;
  int to = dst(p), next = k == 0 && to == 2 ? 2 : k == 3 && to == 0 ? 1 : -1;
  if (next >= 0) push(o, ARRIVE, next, 0, p); else push(o, OUT, to, 0, p);
}
static void sched(ns t) {
  for (; si < sn && S[si].t <= t; si++) {
    Link *l = &L[S[si].link]; double v = S[si].v; char *q = S[si].par; int k = S[si].link;
    if (!strcmp(q, "rate")) {
      if (l->head) l->bits = fmax(0, l->bits - (t - l->last) * l->rate / 1e9);
      l->rate = v; plan_done(k, t);
    } else if (!strcmp(q, "delay")) l->delay = v;
    else if (!strcmp(q, "jitter")) l->jitter = v;
    else if (!strcmp(q, "loss")) l->loss = v;
    else if (!strcmp(q, "ge_enter")) l->enter = v;
    else if (!strcmp(q, "ge_leave")) l->leave = v;
    else if (!strcmp(q, "queue")) l->limit = (long)v;
    else if (!strcmp(q, "seed")) { l->rl = (uint64_t)v * 8 + k; l->rj = ((uint64_t)v * 8 + k) ^ 0xABCDEF0123456789ULL; uni(&l->rl); uni(&l->rj); }
    else if (!strcmp(q, "bg")) { l->bg = v; l->bgen++; if (v > 0) push(t, BG, k, l->bgen, NULL); }
    else if (!strcmp(q, "up")) {
      l->up = v > 0;
      if (!l->up) {
        while (l->head) { Node *n = l->head; l->head = n->next; if (n->p->real) l->d_down++; else l->bg_drop++; free(n->p); free(n); }
        l->tail = NULL; l->backlog = 0; plan_done(k, t);
      }
    } else { fprintf(stderr, "unknown parameter %s\n", q); exit(2); }
  }
  if (si < sn) push(S[si].t, SCHED, 0, 0, NULL);
}
static void run(Ev e) {
  Link *l = &L[e.link];
  switch (e.type) {
  case ARRIVE: enqueue(e.link, e.p, e.t); break;
  case DONE: if (e.gen == l->gen) done(e.link, e.t); break;
  case SCHED: sched(e.t); break;
  case BG:
    if (e.gen == l->bgen && l->bg > 0) {
      Pkt *p = malloc(sizeof *p); if (!p) abort();
      p->len = 1500; p->real = 0; enqueue(e.link, p, e.t);
      push(e.t + (ns)(1500 * 8 / l->bg * 1e9), BG, e.link, e.gen, NULL);
    } break;
  case OUT: {
    ns late = now() - e.t; if (late < 0) late = 0;
    if (e.link < 0 || e.link > 2) unroutable++;
    else if (write(fd[e.link], e.p->d, e.p->len) != e.p->len) write_fail++;
    nout++; if (late > late_max) late_max = late; if (late > 1000000) late_1ms++;
    late_hist[late / 1000 < NB ? late / 1000 : NB - 1]++; free(e.p); } break;
  }
}
int main(int c, char **v) {
  if (c != 4) { fprintf(stderr, "usage: netemu schedule seconds stats.json\n"); return 2; }
  FILE *f = fopen(v[1], "r"); if (!f) { perror(v[1]); return 2; }
  double ts; int k; char par[16]; double val; size_t cap = 0; char line[256];
  while (fgets(line, sizeof line, f)) {
    if (line[0] == '#' || line[0] == '\n') continue;
    if (sscanf(line, "%lf %d %15s %lf", &ts, &k, par, &val) != 4 || k < 0 || k > 3) { fprintf(stderr, "bad line: %s", line); return 2; }
    if (sn == cap) { cap = cap ? cap * 2 : 256; S = realloc(S, cap * sizeof *S); if (!S) abort(); }
    S[sn] = (Sch){ (ns)(ts * 1e9), k, "", val }; strcpy(S[sn++].par, par);
    if (sn > 1 && S[sn - 1].t < S[sn - 2].t) { fprintf(stderr, "schedule not sorted\n"); return 2; }
  }
  fclose(f);
  for (k = 0; k < 4; k++) L[k] = (Link){ .rate = 1e9, .limit = 256000, .up = 1, .rl = k + 1, .rj = k + 101 };
  const char *names[3] = { "emu_dev", "emu_edge", "emu_cloud" };
  for (k = 0; k < 3; k++) {
    fd[k] = open("/dev/net/tun", O_RDWR | O_NONBLOCK); struct ifreq r = { 0 };
    strcpy(r.ifr_name, names[k]); r.ifr_flags = IFF_TUN | IFF_NO_PI;
    if (fd[k] < 0 || ioctl(fd[k], TUNSETIFF, &r) < 0) { perror("tun"); return 1; }
  }
  signal(SIGTERM, on_sig); signal(SIGINT, on_sig);
  // The launcher moves the interfaces into namespaces, then sends one line to start the clock.
  puts("ready"); fflush(stdout); if (!fgets(line, sizeof line, stdin)) return 1;
  T0 = now(); for (size_t i = 0; i < sn; i++) S[i].t += T0;
  struct timespec w; clock_gettime(CLOCK_REALTIME, &w); double wall0 = w.tv_sec + w.tv_nsec / 1e9;
  sched(T0); printf("start %.9f\n", wall0); fflush(stdout);
  ns end = T0 + (ns)(atof(v[2]) * 1e9), prev = T0; unsigned char buf[65536];
  while (!stop) {
    ns t = now(); if (t >= end) break;
    if (t - prev > gap_max) gap_max = t - prev;
    if (t - prev > 1000000) maxgap_n++;
    for (k = 0; k < 3; k++) for (int b = 0; b < 32; b++) {
      ssize_t n = read(fd[k], buf, sizeof buf); if (n <= 0) break;
      if (buf[0] >> 4 != 4) continue; // IPv6 housekeeping packets
      ns a = now(); Pkt *p = malloc(sizeof *p + n); if (!p) abort();
      p->len = n; p->real = 1; p->t_in = a; memcpy(p->d, buf, n);
      int to = dst(p), from = k, lk = from == 0 ? 0 : from == 2 ? 3 : to == 0 ? 1 : 2;
      push(a, ARRIVE, lk, 0, p);
    }
    while (hn && H[0].t <= (t = now())) run(pop());
    prev = now(); // time blocked in ppoll is intended and is not counted as a gap
    ns wait = hn ? H[0].t - prev : end - prev; if (wait < 0) wait = 0; if (wait > 50000000) wait = 50000000;
    struct pollfd p[3] = { { fd[0], POLLIN, 0 }, { fd[1], POLLIN, 0 }, { fd[2], POLLIN, 0 } };
    struct timespec w2 = { 0, wait }; ppoll(p, 3, &w2, NULL); prev = now();
  }
  uint64_t acc = 0; int p50 = -1, p99 = -1;
  for (int i = 0; i < NB; i++) { acc += late_hist[i]; if (p50 < 0 && acc * 2 >= nout) p50 = i; if (p99 < 0 && acc * 100 >= nout * 99) p99 = i; }
  f = fopen(v[3], "w"); if (!f) { perror(v[3]); return 1; }
  fprintf(f, "{\"start_wall\":%.9f,\"packets_out\":%lu,\"write_fail\":%lu,\"unroutable\":%lu,\"egress_late_us\":{\"p50\":%d,\"p99\":%d,\"max\":%ld,\"over_1ms\":%lu},\"loop_busy_over_1ms\":%lu,\"loop_busy_max_us\":%ld,\"links\":[",
    wall0, nout, write_fail, unroutable, p50, p99, late_max / 1000, late_1ms, maxgap_n, gap_max / 1000);
  for (k = 0; k < 4; k++) { Link *l = &L[k];
    fprintf(f, "%s{\"in\":%lu,\"in_bytes\":%lu,\"fwd\":%lu,\"fwd_bytes\":%lu,\"drop_queue\":%lu,\"drop_loss\":%lu,\"drop_down\":%lu,\"bg_in\":%lu,\"bg_fwd\":%lu,\"bg_drop\":%lu,\"max_backlog\":%ld}",
      k ? "," : "", l->in, l->in_bytes, l->fwd, l->fwd_bytes, l->d_queue, l->d_loss, l->d_down, l->bg_in, l->bg_fwd, l->bg_drop, l->max_backlog); }
  fprintf(f, "]}\n"); fclose(f); return 0;
}

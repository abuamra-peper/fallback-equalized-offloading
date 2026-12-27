// Discrete-event simulator of the testbed in virtual time: the four links of netemu.c, TCP connections, one FIFO server per tier.
// The policy and the estimator run outside, in the same Python code as on the testbed (simulate.py). Everything here is SIMULATED.
//
// Links: same rules, parameters and random generator as netemu.c (drop-tail queue in bytes, rate changes, outages that empty the queue,
// two-state and independent loss after the link, order kept). TCP: one-way byte streams with SACK, RACK, tail loss probe, retransmission
// timeout, delayed acknowledgements and BBR version 1, because the testbed kernel used BBR. Left out: BBR's policer detection,
// socket buffer limits, handshakes and CPU contention between processes.
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define MSS 1448
#define HDR 52
#define INF 1e18
enum { ARRIVE, DONE, OUT, SCHED, BG, TIMER, SERVED };
typedef struct { int conn, side, len, plen; int64_t seq, ack; int64_t sb[3], se[3]; int ns, delayed; } Pkt; // side: receiving endpoint
typedef struct { double t; uint64_t id; int type, k; uint64_t gen; Pkt *p; } Ev;
typedef struct Node { Pkt *p; struct Node *next; } Node;
typedef struct { double rate, delay, loss, enter, leave, bg; long limit; int up, bad; Node *head, *tail; long backlog; double bits, last, last_out; uint64_t gen, bgen, rl, rj; long drop_queue, drop_loss, drop_down; double fwd_bytes; } Link;
typedef struct { int64_t seq; int len, sacked, lost, retx, app; double tx, first_tx, dmst; int64_t deliv; } Seg;
typedef struct { int kind, rid, len; double expires; } Msg;
typedef struct { int64_t end; int kind, rid; double a, b; } Mark;
typedef struct { // one endpoint
  // sender
  Seg *s; int sh, st, sc; int64_t una, nxt, wseq; double srtt, rttvar, rto, minrtt, minstamp; int backoff; double rto_at, tlp_at, reo_at, pace_at; int tlp_done;
  int64_t segs_out; int64_t delivered; double dmst, first_tx; int64_t app_limited; double rack_tx, rack_rtt; int recov, loss_state; int64_t recov_end;
  // BBR
  int mode, full_cnt, full, cyc, idle, round_start, conserve, rtt_done, has_rtt; double cwnd, prior_cwnd, pacing, full_bw, cyc_at, probe_done; int64_t next_rtt, rounds; double bw[10]; int64_t bwr[10];
  double ack_epoch, epoch_acked, extra[2]; int64_t ext_round; int ext_i; long losses, prior_infl; double pg, cg;
  // application: marks[] are message ends in the outgoing stream, app queue holds messages not yet written
  Mark *m; int mh, mt, mc; Msg *q; int qh, qt, qc;
  // receiver
  int64_t rcv; int64_t (*ooo)[2]; int no, co; int since_ack; double delack_at; double timer_at; uint64_t tgen;
} End;
typedef struct { double t; int link, par; double v; } Sch;
typedef struct { double t, q, s; int tier, kind, rid, conn; } Out;
typedef struct { int conn, kind, rid; double ta; } Job;
typedef struct {
  Link L[4]; Ev *H; size_t hn, hc; uint64_t ids; Sch *S; int sn, si; End (*E)[2]; int *tier; int nc; double now, host;
  Job *jq[2]; int jh[2], jt[2], jc[2]; int busy[2]; double free_at[2]; const double *svc[2]; int nsvc[2]; uint64_t rs;
  Out *o; int oh, ot, oc; double wire[2]; double t_measure, t_stop, sent_bytes;
} Sim;

static double uni(uint64_t *s) { uint64_t z = (*s += 0x9E3779B97F4A7C15ULL); z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL; z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL; return ((z ^ (z >> 31)) >> 11) * 0x1.0p-53; }
static int before(Ev a, Ev b) { return a.t < b.t || (a.t == b.t && a.id < b.id); }
static void push(Sim *z, double t, int type, int k, uint64_t gen, Pkt *p) {
  if (z->hn == z->hc) { z->hc = z->hc ? z->hc * 2 : 1024; z->H = realloc(z->H, z->hc * sizeof(Ev)); }
  Ev e = { t, z->ids++, type, k, gen, p }; size_t i = z->hn++; while (i && before(e, z->H[(i - 1) / 2])) { z->H[i] = z->H[(i - 1) / 2]; i = (i - 1) / 2; } z->H[i] = e;
}
static Ev pop(Sim *z) {
  Ev *H = z->H, r = H[0], e = H[--z->hn]; size_t i = 0, c, n = z->hn;
  while ((c = 2 * i + 1) < n) { if (c + 1 < n && before(H[c + 1], H[c])) c++; if (!before(H[c], e)) break; H[i] = H[c]; i = c; } H[i] = e; return r;
}
// ---------------------------------------------------------------- links (netemu.c)
static void plan_done(Sim *z, int k, double t) { Link *l = &z->L[k]; l->gen++; l->last = t; if (l->head && l->rate > 0) push(z, t + l->bits / l->rate, DONE, k, l->gen, NULL); }
static void enqueue(Sim *z, int k, Pkt *p, double t) {
  Link *l = &z->L[k]; int len = p ? p->len : 1500;
  if (!l->up) { if (p) l->drop_down++; free(p); return; }
  if (l->backlog + len > l->limit) { if (p) l->drop_queue++; free(p); return; }
  Node *n = malloc(sizeof *n); n->p = p; n->next = NULL; l->backlog += len;
  if (l->tail) { l->tail->next = n; l->tail = n; } else { l->head = l->tail = n; l->bits = len * 8.0; plan_done(z, k, t); }
}
static int lost(Link *l) { double u = uni(&l->rl); if (l->enter > 0) { l->bad = l->bad ? u >= l->leave : u < l->enter; if (l->bad) return 1; } return l->loss > 0 && uni(&l->rl) < l->loss; }
static void done(Sim *z, int k, double t) {
  Link *l = &z->L[k]; Node *n = l->head; Pkt *p = n->p; l->head = n->next; if (!l->head) l->tail = NULL; free(n); l->backlog -= p ? p->len : 1500;
  if (l->head) l->bits = (l->head->p ? l->head->p->len : 1500) * 8.0;
  plan_done(z, k, t); if (!p) return;
  if (lost(l)) { l->drop_loss++; free(p); return; }
  double o = fmax(t + l->delay, l->last_out); l->last_out = o;
  int next = k == 0 && z->tier[p->conn] == 2 ? 2 : k == 3 ? 1 : -1; push(z, next >= 0 ? o : o + z->host, next >= 0 ? ARRIVE : OUT, next, 0, p);
}
static void sched(Sim *z, double t) {
  for (; z->si < z->sn && z->S[z->si].t <= t; z->si++) {
    Sch *c = &z->S[z->si]; Link *l = &z->L[c->link]; double v = c->v; int k = c->link;
    switch (c->par) {
      case 0: if (l->head) l->bits = fmax(0, l->bits - (t - l->last) * l->rate); l->rate = v; plan_done(z, k, t); break;
      case 1: l->delay = v / 1e3; break; case 3: l->loss = v; break; case 4: l->enter = v; break; case 5: l->leave = v; break; case 6: l->limit = (long)v; break;
      case 7: l->rl = (uint64_t)v * 8 + k; uni(&l->rl); break;
      case 8: l->bg = v; l->bgen++; if (v > 0) push(z, t, BG, k, l->bgen, NULL); break;
      case 9: l->up = v > 0; if (!l->up) { while (l->head) { Node *n = l->head; l->head = n->next; if (n->p) l->drop_down++; free(n->p); free(n); } l->tail = NULL; l->backlog = 0; plan_done(z, k, t); } break;
    }
  }
  if (z->si < z->sn) push(z, z->S[z->si].t, SCHED, 0, 0, NULL);
}
// ---------------------------------------------------------------- TCP
static void put(Sim *z, int c, int side, Pkt *p, double t) { // side: sender
  p->conn = c; p->side = !side; int k = side == 0 ? 0 : z->tier[c] == 1 ? 1 : 3;
  if (t >= z->t_measure && t < z->t_stop) { if (side == 0) z->wire[0] += p->len; } push(z, t, ARRIVE, k, 0, p);
}
static void timer(Sim *z, int c, int side) {
  End *e = &z->E[c][side]; double t = fmin(fmin(fmin(e->rto_at, e->tlp_at), fmin(e->reo_at, e->pace_at)), e->delack_at);
  if (t < e->timer_at || (e->timer_at <= z->now && t < INF)) { e->timer_at = t; push(z, fmax(t, z->now), TIMER, c * 2 + side, ++e->tgen, NULL); }
}
static void ack_fields(End *e, Pkt *p) { p->ack = e->rcv; p->ns = e->no < 3 ? e->no : 3; for (int i = 0; i < p->ns; i++) { p->sb[i] = e->ooo[i][0]; p->se[i] = e->ooo[i][1]; } e->since_ack = 0; e->delack_at = INF; }
static void send_ack(Sim *z, int c, int side, int delayed) { End *e = &z->E[c][side]; Pkt *p = calloc(1, sizeof *p); ack_fields(e, p); p->delayed = delayed; p->len = HDR + (p->ns ? 4 + 8 * p->ns : 0); put(z, c, side, p, z->now); }
static int inflight(End *e) { int n = 0; for (int i = e->sh; i < e->st; i++) n += !e->s[i].sacked && !e->s[i].lost; return n; }
static double maxbw(End *e) { double m = 0; for (int i = 0; i < 10; i++) if (e->bwr[i] > e->rounds - 10 && e->bw[i] > m) m = e->bw[i]; return m; } // packets per second
static double tso(End *e) { double n = floor(e->pacing / 1024 / MSS); double lo = e->pacing < 150000 ? 1 : 2; return n < lo ? lo : n > 44 ? 44 : n; }
static double bdp(End *e, double g) { if (e->minrtt >= INF) return 10; double w = ceil(maxbw(e) * e->minrtt * g); w += 3 * tso(e); w = 2 * ceil(w / 2); if (e->mode == 2 && e->cyc == 0) w += 2; return w; }
static void set_pacing(End *e) { double r = maxbw(e) * e->pg * MSS * .99; if (e->full || r > e->pacing) if (r > 0) e->pacing = r; }
static void gains(End *e) { static const double g[8] = { 1.25, .75, 1, 1, 1, 1, 1, 1 }; e->pg = e->mode == 0 ? 2.885 : e->mode == 1 ? 1 / 2.885 : e->mode == 2 ? g[e->cyc] : 1; e->cg = e->mode <= 1 ? 2.885 : e->mode == 2 ? 2 : 1; }
static void probe_bw(Sim *z, End *e) { e->mode = 2; int r = (int)(uni(&z->rs) * 7); e->cyc = (7 - r) & 7; e->cyc = (e->cyc + 1) & 7; e->cyc_at = e->dmst; }
static void bbr(Sim *z, End *e, int acked, int rs_ok, int64_t pd, double pm, double iv, int app, double rtt, int delayed, int nloss, int enter, int leave) {
  double t = z->now; int infl = inflight(e); e->round_start = 0;
  if (rs_ok && iv > 0) {
    if (pd >= e->next_rtt) { e->next_rtt = e->delivered; e->rounds++; e->round_start = 1; e->conserve = 0; e->bw[e->rounds % 10] = 0; e->bwr[e->rounds % 10] = e->rounds; }
    double bw = (e->delivered - pd) / iv; if (!app || bw >= maxbw(e)) { int i = e->rounds % 10; e->bwr[i] = e->rounds; if (bw > e->bw[i]) e->bw[i] = bw; }
  }
  if (acked > 0) { // extra acked (acknowledgement bursts)
    if (e->rounds - e->ext_round >= 5) { e->ext_round = e->rounds; e->ext_i ^= 1; e->extra[e->ext_i] = 0; }
    double exp = maxbw(e) * (t - e->ack_epoch); if (e->epoch_acked <= exp) { e->epoch_acked = 0; e->ack_epoch = t; exp = 0; }
    e->epoch_acked += acked; double x = fmin(e->epoch_acked - exp, e->cwnd); if (x > e->extra[e->ext_i]) e->extra[e->ext_i] = x;
  }
  if (e->mode == 2) { int full = t - e->cyc_at > e->minrtt; double g = e->pg; int nx = g == 1 ? full : g > 1 ? full && (nloss || e->prior_infl >= bdp(e, g)) : full || e->prior_infl <= bdp(e, 1); if (nx) { e->cyc = (e->cyc + 1) & 7; e->cyc_at = e->dmst; } }
  if (!e->full && e->round_start && !app) { double m = maxbw(e); if (m >= e->full_bw * 1.25) { e->full_bw = m; e->full_cnt = 0; } else e->full = ++e->full_cnt >= 3; }
  if (e->mode == 0 && e->full) e->mode = 1;
  if (e->mode == 1 && infl <= bdp(e, 1)) probe_bw(z, e);
  int expired = t > e->minstamp + 10; if (rtt >= 0 && (rtt < e->minrtt || (expired && !delayed))) { e->minrtt = rtt; e->minstamp = t; }
  if (expired && !e->idle && e->mode != 3) { e->mode = 3; if (!e->recov && !e->loss_state) e->prior_cwnd = e->cwnd; else e->prior_cwnd = fmax(e->prior_cwnd, e->cwnd); e->probe_done = 0; }
  if (e->mode == 3) {
    e->app_limited = e->delivered + infl; if (!e->app_limited) e->app_limited = 1;
    if (!e->probe_done && infl <= 4) { e->probe_done = t + .2; e->rtt_done = 0; e->next_rtt = e->delivered; }
    else if (e->probe_done) { if (e->round_start) e->rtt_done = 1; if (e->rtt_done && t > e->probe_done) { e->minstamp = t; e->cwnd = fmax(e->cwnd, e->prior_cwnd); if (e->full) probe_bw(z, e); else e->mode = 0; } }
  }
  if (rs_ok) e->idle = 0;
  gains(e); set_pacing(e);
  if (acked > 0) {
    double cw = e->cwnd; if (nloss > 0) cw = fmax(cw - nloss, 1);
    int skip = 0; if (enter) { e->conserve = 1; e->next_rtt = e->delivered; cw = infl + acked; } else if (leave) { cw = fmax(cw, e->prior_cwnd); e->conserve = 0; }
    if (e->conserve) { cw = fmax(cw, infl + acked); skip = 1; }
    if (!skip) { double tg = bdp(e, e->cg); if (e->full) tg += fmin(fmax(e->extra[0], e->extra[1]), maxbw(e) * .1); if (e->full) cw = fmin(cw + acked, tg); else if (cw < tg || e->delivered < 10) cw += acked; }
    e->cwnd = fmax(cw, 4);
  }
  if (e->mode == 3) e->cwnd = fmin(e->cwnd, 4);
}
static void arm(End *e, double t) { // retransmission timer and tail loss probe, restarted when data is sent or acknowledged
  if (e->sh == e->st) { e->rto_at = e->tlp_at = INF; return; }
  double rto = e->rto * (1 << (e->backoff < 9 ? e->backoff : 9)); if (rto > 120) rto = 120; e->rto_at = t + rto; e->tlp_at = INF;
  if (!e->tlp_done && !e->recov && !e->loss_state && !e->no) { double p = e->srtt > 0 ? 2 * e->srtt + (e->st - e->sh == 1 ? .2 : .008) : 1; if (t + p < e->rto_at) e->tlp_at = t + p; }
}
static void xmit(Sim *z, int c, int side, Seg *g, int fresh) {
  End *e = &z->E[c][side]; double t = z->now; if (fresh && e->st - e->sh == 1) e->first_tx = e->dmst = t;
  g->tx = t; g->first_tx = e->first_tx; g->dmst = e->dmst; g->deliv = e->delivered; g->app = e->app_limited > 0; g->lost = 0;
  Pkt *p = calloc(1, sizeof *p); p->seq = g->seq; p->plen = g->len; ack_fields(e, p); p->len = HDR + g->len + (p->ns ? 4 + 8 * p->ns : 0); put(z, c, side, p, t);
}
static void write_app(Sim *z, int c, int side, double low) { // move messages into the kernel buffer, TCP_NOTSENT_LOWAT = 16384 on the device
  End *e = &z->E[c][side];
  while (e->qh < e->qt) {
    Msg *m = &e->q[e->qh]; if (m->expires <= z->now) { e->qh++; continue; }
    if (e->wseq - e->nxt >= low) break;
    if (e->mt == e->mc) { e->mc = e->mc ? e->mc * 2 : 64; e->m = realloc(e->m, e->mc * sizeof(Mark)); }
    e->wseq += m->len; e->m[e->mt++] = (Mark){ e->wseq, m->kind, m->rid, m->expires, 0 }; e->qh++;
  }
}
static void output(Sim *z, int c, int side) {
  End *e = &z->E[c][side]; double t = z->now; int sent = 0;
  if (e->sh == e->st && e->wseq > e->nxt && e->app_limited) { e->idle = 1; e->ack_epoch = t; e->epoch_acked = 0; if (e->mode == 2) { double r = maxbw(e) * MSS * .99; if (r > 0) e->pacing = r; } }
  int infl = inflight(e), scan = e->sh, burst = 0, lim = (int)tso(e); double bytes = 0;
  for (;;) {
    if (e->pace_at > t && e->pace_at < INF) break;
    if (infl >= e->cwnd) break;
    Seg *g = NULL; while (scan < e->st && !(e->s[scan].lost && !e->s[scan].sacked)) scan++;
    int fresh = 0;
    if (scan < e->st) { g = &e->s[scan]; g->retx++; }
    else if (e->nxt < e->wseq) {
      if (e->st == e->sc) { if (e->sh > e->sc / 2) { memmove(e->s, e->s + e->sh, (e->st - e->sh) * sizeof(Seg)); scan -= e->sh; e->st -= e->sh; e->sh = 0; } else { e->sc = e->sc ? e->sc * 2 : 64; e->s = realloc(e->s, e->sc * sizeof(Seg)); } }
      int n = e->wseq - e->nxt < MSS ? (int)(e->wseq - e->nxt) : MSS; g = &e->s[e->st++]; memset(g, 0, sizeof *g); g->seq = e->nxt; g->len = n; e->nxt += n; fresh = 1; if (e->st - e->sh == 1) scan = e->sh;
    } else break;
    xmit(z, c, side, g, fresh); if (fresh) scan = e->st; infl++; sent++; if (e->segs_out++ < 10) continue; bytes += g->len; // Linux does not pace the first ten segments
    if (++burst >= lim) { e->pace_at = t + bytes / e->pacing; burst = 0; bytes = 0; break; }
    if (side == 0 && e->qh < e->qt) write_app(z, c, side, 8192);
  }
  if ((e->pace_at <= t || e->pace_at >= INF) && bytes > 0) e->pace_at = t + bytes / e->pacing;
  if (side == 0 && e->qh < e->qt) { write_app(z, c, side, 8192); }
  if (sent) arm(e, t);
}
static int detect(Sim *z, End *e) { // RACK
  double t = z->now; int n = 0, sk = 0; e->reo_at = INF; for (int i = e->sh; i < e->st; i++) sk += e->s[i].sacked;
  double w = e->recov || e->loss_state || sk >= 3 ? 0 : fmin(e->minrtt / 4, e->srtt);
  for (int i = e->sh; i < e->st; i++) { Seg *g = &e->s[i]; if (g->sacked || g->lost || !(g->tx < e->rack_tx || (g->tx == e->rack_tx && i < e->st - 1 && sk && e->s[e->st - 1].sacked))) continue; double r = g->tx + e->rack_rtt + w - t; if (r <= 1e-9) { g->lost = 1; n++; } else if (t + r < e->reo_at) e->reo_at = t + r; }
  e->losses += n; return n;
}
static void on_ack(Sim *z, int c, int side, Pkt *p) {
  End *e = &z->E[c][side]; double t = z->now; if (e->sh == e->st) return;
  int acked = 0, app = 0, ok = 0; int64_t pd = -1; double pm = 0, snd = 0, rtt = -1, last_tx = -1; e->prior_infl = inflight(e); int adv = p->ack > e->una;
  for (int i = e->sh; i < e->st; i++) {
    Seg *g = &e->s[i]; if (g->sacked) continue; int hit = g->seq + g->len <= p->ack; for (int j = 0; !hit && j < p->ns; j++) hit = g->seq >= p->sb[j] && g->seq + g->len <= p->se[j];
    if (!hit) continue;
    double r = t - g->tx; g->sacked = 1; acked++; e->delivered++; e->dmst = t;
    if (!g->retx || r >= e->minrtt) { if (g->tx >= e->rack_tx) { e->rack_tx = g->tx; e->rack_rtt = r; } }
    if (g->deliv > pd || (g->deliv == pd && g->tx > last_tx)) { pd = g->deliv; pm = g->dmst; snd = g->tx - g->first_tx; app = g->app; last_tx = g->tx; ok = 1; e->first_tx = g->tx; }
    if (!g->retx) rtt = rtt < 0 ? r : fmin(rtt, r); g->lost = 0;
  }
  if (adv) e->una = p->ack; while (e->sh < e->st && e->s[e->sh].seq + e->s[e->sh].len <= e->una) e->sh++;
  if (e->sh == e->st) e->sh = e->st = 0;
  if (rtt >= 0) { if (e->srtt <= 0) { e->srtt = rtt; e->rttvar = rtt / 2; } else { e->rttvar += (fabs(rtt - e->srtt) - e->rttvar) / 4; e->srtt += (rtt - e->srtt) / 8; } e->rto = e->srtt + fmax(4 * e->rttvar, .2); }
  if (e->app_limited && e->delivered > e->app_limited) e->app_limited = 0;
  if (adv || acked) e->backoff = 0;
  int nl = detect(z, e), enter = 0, leave = 0;
  if ((e->recov || e->loss_state) && e->una >= e->recov_end) { e->recov = e->loss_state = 0; leave = 1; }
  if (nl && !e->recov && !e->loss_state) { e->prior_cwnd = e->mode == 3 ? fmax(e->prior_cwnd, e->cwnd) : e->cwnd; e->recov = 1; e->recov_end = e->nxt; enter = 1; leave = 0; }
  double iv = ok ? fmax(snd, t - pm) : 0; if (ok && e->minrtt < INF && iv < e->minrtt) iv = 0; if (iv < 1e-6) iv = 0;
  bbr(z, e, acked, ok, pd, pm, iv, app, rtt, p->delayed, nl, enter, leave);
  if (acked || adv) { if (e->tlp_done && adv) e->tlp_done = 0; arm(e, t); }
  output(z, c, side); timer(z, c, side);
}
static void grow(void **a, int *cap, int n, size_t sz) { if (n >= *cap) { *cap = *cap ? *cap * 2 : 64; *a = realloc(*a, *cap * sz); } }
static void app_send(Sim *z, int c, int side, int kind, int rid, int len, double expires) {
  End *e = &z->E[c][side]; grow((void **)&e->q, &e->qc, e->qt, sizeof(Msg)); e->q[e->qt++] = (Msg){ kind, rid, len, expires };
  if (e->wseq - e->nxt < MSS) { // as tcp_rate_check_app_limited(), which Linux calls when a new write starts
    int l = 0, f = inflight(e); for (int i = e->sh; i < e->st; i++) l += e->s[i].lost && !e->s[i].sacked; if (!l && f < e->cwnd) { e->app_limited = e->delivered + f; if (!e->app_limited) e->app_limited = 1; } }
  write_app(z, c, side, side ? 1e18 : 16384); output(z, c, side); timer(z, c, side);
}
static void serve(Sim *z, int j) { // next job of tier j
  if (z->busy[j] || z->jh[j] == z->jt[j]) return; z->busy[j] = 1; double s = z->svc[j][(int)(uni(&z->rs) * z->nsvc[j])]; z->free_at[j] = z->now + s; push(z, z->now + s, SERVED, j, 0, NULL);
}
static void message(Sim *z, int c, int side, Mark m) {
  int j = z->tier[c] - 1; double t = z->now;
  if (side == 1) { if (m.kind == 0) { grow((void **)&z->jq[j], &z->jc[j], z->jt[j], sizeof(Job)); z->jq[j][z->jt[j]++] = (Job){ c, m.kind, m.rid, t }; serve(z, j); } else app_send(z, c, 1, m.kind, m.rid, 20, INF); }
  else { grow((void **)&z->o, &z->oc, z->ot, sizeof(Out)); z->o[z->ot++] = (Out){ t, m.a, m.b, j + 1, m.kind, m.rid, c }; }
}
static void on_data(Sim *z, int c, int side, Pkt *p) {
  End *e = &z->E[c][side], *o = &z->E[c][!side]; int64_t a = p->seq, b = p->seq + p->plen; int now = 0;
  if (b <= e->rcv) now = 1;
  else if (a <= e->rcv) {
    if (e->no) now = 1; e->rcv = b; while (e->no) { int k = -1; for (int i = 0; i < e->no; i++) if (e->ooo[i][0] <= e->rcv) { k = i; break; } if (k < 0) break; if (e->ooo[k][1] > e->rcv) e->rcv = e->ooo[k][1]; memmove(e->ooo + k, e->ooo + k + 1, (e->no - k - 1) * sizeof *e->ooo); e->no--; }
    e->since_ack += p->plen; if (e->since_ack > MSS) now = 1;
  } else { // most recent block first, as in SACK
    now = 1; int64_t x = a, y = b; for (int i = 0; i < e->no;) if (e->ooo[i][0] <= y && e->ooo[i][1] >= x) { x = x < e->ooo[i][0] ? x : e->ooo[i][0]; y = y > e->ooo[i][1] ? y : e->ooo[i][1]; memmove(e->ooo + i, e->ooo + i + 1, (e->no - i - 1) * sizeof *e->ooo); e->no--; } else i++;
    if (e->no + 1 >= e->co) { e->co = e->co ? e->co * 2 : 16; e->ooo = realloc(e->ooo, e->co * sizeof *e->ooo); } memmove(e->ooo + 1, e->ooo, e->no * sizeof *e->ooo); e->ooo[0][0] = x; e->ooo[0][1] = y; e->no++;
  }
  if (now) send_ack(z, c, side, 0); else if (e->delack_at >= INF) e->delack_at = z->now + .04;
  while (o->mh < o->mt && o->m[o->mh].end <= e->rcv) { Mark m = o->m[o->mh++]; message(z, c, side, m); }
  timer(z, c, side);
}
static void on_timer(Sim *z, int c, int side) {
  End *e = &z->E[c][side]; double t = z->now + 1e-12; e->timer_at = INF;
  if (e->delack_at <= t) send_ack(z, c, side, 1);
  if (e->reo_at <= t) { int n = detect(z, e); if (n && !e->recov && !e->loss_state) { e->prior_cwnd = e->mode == 3 ? fmax(e->prior_cwnd, e->cwnd) : e->cwnd; e->recov = 1; e->recov_end = e->nxt; e->conserve = 1; e->next_rtt = e->delivered; e->cwnd = fmax(4, inflight(e) + 1); } }
  if (e->tlp_at <= t) { e->tlp_at = INF; e->tlp_done = 1; if (e->st > e->sh) { Seg *g = &e->s[e->st - 1]; if (!g->sacked) { g->retx++; xmit(z, c, side, g, 0); } double b = e->backoff; arm(e, z->now); (void)b; } }
  else if (e->rto_at <= t && e->st > e->sh) {
    if (!e->loss_state && !e->recov) e->prior_cwnd = e->mode == 3 ? fmax(e->prior_cwnd, e->cwnd) : e->cwnd;
    for (int i = e->sh; i < e->st; i++) if (!e->s[i].sacked) e->s[i].lost = 1;
    e->loss_state = 1; e->recov = 0; e->recov_end = e->nxt; e->full_bw = 0; e->round_start = 1; e->cwnd = 1; e->conserve = 0; e->backoff++; e->pace_at = 0; e->reo_at = INF; e->rto_at = INF; output(z, c, side); if (e->rto_at >= INF) arm(e, z->now);
  }
  if (e->pace_at <= t) { e->pace_at = 0; output(z, c, side); if (e->pace_at <= t) e->pace_at = INF; }
  timer(z, c, side);
}
// ---------------------------------------------------------------- interface
Sim *sim_new(int nc, const int *tier, int ns, const double *st, const int *sl, const int *sp, const double *sv, const double *s1, int n1, const double *s2, int n2, double host, uint64_t seed, double t_measure, double t_stop) {
  Sim *z = calloc(1, sizeof *z); z->nc = nc; z->tier = malloc(nc * sizeof(int)); memcpy(z->tier, tier, nc * sizeof(int)); z->host = host; z->rs = seed; z->t_measure = t_measure; z->t_stop = t_stop;
  for (int k = 0; k < 4; k++) z->L[k] = (Link){ .rate = 1e9, .limit = 256000, .up = 1, .rl = k + 1 };
  z->S = malloc(ns * sizeof(Sch)); z->sn = ns; for (int i = 0; i < ns; i++) z->S[i] = (Sch){ st[i], sl[i], sp[i], sv[i] };
  double *a = malloc(n1 * 8), *b = malloc(n2 * 8); memcpy(a, s1, n1 * 8); memcpy(b, s2, n2 * 8); z->svc[0] = a; z->svc[1] = b; z->nsvc[0] = n1; z->nsvc[1] = n2;
  z->E = calloc(nc, sizeof *z->E);
  for (int c = 0; c < nc; c++) for (int s = 0; s < 2; s++) { End *e = &z->E[c][s]; double r = tier[c] == 1 ? .0104 : .0505; e->srtt = r; e->rttvar = r / 2; e->rto = r + .2; e->minrtt = INF; e->minstamp = 0; e->cwnd = 10; e->pacing = 2.885 * 10 * MSS / r; e->rto_at = e->tlp_at = e->reo_at = e->delack_at = e->timer_at = INF; e->pace_at = INF; e->bwr[0] = 0; for (int i = 0; i < 10; i++) e->bwr[i] = -100; e->rack_tx = -1; e->app_limited = 1; e->minrtt = r; gains(e); }
  sched(z, 0); return z;
}
void sim_send(Sim *z, double t, int conn, int kind, int rid, int len, double expires) { z->now = t; app_send(z, conn, 0, kind, rid, len, expires); }
// Advance to time `until`, or stop earlier just after a message reaches the device. Returns 1 and fills r = (t, tier, kind, id, server queue, server time) for a message.
int sim_run(Sim *z, double until, double *r) {
  for (;;) {
    if (z->oh < z->ot) { Out *o = &z->o[z->oh++]; r[0] = o->t; r[1] = o->tier; r[2] = o->kind; r[3] = o->rid; r[4] = o->q; r[5] = o->s; return 1; }
    if (!z->hn || z->H[0].t > until) { z->now = until; return 0; }
    Ev e = pop(z); z->now = e.t;
    switch (e.type) {
      case ARRIVE: enqueue(z, e.k, e.p, e.t); break;
      case DONE: if (e.gen == z->L[e.k].gen) done(z, e.k, e.t); break;
      case SCHED: sched(z, e.t); break;
      case BG: { Link *l = &z->L[e.k]; if (e.gen == l->bgen && l->bg > 0) { enqueue(z, e.k, NULL, e.t); push(z, e.t + 12000 / l->bg, BG, e.k, e.gen, NULL); } } break;
      case OUT: { Pkt *p = e.p; if (p->side == 0 && e.t >= z->t_measure && e.t < z->t_stop) z->wire[1] += p->len; on_ack(z, p->conn, p->side, p); if (p->plen) on_data(z, p->conn, p->side, p); free(p); } break;
      case TIMER: { End *x = &z->E[e.k / 2][e.k % 2]; if (e.gen == x->tgen) on_timer(z, e.k / 2, e.k % 2); } break;
      case SERVED: { int j = e.k; Job b = z->jq[j][z->jh[j]++]; double s = e.t; z->busy[j] = 0; End *x = &z->E[b.conn][1]; app_send(z, b.conn, 1, 0, b.rid, 20, INF); (void)s;
        // queue and service time travel with the reply; the expiry fields of the mark are free on this side
        for (int i = x->mt - 1; i >= x->mh; i--) if (x->m[i].kind == 0 && x->m[i].rid == b.rid) { x->m[i].a = z->free_at[j] - b.ta; x->m[i].b = 0; break; } serve(z, j); } break;
    }
  }
}
void sim_stats(Sim *z, double *r) { r[0] = z->wire[0]; r[1] = z->wire[1]; for (int k = 0; k < 4; k++) { r[2 + 3 * k] = z->L[k].drop_queue; r[3 + 3 * k] = z->L[k].drop_loss; r[4 + 3 * k] = z->L[k].drop_down; } }
void sim_free(Sim *z) {
  while (z->hn) free(pop(z).p); for (int k = 0; k < 4; k++) while (z->L[k].head) { Node *n = z->L[k].head; z->L[k].head = n->next; free(n->p); free(n); }
  for (int c = 0; c < z->nc; c++) for (int s = 0; s < 2; s++) { End *e = &z->E[c][s]; free(e->s); free(e->m); free(e->q); free(e->ooo); }
  free((void *)z->svc[0]); free((void *)z->svc[1]); free(z->jq[0]); free(z->jq[1]); free(z->o); free(z->S); free(z->tier); free(z->E); free(z->H); free(z);
}
void sim_peek(Sim *z, int c, int side, double *r) { End *e = &z->E[c][side]; double v[] = { e->cwnd, e->mode, e->full, e->minrtt, maxbw(e), e->pacing, e->srtt, e->rto, e->recov, e->loss_state, inflight(e), e->losses, e->rounds, e->prior_cwnd }; memcpy(r, v, sizeof v); }

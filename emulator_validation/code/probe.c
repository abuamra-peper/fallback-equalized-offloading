// UDP probe. Sender stamps each packet just before the send call; receiver uses kernel timestamps.
// probe send <ip> <port> <ip_packet_bytes> <count> <mean_interval_us> <even|poisson> <packets_per_burst> <seed> <log>
// probe recv <ip> <port> <seconds> <log>
// Send log: seq, t_ns, bytes. Receive log: seq, t_ns, bytes, sent_t_ns. All signed 64-bit integers.
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>
static int64_t now(clockid_t c) { struct timespec t; clock_gettime(c, &t); return t.tv_sec * 1000000000LL + t.tv_nsec; }
int main(int c, char **v) {
  if (c < 6) return 2;
  int s = socket(AF_INET, SOCK_DGRAM, 0), big = 64 << 20, one = 1; char b[65536] = { 0 };
  struct sockaddr_in a = { .sin_family = AF_INET, .sin_port = htons(atoi(v[3])) }; inet_pton(AF_INET, v[2], &a.sin_addr);
  if (!strcmp(v[1], "send")) {
    setsockopt(s, SOL_SOCKET, SO_SNDBUFFORCE, &big, sizeof big);
    int size = atoi(v[4]) - 28; long n = atol(v[5]); double iv = atof(v[6]) * 1e3; int poi = v[7][0] == 'p', burst = atoi(v[8]);
    srand48(atol(v[9])); FILE *f = fopen(v[10], "w"); double t = now(CLOCK_MONOTONIC) + 1e7; int64_t r[3];
    for (long i = 0; i < n; i++) {
      if (i % burst == 0) {
        struct timespec w = { (int64_t)t / 1000000000, (int64_t)t % 1000000000 }; clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &w, 0);
        t += poi ? -log(1 - drand48()) * iv : iv;
      }
      r[0] = i; r[1] = now(CLOCK_REALTIME); r[2] = size + 28; memcpy(b, r, 16);
      if (sendto(s, b, size, 0, (void *)&a, sizeof a) != size) { perror("sendto"); return 1; }
      fwrite(r, 8, 3, f);
    }
    fclose(f);
  } else {
    if (setsockopt(s, SOL_SOCKET, SO_RCVBUFFORCE, &big, sizeof big) || setsockopt(s, SOL_SOCKET, SO_TIMESTAMPNS, &one, sizeof one)) return 1;
    if (bind(s, (void *)&a, sizeof a)) { perror("bind"); return 1; }
    struct timeval tv = { 0, 100000 }; setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
    int64_t end = now(CLOCK_MONOTONIC) + atof(v[4]) * 1e9; FILE *f = fopen(v[5], "w");
    while (now(CLOCK_MONOTONIC) < end) {
      char cb[256]; struct iovec io = { b, sizeof b }; struct msghdr m = { .msg_iov = &io, .msg_iovlen = 1, .msg_control = cb, .msg_controllen = sizeof cb };
      ssize_t n = recvmsg(s, &m, 0); if (n < 16) continue;
      int64_t r[4], *q = (int64_t *)b; r[0] = q[0]; r[2] = n + 28; r[3] = q[1]; r[1] = 0;
      for (struct cmsghdr *h = CMSG_FIRSTHDR(&m); h; h = CMSG_NXTHDR(&m, h)) if (h->cmsg_type == SCM_TIMESTAMPNS) { struct timespec *t = (void *)CMSG_DATA(h); r[1] = t->tv_sec * 1000000000LL + t->tv_nsec; }
      fwrite(r, 8, 4, f);
    }
    fclose(f);
  }
}

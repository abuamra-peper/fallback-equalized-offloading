// Post hoc check of the loss generator alone: same function and seeding as netemu.c, 100 million draws over 1,000 seeds.
#include <stdint.h>
#include <stdio.h>
static double uni(uint64_t *s) {
  uint64_t z = (*s += 0x9E3779B97F4A7C15ULL);
  z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL; z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
  return ((z ^ (z >> 31)) >> 11) * 0x1.0p-53;
}
int main(void) {
  long n = 0, k = 0; double chi = 0;
  for (int seed = 0; seed < 1000; seed++) for (int link = 0; link < 4; link++) {
    uint64_t s = (uint64_t)seed * 8 + link; uni(&s); long c = 0;
    for (int i = 0; i < 25000; i++) { uni(&s); c += uni(&s) < 0.05; }
    n += 25000; k += c; chi += (c - 1250.0) * (c - 1250.0) / 1187.5;
  }
  printf("draws %ld lost %.6f (sd %.6f) variance ratio across streams %.4f (sd 0.0224)\n", n, (double)k / n, 0.000021794, chi / 4000);
}

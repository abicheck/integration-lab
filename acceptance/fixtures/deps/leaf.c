int leaf_a(int x) { return x; }
#ifndef dropped
int leaf_b(int x) { return x; }
#endif
#ifndef unused
int leaf_c(int x) { return x; }
#endif
#ifdef added
int leaf_d(int x) { return x; }
#endif

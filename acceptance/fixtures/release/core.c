int core_add(int a, int b) { return a + b; }
#if !defined DROP_MUL && !defined MOVE_MUL
int core_mul(int a, int b) { return a * b; }
#endif
#ifdef ADD_POW
int core_pow(int a, int b) { int r = 1; while (b-- > 0) r *= a; return r; }
#endif

int lib_keep(int x) { return x; }
#if RELEASE < 3
int lib_old(int x) { return x; }
#endif
#if RELEASE != 2
int lib_flicker(int x) { return x; }
#endif
#if RELEASE >= 2
int lib_new(int x) { return x; }
#endif

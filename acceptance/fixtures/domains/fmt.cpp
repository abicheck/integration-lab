namespace fmt { int pad(int n) { return n; } }
extern "C" {
int fmt_int(int n) { return n; }
#ifdef V2
int fmt_hex(int n) { return n; }
#else
int fmt_old(int n) { return n; }
#endif
}

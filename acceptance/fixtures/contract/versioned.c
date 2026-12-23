#define PASTE(a, b) a##_##b
#define NAME(a, b) PASTE(a, b)
int NAME(lab_open, VER)(int x) { return x; }
int NAME(lab_close, VER)(int x) { return x; }
int NAME(lab_read, VER)(int x) { return x; }
int NAME(lab_write, VER)(int x) { return x; }
#ifndef DROP
int lab_flush(int x) { return x; }
#endif

/* The .symver picks the glibc node, so the floor does not depend on the host. */
extern void *lib_memcpy(void *, const void *, unsigned long);
__asm__(".symver lib_memcpy, memcpy@" NODE);
int copy_block(char *out, const char *in) { lib_memcpy(out, in, 16); return out[0]; }

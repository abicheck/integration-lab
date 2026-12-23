#include <string.h>
int copy_name(char *out, unsigned long n, const char *in) {
    char buf[64];
    strncpy(buf, in, n);
    memcpy(out, buf, sizeof buf);
    return (int)strlen(out);
}

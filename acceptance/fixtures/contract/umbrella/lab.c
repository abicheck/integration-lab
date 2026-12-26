#include "include/lab.h"
int lab_open(int flags) { return flags; }
#ifndef DROP
int lab_read(int fd) { return fd; }
#endif
#ifndef DROP_SEEK
int lab_seek(int fd) { return fd; }
#endif

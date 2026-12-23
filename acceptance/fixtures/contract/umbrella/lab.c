#include "include/lab.h"
int lab_open(int flags) { return flags; }
#ifndef DROP
int lab_read(int fd) { return fd; }
#endif

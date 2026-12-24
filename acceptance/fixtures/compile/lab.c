#include "lab.h"
int lab_always(struct lab_item *item, dep_t dep, sys_t sys) { return item->tag + dep + (int)sys; }
int lab_feature(size_t n) { return (int)n; }
int lab_cxx20(int n) { return n; }
int lab_c_only(int n) { return n; }

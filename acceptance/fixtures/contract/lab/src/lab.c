#include "lab.h"
#include "internal.h"
int lab_open(int flags) { struct lab_cache cache = {flags}; return lab_cache_size(&cache); }
int lab_cache_size(struct lab_cache *cache) { return cache->size; }
#ifndef DROP
int lab_debug_dump(void) { return 7; }
#endif

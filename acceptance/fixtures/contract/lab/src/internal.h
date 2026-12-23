#ifndef LAB_INTERNAL_H
#define LAB_INTERNAL_H
struct lab_cache {
  int size;
#ifdef GROW
  int hits;
#endif
};
int lab_cache_size(struct lab_cache *cache);
#ifndef DROP
int lab_debug_dump(void);
#endif
#endif

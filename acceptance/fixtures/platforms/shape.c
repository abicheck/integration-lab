#if defined(WIDER)
#include "shape_v2.h"
#elif defined(NO_SCALE)
#include "shape_removed.h"
#else
#include "shape_v1.h"
#endif
int shape_area(struct shape *s) { return s->width * s->height; }
#ifndef NO_SCALE
int shape_scale(struct shape *s, int by) { return s->width *= by; }
#endif

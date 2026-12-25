#include "api.h"
int lab_debug;
int lab_plot(const struct point *p, union cell c, enum color color) { return p->x + c.i + color; }
int lab_span(const struct range *r) { return r->to - r->from; }
const char *lab_name(int id) { return id ? "one" : "none"; }
int lab_fixed(anchor *a) { return a->at.x; }

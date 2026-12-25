#include "api.h"
int lab_trace;
static const char *names[] = {"none", "one"};
int lab_plot(const struct point *p, union cell c, enum color color) { return p->x + c.i + color; }
int lab_show(const struct window *w) { return w->right - w->left; }
const char **lab_name(int id) { return &names[id != 0]; }
int lab_fixed(anchor *a) { return a->at.x; }

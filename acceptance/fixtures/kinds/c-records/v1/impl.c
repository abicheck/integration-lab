#include "api.h"
int lab_level = 1; const int lab_limit = 2;
int lab_log(const char *f) { return *f; }
void lab_fill(int *o) { *o = 1; }
int lab_use(struct flags *a, union value *b, struct packed *c, struct packet *d, struct handle *e, enum state s) { return a->mode + b->i + c->i + d->n + e->fd + s; }

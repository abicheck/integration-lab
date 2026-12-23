#include "grow_v2.h"
struct lab_point lab_origin;
struct lab_point lab_make(lab_id id) { struct lab_point p = {0}; p.x = id; return p; }
int lab_use(struct lab_holder *h) { return (int)h->id; }

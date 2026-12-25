#include "api.h"
int use(Same *m, Reordered *r, Rooted *o, Holder *) { return m->own + r->own + o->own; }
int pass(Pinned p) { return p.a; }
int Holder::size() { return 1; }
int Holder::take() && { return 1; }
Pinned::~Pinned() {}
int Holder::make(int x) { return x; }

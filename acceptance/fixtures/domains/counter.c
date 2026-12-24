#ifdef V2
#define ATOMIC _Atomic
#define BITS 40
#else
#define ATOMIC
#define BITS 24
#endif
struct counter { ATOMIC int value; unsigned _BitInt(BITS) mask; };
int counter_get(struct counter *c) { return c->value; }
int counter_mask(_BitInt(BITS) m) { return (int)m; }

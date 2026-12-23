#include "shape_v1.h"
int main(void) {
    struct shape s = {1, 2};
#ifdef USE_SCALE
    return shape_scale(&s, 3);
#else
    return shape_area(&s);
#endif
}

#pragma once

// Only this body differs between v1 and v2. The library never calls it, so
// neither the binary nor the declaration changes; consumers compile it in.
inline int lab_scale(int value) { return value * 2; }

int lab_stable_api();

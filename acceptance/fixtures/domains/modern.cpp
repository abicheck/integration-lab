#ifdef V2
#include "modern_v2.hpp"
int text_length(const char8_t *text) { return text[0] != 0; }
#else
#include "modern_v1.hpp"
int text_length(const char *text) { return text[0] != 0; }
#endif
int build_id() { return 7; }

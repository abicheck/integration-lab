#include "uni.h"
int CAT(uni_length, UNI_VERSION)(const char *text) { return text[0]; }
int CAT(uni_upper, UNI_VERSION)(int c) { return c - 32; }
int CAT(uni_lower, UNI_VERSION)(int c) { return c + 32; }
int CAT(uni_open, UNI_VERSION)(void) { return 0; }

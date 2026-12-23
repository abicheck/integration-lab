#pragma once
#define CAT_(a, b) a##_##b
#define CAT(a, b) CAT_(a, b)
#ifdef __cplusplus
extern "C" {
#endif
int CAT(uni_length, UNI_VERSION)(const char *text);
int CAT(uni_upper, UNI_VERSION)(int c);
int CAT(uni_lower, UNI_VERSION)(int c);
int CAT(uni_open, UNI_VERSION)(void);
#ifdef __cplusplus
}
#endif

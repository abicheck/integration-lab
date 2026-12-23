#ifndef LAB_H
#define LAB_H
#include <stddef.h>
#include <lab_dep.h>
#include <lab_sys.h>
enum lab_color { LAB_RED, LAB_BLUE };
struct lab_item { enum lab_color color; char tag; };
#ifdef __cplusplus
extern "C" {
#endif
int lab_always(struct lab_item *item, dep_t dep, sys_t sys);
#ifdef LAB_FEATURE
int lab_feature(size_t n);
#endif
#if defined(__cplusplus) && __cplusplus >= 202002L
int lab_cxx20(int n);
#endif
#ifndef __cplusplus
int lab_c_only(int n);
#endif
#ifdef __cplusplus
}
#endif
#endif

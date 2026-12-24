#ifndef LAB_H
#define LAB_H
#include <stddef.h>
#include <lab_dep.h>
struct lab_conf { dep_t mode; size_t len; };
int lab_open(struct lab_conf *conf);
#ifdef LAB_EXPERT
int lab_expert(int level);
#endif
#endif

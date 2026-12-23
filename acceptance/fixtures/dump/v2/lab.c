#define LAB_EXPERT
#include "lab.h"
int lab_open(struct lab_conf *conf) { return conf->mode + conf->extra; }
long lab_expert(int level) { return level; }

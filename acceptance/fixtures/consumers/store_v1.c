#include "store_v1.h"
int store_open(int id) { return id + 1; }
int store_read(int id) { return id + 2; }
int store_legacy(int id) { return id + 3; }

#ifndef LAB_H
#define LAB_H
/* Which files a user includes, and what the preprocessor finds in them. */
#include <stddef.h>
#include "lab_types.h"
#define LAB_VERSION "1.0.0"
#define LAB_LIMIT 64
#define LAB_SCALE(x) ((x) * 2)
int lab_open(int id);
#endif

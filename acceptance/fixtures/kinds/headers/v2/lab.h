#ifndef LAB_H
#define LAB_H
/* Which files a user includes, and what the preprocessor finds in them. */
#define LAB_VERSION "2.0.0"
enum { LAB_LIMIT = 64 };
#define LAB_SCALE(x) ((x) + (x))
#define LAB_HAS_TRACE 1
int lab_open(int id);
#endif

#pragma once
struct handle;
struct flags { unsigned mode : 4; unsigned level : 4; };
union value { int i; double f; };
struct __attribute__((packed)) packed { char c; int i; };
struct packet { int n; long data[]; };
struct handle;
enum state { idle, busy };
extern long lab_level;
extern int lab_limit;
int lab_log(const char *fmt, ...);
void lab_fill(int **out);
#define LAB_MAX 32
int lab_use(struct flags *, union value *, struct packed *, struct packet *, struct handle *, enum state);

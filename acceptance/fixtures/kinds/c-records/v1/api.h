#pragma once
struct handle;
struct flags { unsigned mode : 3; unsigned level : 5; };
union value { int i; float f; };
struct packed { char c; int i; };
struct packet { int n; short data[]; };
struct handle { int fd; };
enum state { idle, busy, done };
extern int lab_level;
extern const int lab_limit;
int lab_log(const char *fmt);
void lab_fill(int *out);
#define LAB_MAX 16
#define LAB_OLD 1
int lab_use(struct flags *, union value *, struct packed *, struct packet *, struct handle *, enum state);

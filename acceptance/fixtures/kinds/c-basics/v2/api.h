#pragma once
// Everyday edits to a C header.
struct point { int x; int y; };
struct window { int left; int right; };
union cell { int i; double d; };
enum color { red, green, blue };
typedef struct { struct point at; } anchor;
typedef int lab_id;
extern int lab_trace;
int lab_plot(const struct point *p, union cell c, enum color color);
int lab_show(const struct window *w);
const char **lab_name(int id);
int lab_fixed(anchor *a);

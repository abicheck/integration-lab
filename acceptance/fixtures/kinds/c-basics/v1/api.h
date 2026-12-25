#pragma once
// Everyday edits to a C header.
struct point { int x; int y; int z; };
struct range { int from; int to; };
union cell { int i; float f; };
enum color { red, green };
typedef struct { struct point at; } anchor;
extern int lab_debug;
int lab_plot(const struct point *p, union cell c, enum color color);
int lab_span(const struct range *r);
const char *lab_name(int id);
int lab_fixed(anchor *a);

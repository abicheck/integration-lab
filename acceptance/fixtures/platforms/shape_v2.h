#ifndef SHAPE_H
#define SHAPE_H
#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API
#endif
struct shape { int width; int depth; int height; };
API int shape_area(struct shape *s);
API int shape_scale(struct shape *s, int by);
#endif

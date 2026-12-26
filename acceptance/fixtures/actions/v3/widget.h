#ifndef LAB_WIDGET_H
#define LAB_WIDGET_H
#include "widget_types.h"
#define WIDGET_LIMIT 64
#ifdef __cplusplus
extern "C" {
#endif
int widget_open(widget_id id);
int widget_close(widget_id id);
int widget_legacy(widget_id id);
int widget_extra(widget_id id);
#ifdef __cplusplus
}
#endif
#endif

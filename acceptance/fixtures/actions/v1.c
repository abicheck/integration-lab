#include "v1.h"
int widget_open(widget_id id) { return id; }
int widget_close(widget_id id) { return -id; }
int widget_legacy(widget_id id) { return id + 1; }

#include "v3/widget.h"
int widget_open(widget_id id) { return id; }
int widget_close(widget_id id) { return -id; }
int widget_legacy(widget_id id) { return id + 1; }
int widget_extra(widget_id id) { return id + 3; }

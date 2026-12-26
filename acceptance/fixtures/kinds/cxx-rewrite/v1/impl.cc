#include "api.h"
Row::Row(int c, int) : columns(c) {}
int Tree::size() const { return 0; }
int row_sum(const Row &row) { return row.columns; }

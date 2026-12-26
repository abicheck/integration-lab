#include "api.h"
Span::Span(int f) : from(f), to(f) {}
Row::Row(int c, int) : columns(c) {}
Row::Row(std::initializer_list<int> cells) : columns(static_cast<int>(cells.size())) {}
int Tree::size() const { return 0; }
int row_sum(const Row &row) { return row.columns; }

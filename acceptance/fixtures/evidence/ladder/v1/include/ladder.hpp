#pragma once
struct Item { int id; };
int run(const Item *item, int flags = 1);
int util(int value);
inline int half(int value) { return value / 2; }

#pragma once
struct Item { int id; int extra; };
int run(const Item *item, int flags = 2);
int util(int value);
inline int half(int value) { return value / 3; }

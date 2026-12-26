#pragma once
// Changes that a compiler applies to user code only when it is built again.
#include <initializer_list>
struct Span { int from; int to; };
class Row {
public:
    Row(int columns, int fill);
    int columns;
};
class Tree {
public:
    struct Node { int depth; };
    int size() const;
protected:
    struct Cursor { int at; };
};
union Value { int number; float real; };
constexpr int square(int x) { return x * x; }
template <class T, class U> struct Pair { T first; U second; };
template <class T> struct Traits { static constexpr int bits = 0; };
template <class T> T largest(T a, T b) { return a < b ? b : a; }
int row_sum(const Row &row);

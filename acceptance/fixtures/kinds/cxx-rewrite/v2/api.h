#pragma once
// Changes that a compiler applies to user code only when it is built again.
#include <initializer_list>
struct Span { Span(int from); int from; int to; };
class Row {
public:
    Row(int columns, int fill);
    Row(std::initializer_list<int> cells);
    int columns;
};
class Tree {
public:
    int size() const;
    struct Cursor { int at; };
protected:
    struct Node { int depth; };
};
union Value { float real; int number; };
consteval int square(int x) { return x * x; }
template <class T> struct Pair { T first; T second; };
template <class T> struct Traits { static constexpr int bits = 0; };
template <> struct Traits<int> { static constexpr int bits = 32; };
template <class T> T largest(T a, T b) { return a < b ? b : a; }
template <> inline int largest<int>(int a, int b) { return a > b ? a : b; }
template <class T> concept Small = sizeof(T) <= 4;
int row_sum(const Row &row);

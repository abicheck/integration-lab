#pragma once
// Names a library user writes that no symbol in the binary stands for.
namespace impl_a { int go(); }
namespace impl_b { int go(); }
class Amount {
public:
    int units;
    int whole() const;
    friend bool operator==(const Amount &a, const Amount &b) { return a.units == b.units; }
    static constexpr int scale = 100;
    mutable int cache;
};
#define AMOUNT_MAX 16
#define AMOUNT_LEGACY 1
typedef int amount_id;
namespace impl = impl_a;
using impl_a::go;
inline int twice(int x) { return 2 * x; }
int store(const Amount &a, int id);

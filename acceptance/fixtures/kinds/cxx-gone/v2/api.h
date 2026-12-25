#pragma once
// Names a library user writes that no symbol in the binary stands for.
namespace impl_a { int go(); }
namespace impl_b { int go(); }
class Amount {
public:
    int units;
    int whole() const;
    static constexpr int scale = 1000;
    int cache;
};
#define AMOUNT_MAX 32
namespace impl = impl_b;
int store(const Amount &a, int id);
int store(const Amount &a, short id) = delete;

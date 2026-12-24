#include "v2.hpp"
namespace lab {
int Codec::encode(int value) const { return value; }
int Codec::reset() const { return 0; }
int Codec::decode(int value) const { return value; }
template struct Box<int>;
inline namespace v2 { int stamp() { return 2; } }
int use(const Codec &codec, const Box<int> &box) { return codec.encode(box.get()); }
}

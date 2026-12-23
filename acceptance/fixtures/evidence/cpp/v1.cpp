#include "v1.hpp"
namespace lab {
int Codec::encode(int value) const { return value; }
int Codec::decode(int value) const { return value; }
template struct Box<int>;
inline namespace v1 { int stamp() { return 1; } }
int use(const Codec &codec, const Box<int> &box) { return codec.encode(box.get()); }
}

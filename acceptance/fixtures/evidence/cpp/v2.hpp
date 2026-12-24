#pragma once
namespace lab {
class Codec {
public:
  virtual int encode(int value) const;
  virtual int reset() const;
  virtual int decode(int value) const;
  int level;
};
template <class T> struct Box {
  T value;
  T fallback;
  T get() const { return value; }
};
extern template struct Box<int>;
inline namespace v2 { int stamp(); }
int use(const Codec &codec, const Box<int> &box);
}

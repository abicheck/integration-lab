#include "leak_v1.hpp"
int lab::Stream::length() const { return buffer_.size; }
int lab::open(const Stream& stream) { return stream.length(); }

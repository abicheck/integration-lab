#pragma once
namespace lab {
namespace detail { struct Buffer { int size; }; }
class Stream {
public:
    int length() const;
private:
    detail::Buffer buffer_;
};
int open(const Stream& stream);
}  // namespace lab

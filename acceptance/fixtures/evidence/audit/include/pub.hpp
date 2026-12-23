#pragma once
#include "../internal/impl.hpp"
struct Shared {
  int a;
#ifdef WIDE
  int b;
#endif
};
detail::Impl make_impl();
int promised();
int used(const Shared *shared);

#include "pub.hpp"
detail::Impl make_impl() { return {}; }
int used(const Shared *shared) { return shared->a; }

#pragma once
#include <type_traits>
template <class T> int width(T) {
    static_assert(std::is_integral_v<T>);  // C++17
    return sizeof(T);
}
extern "C" int traits_id(int x);

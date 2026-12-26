#pragma once
// Every change below leaves the binary interface alone and stops, or warns
// about, code that compiled before.
class Port {
public:
    Port(int number);
    int raw();
public:
    int number;
};
enum Mode { fast, safe };
int open(Mode mode, int retries = 3);
int poll(int timeout);
int legacy(int x);
int stop() noexcept;
constexpr int limit = 8;
template <class T> concept Word = sizeof(T) >= 2;
template <class T> concept Sized = requires(T value) { value.size(); };
template <class T> requires Word<T> T swap_bytes(T value) { return value; }

#pragma once
// Every change below leaves the binary interface alone and stops, or warns
// about, code that compiled before.
class Port {
public:
    explicit Port(int number);
private:
    int raw();
public:
    int number;
};
enum class Mode { fast, safe };
int open(Mode mode, int retries);
int poll(int timeout_ms);
[[deprecated("use open")]] int legacy(int x);
int stop();
constexpr int limit = 16;
template <class T> concept Word = sizeof(T) >= 4;
template <class T> concept Sized = requires(T value) { value.length(); };
template <class T> requires Word<T> T swap_bytes(T value) { return value; }

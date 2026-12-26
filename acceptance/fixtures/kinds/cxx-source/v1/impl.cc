#include "api.h"
Port::Port(int n) : number(n) {}
int Port::raw() { return number; }
int open(Mode, int retries) { return retries; }
int poll(int t) { return t; }
int legacy(int x) { return x; }
int stop() noexcept { return 0; }

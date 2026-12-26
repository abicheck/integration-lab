#include "api.h"
Codec::~Codec() {}
int Codec::decode(int b) { return b; }
int Codec::reset() { return 0; }
Sink::~Sink() {}
int Sink::write(int b) { return b; }
int Sink::close() { return 0; }
int Clock::now() { return ticks; }
Closed::~Closed() {}
int Codec::flush() { return 0; }
int Clock::tick() { return ++ticks; }

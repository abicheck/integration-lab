#include "session.hpp"
Session::Session(int value) : id(value) {}
int Session::get() const { return id; }

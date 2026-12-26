#include "api.h"
int impl_a::go() { return 1; }
int impl_b::go() { return 2; }
int Amount::whole() const { return units; }
int store(const Amount &a, int id) { return a.units + id; }

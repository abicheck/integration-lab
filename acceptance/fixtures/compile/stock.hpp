#pragma once
#include <cmath>
#include <cstdlib>
#include <memory>
#include <string>
#include <vector>
#include <math.h>
#include <stdlib.h>
namespace stock {
struct Options { std::string name; std::vector<int> sizes; };
double scale(const Options &options, _Float64 factor);
std::unique_ptr<Options> parse(const std::string &text);
}

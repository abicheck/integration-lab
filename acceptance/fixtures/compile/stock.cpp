#include "stock.hpp"
namespace stock {
double scale(const Options &options, _Float64 factor) { return std::sqrt(factor) * options.sizes.size(); }
std::unique_ptr<Options> parse(const std::string &text) { return std::make_unique<Options>(Options{text, {}}); }
}

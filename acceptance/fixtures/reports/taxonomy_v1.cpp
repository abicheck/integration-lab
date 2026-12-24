#include "taxonomy_v1.h"
namespace lab {
Shape::~Shape() {}
double Shape::area() const { return 0; }
void Shape::draw() {}
int legacy(int code) { return code; }
int norm(const Point& p) { return p.x * p.x + p.y * p.y; }
int dot(const Point& a, const Point& b) { return a.x * b.x + a.y * b.y; }
int apply(const Config& config) { return config.timeout + config.verbosity; }
int paint(Color color) { return color; }
int count() { return 1; }
}  // namespace lab

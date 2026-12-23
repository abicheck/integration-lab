#include "taxonomy_v2.h"
namespace lab {
Shape::~Shape() {}
double Shape::area() const { return 0; }
double Shape::perimeter() const { return 0; }
void Shape::draw() {}
int norm(const Point& p) { return p.x * p.x + p.y * p.y + p.z * p.z; }
int dot(const Point& a, const Point& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
int apply(const Config& config) { return config.timeout + config.log_level; }
int paint(Color color) { return color; }
long count() { return 1; }
int fresh() { return 3; }
}  // namespace lab

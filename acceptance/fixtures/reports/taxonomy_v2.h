#ifndef LAB_TAXONOMY_H
#define LAB_TAXONOMY_H
namespace lab {
struct Point { int x; int y; int z; };
struct Config { int timeout; int log_level; };
enum Color { RED = 0, GREEN = 5, BLUE = 2 };
class Shape {
public:
    virtual ~Shape();
    virtual double area() const;
    virtual double perimeter() const;
    virtual void draw();
};
int norm(const Point& p);
int dot(const Point& a, const Point& b);
int apply(const Config& config);
int paint(Color color);
long count();
int fresh();
}  // namespace lab
#endif

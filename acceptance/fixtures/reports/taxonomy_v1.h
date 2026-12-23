#ifndef LAB_TAXONOMY_H
#define LAB_TAXONOMY_H
namespace lab {
struct Point { int x; int y; };
struct Config { int timeout; int verbosity; };
enum Color { RED = 0, GREEN = 1, BLUE = 2 };
class Shape {
public:
    virtual ~Shape();
    virtual double area() const;
    virtual void draw();
};
int legacy(int code);
int norm(const Point& p);
int dot(const Point& a, const Point& b);
int apply(const Config& config);
int paint(Color color);
int count();
}  // namespace lab
#endif

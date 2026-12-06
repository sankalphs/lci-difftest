#include "shapes.hpp"

double area(const Rect &r) { return r.w * r.h; }

// planted bug: forgets one side
double perimeter(const Rect &r) { return 2 * r.w + r.h; }

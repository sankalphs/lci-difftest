#include <iostream>
#include "shapes.hpp"

int main() {
    Rect r{3, 4};
    double p = perimeter(r);
    if (p != 14) {
        std::cerr << "perimeter: got " << p << ", want 14\n";
        return 1;
    }
    return 0;
}

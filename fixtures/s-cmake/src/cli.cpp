#include <iostream>
#include "shapes.hpp"

int main() {
    Rect r{3, 4};
    std::cout << "area=" << area(r) << "\n";
    return 0;
}

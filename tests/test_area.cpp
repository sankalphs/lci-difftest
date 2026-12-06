#include <iostream>
#include "shapes.hpp"

int main() {
    Rect r{3, 4};
    if (area(r) != 12) {
        std::cerr << "area wrong\n";
        return 1;
    }
    std::cout << "area ok\n";
    return 0;
}

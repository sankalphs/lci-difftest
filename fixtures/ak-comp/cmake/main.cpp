#include <map>
#include <string>
#include <vector>

struct Item { int price; };

int main() {
    std::map<Item, std::string> m;
    Item a{1};
    m[a] = "x";
    return 0;
}

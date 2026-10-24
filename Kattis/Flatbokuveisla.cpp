#include <iostream>

int main(void)
{
    std::ios_base::sync_with_stdio(false);
    std::cin.tie(NULL);

    unsigned n,m;
    std::cin >> n >> m;
    std::cout << (n%m) << std::endl;

}
#include <iostream>

int main(void)
{
    std::ios_base::sync_with_stdio(false);
    std::cin.tie(NULL);

    unsigned x;
    std::cin >> x;
    std::cout << (x*x)%10 << std::endl;
    return 0;
}
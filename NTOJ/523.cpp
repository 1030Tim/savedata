#include <iostream>

int main(void)
{
    std::ios_base::sync_with_stdio(false);
    std::cin.tie(NULL);

    unsigned long long x;
    std::cin >> x; 
    std::cout << (x/10)%10 << std::endl;
    return 0;
}
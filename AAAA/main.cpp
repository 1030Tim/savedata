#include "LinearRegression.hpp"
#include <iostream>

int main(void)
{
    double y = 20, x = 10;
    double mins = 10000000, mins_w = -1, mins_b = -1;
    for (double w = 0; w<100; ++w)
    {
        for (double b = 0; b<100; ++b)
        {
            if (mins > costfunction(w,x,b,y))
            {
                mins = costfunction(w,x,b,y);
                mins_w = w;
                mins_b = b;
            }
        }
    }
    std::cout << mins_w << " " << mins_b << std::endl;
    std::cout << ((mins_w*x)+mins_b) << std::endl;
    return 0;
}
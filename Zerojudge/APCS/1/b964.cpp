#include <iostream>
using namespace std;
int main()
{
    int n, arr[100];
    cin >> n;
    for (int i = 0; i<n; ++i)
    {
        cin >> arr[i];
    }
    int sorce_max = -1, sorce_min = 10000;

    for (int i = 0; i<n; ++i)
    {
        for (int j = 0; j<n-1-i; ++j)
        {
            if (arr[j] > arr[j+1])
            {
                int temp = arr[j];
                arr[j] = arr[j+1];
                arr[j+1] = temp;
            }
        }
        if (arr[i] >= 60 && arr[i] < sorce_min) sorce_min = arr[i];  
        if (arr[i] < 60 && arr[i] > sorce_max) sorce_max = arr[i];
    }

    for (int i = 0; i<n-1; ++i)
    {
        cout << arr[i] << " ";
    }
    cout << arr[n-1] << "\n";


    if ((sorce_max!=-1)) cout << sorce_max << "\n";
    else cout << "best case" << "\n";
    if ((sorce_min!=10000)) cout << sorce_min << "\n";
    else cout << "worst case" << "\n";
    return 0;
}
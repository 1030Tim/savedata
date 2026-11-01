#include <iostream>
using namespace std;

int top = -1;
int stack1[10];

void push(int value)
{
    stack1[++top] = value;
}

int pop()
{
    return stack1[top--];
}

int main()
{
    ios_base::sync_with_stdio(false);
    cin.tie(NULL);

    for (int i = 0; i<10; ++i)
    {
        push(i);
    }

    for (int i = 0; i<10; ++i)
    {
        cout << pop() << " ";
    }
}
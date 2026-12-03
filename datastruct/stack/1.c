#include <stdio.h>

int stack[10];

int top = -1;

void push(int value) // 放入
{
    
}

int Empty() // 檢查有沒有值
{
    return (top>0)?0:1;
}
int pop() // 拿出
{
    int value = stack[top];
    stack[top--] = -1;
    return value;
}

int full() // 檢查有沒有滿
{
    return (top < 10) : 1, 0;
}
#include <iostream>
using namespace std;


struct Node
{
    int value;
    Node *next;
    Node *left;
} Node;

struct Node *head = NULL, *tail = NULL;

void push(int val)
{
    struct Node *newNode = (struct Node*)malloc(sizeof(struct Node));
        newNode->value = val;
        newNode->next = NULL;
        newNode->left = NULL;

        if (head == NULL)
        {
            head = newNode;
            tail = newNode;
        }
        else
        {
            tail->next = newNode;
            newNode->left = tail;
            tail = newNode;
        }
}

int pop()
{
    int temp = tail->value;
    struct Node *templike = tail;
    if (tail != head)
    {
        tail->left->next = NULL;
        tail = tail->left;
    }
    else
    {
        head = NULL;
        tail = NULL;
    }
    free(templike);
    return temp;
}

int main()
{
    int n = 10;

    for (int i = 0; i<10; ++i)
    {
        push(i);
    }
    for (int i = 0; i<10; ++i)
    {
        cout << pop() << " ";
    }

}
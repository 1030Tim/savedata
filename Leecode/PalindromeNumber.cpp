// https://leetcode.com/problems/palindrome-number/description/
#include <iostream>
struct ListNode {
    int val;
    struct ListNode *next;
};

ListNode *input(int n)
{
    struct ListNode *head = NULL, *tail = NULL;
    
    while (n--)
    {
        struct ListNode *newNode = (struct ListNode*)malloc(sizeof(struct ListNode));
        std::cin >> newNode->val;

        newNode->next = NULL;
        

        if (head == NULL)
        {
            head = newNode;
            tail = newNode;
        }
        else
        {
            tail->next = newNode;
            tail = newNode;
        }
    }
    return head;
}

void print(struct ListNode *head)
{
    for (struct ListNode *p = head; p!=NULL; p = p->next)
    {
        std::cout << p->val << " ";
    }
    puts("");
}


int transNumber(struct ListNode *list)
{
    int number = 0;
    struct ListNode *p = list;
    while (p!=NULL)
    {
        number += p->val;
        number *= 10;
        p = p->next;
    }
    int temp = 0;
    while (number)
    {
        temp += (number%10);
        number/=10;
        temp *= 10;
    }
    number = temp;
    return number/10;
}


int main()
{   
    struct ListNode *l1 = input(4);
    struct ListNode *l2 = input(4);
    int l1Number = transNumber(l1);
    int l2Number = transNumber(l2);
    int sums = l1Number+l2Number;

    struct ListNode *head = NULL, *tail = NULL;
    while (sums)
    {

        struct ListNode *newNode = (struct ListNode *)malloc(sizeof(struct ListNode));
        newNode->val = sums%10;
        sums/=10;
        newNode->next = NULL;

        if (head == NULL)
        {
            head = newNode;
            tail = newNode;
        }
        else
        {
            tail->next = newNode;
            tail = newNode;
        }

    }
}
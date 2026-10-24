#include <iostream>
using namespace std;

typedef struct Node 
{
    int value;
    Node *left;
    Node *right;
} Node;




Node *input(int n)
{
    Node *head = NULL;
    Node *tail = NULL;

    while (n--)
    {
        Node *newNode = (Node*)malloc(sizeof(Node));
        cin >> newNode->value;
        newNode->left = NULL;
        newNode->right = NULL;

        if (head == NULL)
        {
            head = newNode;
            tail = newNode;
        }
        else
        {
            tail->right = newNode;
            newNode->left = tail;
            tail = newNode;
            
        }
    }
    return head;
}

void output(Node *head)
{
    for (Node *p = head; p!=NULL; p = p->right)
    {
        cout << p->value << " ";
    }
}

Node *towlist(Node *head1, Node *head2)
{
    Node *head = NULL, *tail = NULL;
    Node *p;
    for (p = head1; p!=NULL; p = p->right)
    {
        Node *newNode = (Node*)malloc(sizeof(Node));
        newNode->value = p->value;
        if (head == NULL)
        {
            head = newNode;
            tail = newNode;
            continue;
        }
        tail->right = newNode;
        newNode->left = tail;
        tail = newNode;
    }
    Node *k;
    for (k = head2; k!=NULL; k = k->right)
    {
        Node *newNode = (Node*)malloc(sizeof(Node));
        newNode->value = k->value;
        tail->right = newNode;
        newNode->left = tail;
        tail = newNode;
    }

    return head;
}


int main()
{
    ios_base::sync_with_stdio(false); // 關閉平行呼叫
    cin.tie(NULL); // 關閉cin cout 綁定

    int n;
    cin >> n;
    Node *Node1 = NULL;
    Node *Node2 = NULL;
    Node *Node3 = NULL;

    Node1 = input(n);
    Node2 = input(n);

    Node3 = towlist(Node1,Node2);
    puts("====================");
    output(Node3); 


    
    
}
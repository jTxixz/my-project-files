#include <stdio.h>

int main() {
    //receive two int from user and swap their values using temp var
    int num1, num2, temp;

    printf("enter first integer:  ");
    scanf("%d", &num1);
    printf("enter second integer:  ");
    scanf("%d", &num2);

    //display values before swap
    printf("before swap: num1 = %d, num2 = %d\n", num1, num2);

    //swap using temp var
    temp = num1;
    num1 = num2;
    num2 = temp;

    //display values after swap
    printf("after swap:  num1 = %d, num2 = %d\n", num1, num2);

    return 0;
}

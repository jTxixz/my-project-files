#include <stdio.h>

int main() {

    int n1,n2;

    printf("enter first int ");
    scanf("%d", &n1);

    printf("enter second int ");
    scanf("%d", &n2);

    //calcutation
    int sum = n1 + n2;
    int diff = n1 - n2;

    int product = n1 * n2;

    float quot = n1/n2;

    int reamin = n1 % n2;

    printf("sum: %d", sum);
    printf("Difference: %d\n", diff);
    printf("Product: %d\n", product);
    printf("Quotient: %f\n", quot);
    printf("Remainder: %d\n", reamin);
    

    return 0;

}
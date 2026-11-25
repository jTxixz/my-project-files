#include <stdio.h>

int main() {
    //asking the user to put 3 intgers using scanf
    int num1, num2, num3;
    printf("Enter three integers: ");
    scanf("%d %d %d", &num1, &num2, &num3);

    //! Calculate and display their sum, product, and average.
    int sum = num1 + num2 + num3;
    int product = num1 * num2 * num3;
    float average = (float)sum /3;

    //print the results
    printf("sum: %d\n", sum);
    printf("proudct: %d\n", product);
    printf("average: %f\n", average);
    return 0;
}
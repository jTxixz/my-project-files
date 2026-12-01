#include <stdio.h>

int main() {
    int a, b;
    scanf("%d %d", &a, &b);
    int quotient = a / b;
    int remainder = a % b;
    float float_result = (float)a / b;
    printf("%d %d %f", quotient, remainder, float_result);
    return 0;
}

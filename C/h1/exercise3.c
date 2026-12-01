#include <stdio.h>

int main() {
    int a, b;
    scanf("%d %d", &a, &b);
    int int_div = a / b;
    float float_div = (float)a / b;
    printf("%d %f", int_div, float_div);
    return 0;
}

#include <stdio.h>

int main() {
    float num;
    scanf("%f", &num);
    int integer = (int)num;
    float decimal = num - integer;
    printf("%d %f", integer, decimal);
    return 0;
}

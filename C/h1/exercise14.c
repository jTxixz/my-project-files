#include <stdio.h>

int main() {
    const int TWO = 2;
    float length, width;
    scanf("%f %f", &length, &width);
    float perimeter = TWO * (length + width);
    printf("%f %f %f", length, width, perimeter);
    return 0;
}

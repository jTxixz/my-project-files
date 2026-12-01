#include <stdio.h>

int main() {
    const float PI = 3.14159;
    float radius;
    scanf("%f", &radius);
    float area = PI * radius * radius;
    printf("%f %f", radius, area);
    return 0;
}

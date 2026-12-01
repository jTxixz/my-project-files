#include <stdio.h>

int main() {
    const float FACTOR = 9.0 / 5.0;
    const float OFFSET = 32;
    float celsius;
    scanf("%f", &celsius);
    float fahrenheit = (celsius * FACTOR) + OFFSET;
    printf("%f", fahrenheit);
    return 0;
}

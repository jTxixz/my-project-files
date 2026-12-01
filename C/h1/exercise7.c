#include <stdio.h>

int main() {
    int num;
    scanf("%d", &num);
    int d1 = num / 1000;
    int d2 = (num / 100) % 10;
    int d3 = (num / 10) % 10;
    int d4 = num % 10;
    int sum = d1 + d2 + d3 + d4;
    float average = (float)sum / 4;
    printf("%d %f", sum, average);
    return 0;
}

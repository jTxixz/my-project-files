#include <stdio.h>

int main() {
    const int DAYS_IN_YEAR = 365;
    float principal, rate;
    int days;
    scanf("%f %f %d", &principal, &rate, &days);
    float interest = (principal * rate * days) / (DAYS_IN_YEAR * 100);
    printf("%f", interest);
    return 0;
}

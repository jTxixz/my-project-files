#include <stdio.h>

int main() {
    int days;
    scanf("%d", &days);
    int years = days / 365;
    int remaining_days = days % 365;
    int months = remaining_days / 30;
    int days_left = remaining_days % 30;
    printf("%d %d %d", years, months, days_left);
    return 0;
}

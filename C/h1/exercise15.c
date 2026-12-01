#include <stdio.h>

int main() {
    const int PRICE_PER_UNIT = 50;
    const int SERVICE_CHARGE = 1000;
    int units;
    scanf("%d", &units);
    int electricity_cost = units * PRICE_PER_UNIT;
    int total_bill = electricity_cost + SERVICE_CHARGE;
    printf("%d %d", electricity_cost, total_bill);
    return 0;
}

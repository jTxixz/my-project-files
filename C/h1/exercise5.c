#include <stdio.h>

int main() {
    float price, discount;
    scanf("%f %f", &price, &discount);
    float discount_amount = price * (discount / 100);
    float final_price = price - discount_amount;
    printf("%f %f", discount_amount, final_price);
    return 0;
}

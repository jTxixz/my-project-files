#include <stdio.h>


int main() {
    //receive product name, unit price, quantity, discount %
    //calculate total price, discount amount, final payment
    char name[100];
    float unitPrice, totalPrice, discountPercent, discountAmount, finalPayment;
    int quantity;

    printf("enter product name:  ");
    fgets(name, sizeof(name), stdin);
    //name[strcspn(name, "\n")] = '\0';

    printf("enter unit price:  ");
    scanf("%f", &unitPrice);
    printf("enter quantity:  ");
    scanf("%d", &quantity);
    printf("enter discount percentage:  ");
    scanf("%f", &discountPercent);

    totalPrice = unitPrice * quantity;
    discountAmount = totalPrice * discountPercent / 100;
    finalPayment = totalPrice - discountAmount;

    printf("product: %s\n", name);
    printf("total price: %.2f\n", totalPrice);
    printf("discount amount: %.2f\n", discountAmount);
    printf("final payment: %.2f\n", finalPayment);

    return 0;
}

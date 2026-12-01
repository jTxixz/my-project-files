#include <stdio.h>

int main() {
    //receive a three-digit positive int and display it in reverse order
    int num, hundreds, tens, ones, reversed;

    printf("enter a three-digit positive integer:  ");
    scanf("%d", &num);

    hundreds = num / 100;
    tens = (num / 10) % 10;
    ones = num % 10;
    reversed = ones * 100 + tens * 10 + hundreds;

    printf("reversed number: %d\n", reversed);

    return 0;
}

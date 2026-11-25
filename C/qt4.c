#include <stdio.h>

int main() {
    //receive a three-digit positive int, separate digits and calculate sum
    int num, hundreds, tens, ones;

    printf("enter a three-digit positive integer:  ");
    scanf("%d", &num);

    //separate digits
    hundreds = num / 100;
    tens = (num / 10) % 10;
    ones = num % 10;

    //display digits and their sum
    printf("hundreds: %d\ntens: %d\nones: %d\nsum of digits: %d\n",
           hundreds, tens, ones, hundreds + tens + ones);

    return 0;
}

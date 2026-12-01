#include <stdio.h>

int main() {
    float salary, bonus_percent, tax_percent;
    scanf("%f %f %f", &salary, &bonus_percent, &tax_percent);
    float bonus = salary * (bonus_percent / 100);
    float tax = salary * (tax_percent / 100);
    float final_salary = salary + bonus - tax;
    printf("%f %f %f", bonus, tax, final_salary);
    return 0;
}

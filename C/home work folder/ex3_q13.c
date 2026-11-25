#include <stdio.h>

int main(){
    int num = 5;
    int div = 2;
    double exact_val = (double)num / div;
    int trunc_val = num / div;
    printf("%.2f\n", exact_val);
    printf("%d\n", trunc_val);
    return 0;
}

#include <stdio.h>

int main(){
    float total = 1.0f;
    total += 0.1f;
    total += 0.1f;
    total += 0.1f;
    printf("%.8f\n", total);
    return 0;
}

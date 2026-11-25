#include <stdio.h>

int main(){
    int x = 5;
    printf("%zu\n", sizeof(x = x + 10));
    printf("%d\n", x);
    return 0;
}

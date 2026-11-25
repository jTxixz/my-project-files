#include <stdio.h>

int main(){
    int item = 100;
    printf("%d\n", item);
    {
        {
            double item = 12.75;
            printf("%.2f\n", item);
        }
    }
    return 0;
}

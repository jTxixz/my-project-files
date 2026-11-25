#include <stdio.h>

int main() {
    //receive total seconds and convert to hours, minutes, remaining seconds
    int seconds, hours, minutes, remaining;

    printf("enter total seconds:  ");
    scanf("%d", &seconds);

    //convert
    hours = seconds / 3600;
    minutes = (seconds % 3600) / 60;
    remaining = seconds % 60;

    //display result
    printf("%d seconds = %d hours, %d minutes, %d seconds\n",
           seconds, hours, minutes, remaining);

    return 0;
}

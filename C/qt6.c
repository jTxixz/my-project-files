#include <stdio.h>

int main() {
    //receive student's age and grade, display both
    int age;
    char grade;

    printf("enter age:  ");
    scanf("%d", &age);
    printf("enter grade:  ");
    scanf(" %c", &grade);  //space before %c skips leftover newline

    printf("age: %d\ngrade: %c\n", age, grade);

    return 0;
}

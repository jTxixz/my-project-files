#include <stdio.h>


int main() {
    //receive student's age and full name (may contain spaces)
    int age;
    char name[100];

    printf("enter age:  ");
    scanf("%d", &age);
    //consume leftover newline before fgets
    getchar();
    printf("enter full name:  ");
    fgets(name, sizeof(name), stdin);
    //remove trailing newline


    printf("age: %d\nname: %s\n", age, name);

    return 0;
}

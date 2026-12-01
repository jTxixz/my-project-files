#include <stdio.h>

int main() {
    //receive 3 diff int from user and displaying the lagrest and smallest num
    int num1, num2 ,num3;

    printf("enter three int:    ");
    scanf("%d%d%d", &num1,&num2,&num3);

    //! finding the largest and smallest of three of them without if statmnet!
    //! logic: wihout using if statement or any loop
    //? temp = num1 > num2  num1 : num2;
    //? largest = temp > num3  temp : num3;
    //? temp = num1 < num2  num1 : num2;
    //? smallest = temp < num3  temp : num3;
    
    //code here
    int temp;
    int lagrest;
    int smallest;
    
    //! without using if statement or any loop
    temp = num1 > num2  num1 : num2;
    lagrest = temp > num3  temp : num3;
    temp = num1 < num2  num1 : num2;
    smallest = temp < num3  temp : num3;



    //print the result
    
    printf("largest: %d\n", lagrest);
    printf("smallest: %d\n", smallest);

    return 0;
}
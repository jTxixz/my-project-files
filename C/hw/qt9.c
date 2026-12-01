#include <stdio.h>

int main() {
    //receive five subject marks, calculate total, average, percentage
    //each subject out of 100
    int m1, m2, m3, m4, m5;
    int total = 0;
    float average, percentage;
    int i;

    //! ask for the five subjects marks separtly 
    //! no looping or if or else!!
    //! no indexing!!

    printf("enter marks for subject 1, 2, 3, 4, 5: ");
    scanf("%d %d %d %d %d", &m1,&m2,&m3,&m4,&m5);

    //sum all marks!
    total = m1 + m2 + m3 + m4+ m5;

    average = total / 5.0;

    //! calculate percentage = total / 500 * 100
    percentage = (total / 500.0)*100;   //since each subject is out of 100

    printf("total marks: %d\naverage marks: %.2f\npercentage: %.2f%%\n", total, average, percentage);

    return 0;
}

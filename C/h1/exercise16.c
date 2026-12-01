#include <stdio.h>

int main() {
    const int SUBJECTS = 5;
    const int TOTAL_MARKS = 500;
    int m1, m2, m3, m4, m5;
    scanf("%d %d %d %d %d", &m1, &m2, &m3, &m4, &m5);
    int total = m1 + m2 + m3 + m4 + m5;
    float percentage = (float)total / TOTAL_MARKS * 100;
    printf("%d %f", total, percentage);
    return 0;
}

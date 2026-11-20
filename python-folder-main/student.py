class Student:
    def __init__(self,name,age):
        self.name = name
        self.age = age

    def showinfo(self):
        print("Name",self.name)
        print("Age",self.age)




import datetime
now = datetime.datetime.now()
print(now.strftime("%Y-%m-$d"))

import math
print(math.sqrt(25))
print(math.pi)

from collections import Counter
nums = [1,2,3,4,5]
print(Counter(nums))

import sample

print(sample.sum(5,3))

from day5 import student_data
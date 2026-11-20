#while loop
#i = 2
#while i < 10:
    #print(i)
    #i += 2
    

#break while loop
#i = 2
#while i < 10:
    #i += 1
    #if i == 5:
        #continue
    #print(i)

#i = 2
#while i < 10:
    #i += 1
    #if i == 5:
        #break
    #print(i)

#fruit = ["apple", "kiwi", "mango", "banana", "orange"]
#i = 0
#while i < len(fruit):
    #current_fruit = fruit[i]
    #print(current_fruit)
    #i += 1

student_data = {
    "mg kyaw" : 85,
    "mg aung" : 92,
    "may thet": 78,
    "ko ko": 70
}
student_name=list(student_data.keys())
student_name=list(student_data.values())

i = 0
while i < len(student_name):
    current_student = student_name[i]
    print(current_student)
    i += 1
    if(current_student < 70):
        print("warning")
    else:
        print("pass") 

count = 1
max_count = 3
muti_count = [2,5,8]

while count < max_count:
    base_val = 1
    for number in muti_count:
        base_val*=number
        print("muti" ,number, "number" ,base_val)
        base_val+=1
    count+=1


#function
def mgmg():
    print("mg mg fucntion work")
mgmg()

def add():
    a = 5
    b= 4
    print(a + b)
add()


#function parametre and argument
def mgmg(a):
    print(a)
mgmg(100)

def add(a,b):
    print(a+b)
add(10,5)
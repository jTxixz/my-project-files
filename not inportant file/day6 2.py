def login(name,password):
    correctname = "mgmg"
    correctpass = 1234
    if(correctname == "mgmg" and correctpass == 1234):
        print("Login successful")
    else:
        print("Login Fail")
login("mgmg",1234)


def num_any(num1,num2,num3,):
    total = num1 + num2 + num3
    print(total)
    number = [num1, num2, num3]
    for num in number:
        print(num)
        if num%2 ==0:
            print("even")
        else:
            print("odd")
    smallnumber = min(number)
    bignumber = max(number)
    print(smallnumber,bignumber)
num_any(10,11,30)


#local function and goable function

age = 100 #gobal var

def getname():
    global name
    name = "mgmg" ## local var
    print(name)
getname()

def getage():
    print(name)
    print(age)
getage()

#lumbda function
cacluate = lambda x,y:(x+y)-(x*y)
result= cacluate(10,5)
print(result)

#filter 
ages = [5, 12, 17, 18, 24, 32]
def myfunc(x):
    if x <18:
        return False
    else:
        return True
    
adults = filter(myfunc, ages)
for x in adults:
    print(x)

ages = [10 , 17 , 18 , 20 , 25 , 30]
def calage(x):
    if x <= 18:
        print("young")
    else:
        print("old")
        
getage = filter(calage,ages)

for age in getage:
    print(age)
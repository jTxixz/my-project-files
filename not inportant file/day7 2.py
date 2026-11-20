#fliter function
ages = [5,12,17,18,24,35]
def myfunc(x):
    if x < 18:
        return False
    else:
        return True
    
adults=filter(myfunc,ages)
for x in adults:
    print(x)

#lambda and map function
numbers = [1,2,3,4]
square = map(lambda x: x *2, numbers)
print(list(square))

#lamda anf flitr function
name = ["alice", "bob", "charlie", "david", "eve", "frank"]
filtered_names = list(filter(lambda name: len (name)>4,name))
print(filtered_names)

#lamda and map functoion
numbers = [1,2,3,45]
modfied_number = list(map(lambda x: x * 1+10,numbers))
print(modfied_number)

#error handling 
try:
    n=200
    res=100/n
except ZeroDivisionError:
    print("you can't divide by zero")
except ValueError:
    print("enter a valid number")
else:
    print("resut is",res)
finally:
    print("execution complete")


data_list = [5,10,'A',25,0,50,-1]
def prodataER_handling(data_list):
    process_count=0
    for item in data_list:
        try:
            number=int(item)
            if number>0:
                result=number*2
                print("sucess", number)
                process_count +=1
            elif number==0:
                print("not process snf skip")
            else:
                print("do not accept negative value",number)
        except (ValueError,TypeError) as e:
            print("error",item)
            continue
        except Exception as e:
            print("unknow error",e)
            break
        print("finlly arrange success numbre",process_count)
prodataER_handling(data_list)

#OOP 
#creating a class
class cat:
    sound = "bark"
tommi = cat()
print(tommi.sound)

#static method
class calculation:
    #static method
    def sum(datalist):
        if not data_list:
            return 0
        return sum(datalist)/len(datalist)
data_sample=[10,20,30]
average=calculation.sum(data_sample)
print("given numbre of average",average)

#map function
def myfunc(n):
    return len(n)
x = map(myfunc, ("apple","banana","pineapple"))
print(x)
print(set(x))
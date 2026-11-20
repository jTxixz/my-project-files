#tup1()
tup2 = ("WWD", "FLUTTER", "PYTHON")
print(tup2)

tup3 = ("1", "2", "3", "4", "5")
print(tup3)
print(type(tup3[3]))
print(tup3[1])

thistuple = (1,3,7,8,7,5,4,6,8,5,)
print(thistuple)
x = thistuple.count(8)
print(x)
y = thistuple.index(5)
print(y)

fruit = {"BANANA", "APPLE", "ORANGE"}
print(fruit)
fruit.add("MANGO")
print(fruit)

thisset = {"apple", "banana", "cherrry"}
tropical = {"mango", "papaya", "pineapple"}
thisset.update(tropical)
print(thisset)
thisset.update(["pineapple", "wwatermelon"])
print(thisset)

#dicrionary data type d mar key and value shi 

d = {1: "flutter", 2: "pyhton", 3: "WDD", "name": "course"}
print(d)
print(d[2])
print(d["name"])
print(d.get(3))

thisdict = {"brand": "ford", "model": "mustang", "30": 1030}
print(thisdict)
thisdict["30"] = 1050
print(thisdict)
thisdict.update({"color": "red"})
print(thisdict)

myfamily = {
  "child1" : {
    "name" : "Emil",
    "year" : 2004
  },
  "child2" : {
    "name" : "Tobias",
    "year" : 2007
  },
  "child3" : {
    "name" : "Linus",
    "year" : 2011
  }
}
print(myfamily)
myfamily.update({"child4": {"name": "Sara", "year": 2014}})
print(myfamily)

child1 = {
  "name" : "Emil",
  "year" : 2004
}
child2 = {
  "name" : "Tobias",
  "year" : 2007
}
child3 = {
  "name" : "Linus",
  "year" : 2011
}

myfamily = {
  "child1" : child1,
  "child2" : child2,
  "child3" : child3
}
print(myfamily)

#conditonl statment desicion making 

age = 20
if age >= 18:
    print("you are eligible to vote")

age = 1
if age <= 12:
    print("travel for free")
else:
    print("pay for ticket")

age = 25
if age <= 12:
    print("child")
elif age <= 19: 
    print("teenager")
elif age <= 35:
    print("young adult")
else:
    print("adult")
#boolean type is true or false
age = 70 
is_member = True
if age >= 60:
  if is_member:
    print("30% senior discount")
  else:
    print("20% discount")
else:
    print("no discount")
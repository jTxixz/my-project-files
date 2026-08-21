#sing (_init_) function/method
class people:
    jobtype = "mannager"
    def __init__(self, name, age):
        self.name = name
        self.age = age
mgmg = people("mgmg", 28)
print(mgmg.jobtype)
print(mgmg.name)
print(mgmg.age)

class car:
    wheels = 4
    def __init__ (self, brand , model):
        self.brand = brand
        self.model = model
    def displayinfo(self):
        print("this car is ", (self.brand), (self.model), (self.wheels))
car1 = car("toyota", "corolla")
car2 = car("honda", "fit")
print(car1.brand)
print(car1.model)
print(car2.brand)
print(car2.model)

#heritance
class animal:
    def __init__(self, name):
        self.name = name

    def eat(self):
        return f"the {self.name} is eating"
class cat(animal):
    def meow(self):
        return f"saying meow is {self.name}"
mycat = cat("whisker")
print(mycat.eat())
print(mycat.meow())

#overriding
class pet:
    def __init__(self, name):
        self.name = name

class dog(animal):
    def eat (self):
        return f"{self.name} is something eating"
    def bark (self):
        return f"{self.name} says woof"
mydog=dog("buddy")
print(mydog.eat())

#polymorphism
class doctor:
    def work (self):
        return "trement the patience"
class teacher:
    def work (self):
        return "teaching the studet"
doc = doctor()
t = teacher()
print(doc.work())
print(t.work())

class rectangle:
    def __init__ (self, width, height):
        self.width = width
        self.height = height
    def area (self):
        return self.width * self.height
class circle:
    def __init__(self, radius):
        self.radius = radius

    def area(self):
        return 3.14 * self.radius * self.radius
shapes = [rectangle(5,4),circle(3)]
for shape in shapes:
    print(f"area {shape.area()}")

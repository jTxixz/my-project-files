#to do list
tasks = []

def add_task(task):
    tasks.append(task)def view_tasks():
    for i, task in enumerate(tasks, start=1):
        print(f"{i}. {task}")

def delete_task(task_number):
    if 1 <= task_number <= len(tasks):        
      tasks.pop(task_number - 1)
    else:
        print("Invalid task number")    if len(tasks) == 0:
        print("No tasks in the list")
    else:
        print("Tasks:")
        for i, task in enumerate(tasks, start=1):
            print(f"{i}. {task}")
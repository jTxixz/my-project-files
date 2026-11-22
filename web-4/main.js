const taskInput = document.getElementById("taskInput");
const addBtn = document.getElementById("addBtn");
const taskList = document.getElementById("taskList");
const taskCount = document.getElementById("taskCount");
const clearCompletedBtn = document.getElementById("clearCompleted");

const API_URL = "/api/tasks";

let tasks = [];
let isLoading = false;

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function showError(message) {
  const toast = document.createElement("div");
  toast.className = "error-toast";
  toast.textContent = message;
  toast.style.cssText = `
    position: fixed;
    bottom: 20px;
    right: 20px;
    background: #ff4757;
    color: white;
    padding: 12px 24px;
    border-radius: 8px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    z-index: 1000;
    animation: slideIn 0.3s ease;
  `;

  document.body.appendChild(toast);

  setTimeout(() => {
    toast.style.animation = "slideOut 0.3s ease";
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

function setLoading(loading) {
  isLoading = loading;
  addBtn.disabled = loading;
  addBtn.textContent = loading ? "Adding..." : "Add";
  taskInput.disabled = loading;
}

async function fetchTasks() {
  try {
    const response = await fetch(API_URL);

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    tasks = await response.json();
    renderTasks();
  } catch (error) {
    console.error("Error fetching tasks:", error);
    showError("Failed to load tasks. Please refresh the page.");
  }
}

async function addTaskToServer(text) {
  setLoading(true);

  try {
    const response = await fetch(API_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ text }),
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.message || "Failed to add task");
    }

    const newTask = await response.json();
    tasks.unshift(newTask);
    renderTasks();

    return true;
  } catch (error) {
    console.error("Error adding task:", error);
    showError(error.message || "Failed to add task");
    return false;
  } finally {
    setLoading(false);
  }
}

async function toggleTaskOnServer(id, completed) {
  try {
    const response = await fetch(`${API_URL}/${id}`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ completed }),
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.message || "Failed to update task");
    }

    const updatedTask = await response.json();
    const index = tasks.findIndex((t) => t._id === id);

    if (index !== -1) {
      tasks[index] = updatedTask;
    }

    renderTasks();
  } catch (error) {
    console.error("Error toggling task:", error);
    showError(error.message || "Failed to update task");
    fetchTasks();
  }
}

async function deleteTaskFromServer(id) {
  try {
    const response = await fetch(`${API_URL}/${id}`, {
      method: "DELETE",
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.message || "Failed to delete task");
    }

    tasks = tasks.filter((t) => t._id !== id);
    renderTasks();
  } catch (error) {
    console.error("Error deleting task:", error);
    showError(error.message || "Failed to delete task");
    fetchTasks();
  }
}

async function clearCompletedFromServer() {
  const completedCount = tasks.filter((t) => t.completed).length;
  if (completedCount === 0) {
    showError("No completed tasks to clear");
    return;
  }

  if (
    !confirm(
      `Are you sure you want to delete ${completedCount} completed task(s)?`,
    )
  ) {
    return;
  }

  try {
    const response = await fetch(`${API_URL}/completed/all`, {
      method: "DELETE",
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.message || "Failed to clear completed tasks");
    }

    tasks = tasks.filter((task) => !task.completed);
    renderTasks();
  } catch (error) {
    console.error("Error clearing completed tasks:", error);
    showError(error.message || "Failed to clear completed tasks");
    fetchTasks();
  }
}

function renderTasks() {
  taskList.innerHTML = "";

  if (tasks.length === 0) {
    taskList.innerHTML =
      '<li class="empty-state">No tasks yet. Add one above!</li>';
    taskCount.textContent = "0 tasks";
    return;
  }

  tasks.forEach((task) => {
    const li = document.createElement("li");
    li.className = `task-item ${task.completed ? "completed" : ""}`;

    li.innerHTML = `
      <input 
        type="checkbox" 
        class="task-checkbox" 
        ${task.completed ? "checked" : ""}
        data-id="${task._id}"
        aria-label="Mark task as ${task.completed ? "incomplete" : "complete"}"
      >
      <span class="task-text">${escapeHtml(task.text)}</span>
      <button 
        class="delete-btn" 
        data-id="${task._id}"
        aria-label="Delete task"
      >Delete</button>
    `;

    taskList.appendChild(li);
  });

  updateTaskCount();
}

function updateTaskCount() {
  const total = tasks.length;
  const completed = tasks.filter((t) => t.completed).length;

  const taskWord = total === 1 ? "task" : "tasks";
  taskCount.textContent = `${total} ${taskWord} (${completed} completed)`;
}

async function handleAddTask() {
  const text = taskInput.value.trim();

  if (text === "") {
    taskInput.focus();
    taskInput.style.borderColor = "#ff4757";
    setTimeout(() => {
      taskInput.style.borderColor = "#e0e0e0";
    }, 2000);
    return;
  }

  if (text.length > 500) {
    showError("Task text is too long (max 500 characters)");
    return;
  }

  const success = await addTaskToServer(text);

  if (success) {
    taskInput.value = "";
    taskInput.focus();
  }
}

async function handleToggleTask(id) {
  const task = tasks.find((t) => t._id === id);
  if (!task) return;

  const originalState = task.completed;
  task.completed = !task.completed;
  renderTasks();

  await toggleTaskOnServer(id, task.completed);
}

async function handleDeleteTask(id) {
  if (!confirm("Are you sure you want to delete this task?")) {
    return;
  }

  await deleteTaskFromServer(id);
}

addBtn.addEventListener("click", handleAddTask);

taskInput.addEventListener("keypress", (e) => {
  if (e.key === "Enter") {
    handleAddTask();
  }
});

taskList.addEventListener("click", (e) => {
  if (e.target.classList.contains("task-checkbox")) {
    const id = e.target.dataset.id;
    handleToggleTask(id);
  }

  if (e.target.classList.contains("delete-btn")) {
    const id = e.target.dataset.id;
    handleDeleteTask(id);
  }
});

clearCompletedBtn.addEventListener("click", clearCompletedFromServer);

document.addEventListener("DOMContentLoaded", () => {
  fetchTasks();
});

const style = document.createElement("style");
style.textContent = `
  @keyframes slideIn {
    from {
      transform: translateX(100%);
      opacity: 0;
    }
    to {
      transform: translateX(0);
      opacity: 1;
    }
  }
  
  @keyframes slideOut {
    from {
      transform: translateX(0);
      opacity: 1;
    }
    to {
      transform: translateX(100%);
      opacity: 0;
    }
  }
`;
document.head.appendChild(style);

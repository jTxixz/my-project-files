const express = require("express");
const mongoose = require("mongoose");
const cors = require("cors");
const Task = require("./models/Task");

const app = express();
const PORT = process.env.PORT || 3000;

app.use(cors());
app.use(express.json());
app.use(express.static("."));

const MONGODB_URI =
  process.env.MONGODB_URI || "mongodb://localhost:27017/todoapp";

mongoose
  .connect(MONGODB_URI)
  .then(() => {
    console.log("Successfully connected to MongoDB");
  })
  .catch((error) => {
    console.error("Failed to connect to MongoDB:", error.message);
    process.exit(1);
  });

mongoose.connection.on("error", (error) => {
  console.error("MongoDB connection error:", error);
});

mongoose.connection.on("disconnected", () => {
  console.log("MongoDB disconnected");
});

app.get("/api/tasks", async (req, res) => {
  try {
    const tasks = await Task.find().sort({ createdAt: -1 });
    res.json(tasks);
  } catch (error) {
    console.error("Error fetching tasks:", error);
    res.status(500).json({
      error: "Failed to retrieve tasks",
      message: error.message,
    });
  }
});

app.post("/api/tasks", async (req, res) => {
  try {
    const { text } = req.body;

    if (!text || typeof text !== "string" || text.trim() === "") {
      return res.status(400).json({
        error: "Invalid input",
        message: "Task text is required and cannot be empty",
      });
    }

    const task = new Task({
      text: text.trim(),
      completed: false,
    });

    const savedTask = await task.save();
    res.status(201).json(savedTask);
  } catch (error) {
    console.error("Error creating task:", error);
    res.status(400).json({
      error: "Failed to create task",
      message: error.message,
    });
  }
});

app.put("/api/tasks/:id", async (req, res) => {
  try {
    const { id } = req.params;
    const { completed } = req.body;

    if (typeof completed !== "boolean") {
      return res.status(400).json({
        error: "Invalid input",
        message: "Completed status must be a boolean",
      });
    }

    if (!mongoose.Types.ObjectId.isValid(id)) {
      return res.status(400).json({
        error: "Invalid ID",
        message: "Invalid task ID format",
      });
    }

    const task = await Task.findByIdAndUpdate(
      id,
      { completed },
      { new: true, runValidators: true },
    );

    if (!task) {
      return res.status(404).json({
        error: "Not found",
        message: "Task not found",
      });
    }

    res.json(task);
  } catch (error) {
    console.error("Error updating task:", error);
    res.status(400).json({
      error: "Failed to update task",
      message: error.message,
    });
  }
});

app.delete("/api/tasks/:id", async (req, res) => {
  try {
    const { id } = req.params;

    if (!mongoose.Types.ObjectId.isValid(id)) {
      return res.status(400).json({
        error: "Invalid ID",
        message: "Invalid task ID format",
      });
    }

    const task = await Task.findByIdAndDelete(id);

    if (!task) {
      return res.status(404).json({
        error: "Not found",
        message: "Task not found",
      });
    }

    res.json({ message: "Task deleted successfully" });
  } catch (error) {
    console.error("Error deleting task:", error);
    res.status(400).json({
      error: "Failed to delete task",
      message: error.message,
    });
  }
});

app.delete("/api/tasks/completed/all", async (req, res) => {
  try {
    const result = await Task.deleteMany({ completed: true });

    res.json({
      message: `Deleted ${result.deletedCount} completed task(s)`,
    });
  } catch (error) {
    console.error("Error clearing completed tasks:", error);
    res.status(400).json({
      error: "Failed to clear completed tasks",
      message: error.message,
    });
  }
});

app.use((req, res) => {
  res.status(404).json({
    error: "Not found",
    message: "Route not found",
  });
});

app.use((error, req, res, next) => {
  console.error("Unhandled error:", error);
  res.status(500).json({
    error: "Internal server error",
    message: "Something went wrong on the server",
  });
});

app.listen(PORT, () => {
  console.log(`Server is running on http://localhost:${PORT}`);
  console.log(`Environment: ${process.env.NODE_ENV || "development"}`);
});

const mongoose = require("mongoose");

const taskSchema = new mongoose.Schema(
  {
    text: {
      type: String,
      required: [true, "Task text is required"],
      trim: true,
      minlength: [1, "Task text cannot be empty"],
      maxlength: [500, "Task text cannot exceed 500 characters"],
    },

    completed: {
      type: Boolean,
      default: false,
    },

    createdAt: {
      type: Date,
      default: Date.now,
      immutable: true,
    },

    updatedAt: {
      type: Date,
      default: Date.now,
    },
  },
  {
    timestamps: true,
  },
);

taskSchema.index({ completed: 1 });
taskSchema.index({ createdAt: -1 });

taskSchema.virtual("isOverdue").get(function () {
  return false;
});

taskSchema.set("toJSON", { virtuals: true });
taskSchema.set("toObject", { virtuals: true });

module.exports = mongoose.model("Task", taskSchema);

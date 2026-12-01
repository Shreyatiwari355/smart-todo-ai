import { useEffect, useState } from "react";
import {
  getTasks,
  createTask,
  updateTask,
  deleteTask,
} from "./api";

import type { Task } from "./api";
import { sendChatMessage } from "./api";

function App() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [title, setTitle] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadTasks() {
    try {
      setError("");
      const data = await getTasks();
      setTasks(data);
    } catch {
      setError("Could not load tasks. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadTasks();
  }, []);

  async function handleAddTask() {
    if (!title.trim()) return;

    try {
      const newTask = await createTask({
        title: title.trim(),
        priority: "medium",
        status: "pending",
      });

      setTasks((previousTasks) => [newTask, ...previousTasks]);
      setTitle("");
      setError("");
    } catch {
      setError("Could not create task.");
    }
  }

  async function handleCompleteTask(task: Task) {
    try {
      const updatedTask = await updateTask(task.id, {
        status: task.status === "completed" ? "pending" : "completed",
      });

      setTasks((previousTasks) =>
        previousTasks.map((item) =>
          item.id === task.id ? updatedTask : item
        )
      );
    } catch {
      setError("Could not update task.");
    }
  }

  async function handleDeleteTask(id: number) {
    try {
      await deleteTask(id);

      setTasks((previousTasks) =>
        previousTasks.filter((task) => task.id !== id)
      );
    } catch {
      setError("Could not delete task.");
    }
  }

  const completedCount = tasks.filter(
    (task) => task.status === "completed"
  ).length;

  const pendingCount = tasks.length - completedCount;

  type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

const [messages, setMessages] = useState<ChatMessage[]>([]);
const [chatInput, setChatInput] = useState("");
const [chatLoading, setChatLoading] = useState(false);

async function handleSendMessage() {
  const message = chatInput.trim();

  if (!message || chatLoading) return;

  setMessages((previous) => [
    ...previous,
    { role: "user", content: message },
  ]);

  setChatInput("");
  setChatLoading(true);

  try {
    const result = await sendChatMessage(message);

    setMessages((previous) => [
      ...previous,
      { role: "assistant", content: result.reply },
    ]);

    // Refresh your existing task list after an AI action.
    // Replace loadTasks() with your existing task-fetching function name.
    await loadTasks();
  } catch (error) {
    setMessages((previous) => [
      ...previous,
      {
        role: "assistant",
        content: "Sorry, something went wrong. Please try again.",
      },
    ]);
    console.error(error);
  } finally {
    setChatLoading(false);
  }
}

  return (
    <main style={{
      maxWidth: "800px",
      margin: "40px auto",
      padding: "20px",
      fontFamily: "Arial, sans-serif",
    }}>
      <h1>Smart Todo AI</h1>
      <p>Plan your day. Get things done.</p>

      <section style={{ display: "flex", gap: "20px" }}>
        <div>
          <h2>{tasks.length}</h2>
          <p>Total Tasks</p>
        </div>

        <div>
          <h2>{pendingCount}</h2>
          <p>Pending</p>
        </div>

        <div>
          <h2>{completedCount}</h2>
          <p>Completed</p>
        </div>
      </section>

      <hr />

      <h2>Add a task</h2>

      <div style={{ display: "flex", gap: "10px" }}>
        <input
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") handleAddTask();
          }}
          placeholder="What do you need to do?"
          style={{ padding: "10px", flex: 1 }}
        />

        <button onClick={handleAddTask}>
          Add Task
        </button>
      </div>

      {error && <p style={{ color: "red" }}>{error}</p>}

      <h2>Your Tasks</h2>

      {loading ? (
        <p>Loading tasks...</p>
      ) : tasks.length === 0 ? (
        <p>No tasks yet. Add your first task!</p>
      ) : (
        tasks.map((task) => (
          <div
            key={task.id}
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              border: "1px solid #ddd",
              padding: "12px",
              marginBottom: "10px",
              borderRadius: "8px",
            }}
          >
            <div>
              <strong
                style={{
                  textDecoration:
                    task.status === "completed"
                      ? "line-through"
                      : "none",
                }}
              >
                {task.title}
              </strong>

              <p>Priority: {task.priority}</p>
              <small>Status: {task.status}</small>
            </div>

            <div style={{ display: "flex", gap: "8px" }}>
              <button onClick={() => handleCompleteTask(task)}>
                {task.status === "completed"
                  ? "Undo"
                  : "Complete"}
              </button>

              <button onClick={() => handleDeleteTask(task.id)}>
                Delete
              </button>
            </div>
          </div>
        ))
      )}
      <section className="chat-section">
  <h2>Smart Todo AI Assistant</h2>

  <div className="chat-messages">
    {messages.map((message, index) => (
      <div key={index} className={`message ${message.role}`}>
        <strong>
          {message.role === "user" ? "You" : "AI"}
        </strong>
        <p>{message.content}</p>
      </div>
    ))}

    {chatLoading && <p>AI is thinking...</p>}
  </div>

  <div className="chat-input">
    <input
      value={chatInput}
      onChange={(event) => setChatInput(event.target.value)}
      onKeyDown={(event) => {
        if (event.key === "Enter") handleSendMessage();
      }}
      placeholder="Ask me to manage your tasks..."
      disabled={chatLoading}
    />

    <button onClick={handleSendMessage} disabled={chatLoading}>
      Send
    </button>
  </div>
</section>
    </main>
  );
}

export default App;
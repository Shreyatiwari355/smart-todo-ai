
from dbm import error
import json
import time
import ollama
from datetime import date
from fastapi import APIRouter
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException
from database import get_db_connection


ai_router = APIRouter()


# --------------------------------
# 1. REQUEST MODEL
# --------------------------------

class ChatRequest(BaseModel):
    message: str


# --------------------------------
# 2. DATABASE FUNCTIONS / AI TOOLS
# --------------------------------

def create_task(
    title: str,
    description: str = None,
    priority: str = "medium"
):
    connection = get_db_connection()

    cursor = connection.execute(
        """
        INSERT INTO tasks (title, description, priority, status)
        VALUES (?, ?, ?, ?)
        """,
        (title, description, priority, "pending")
    )

    task_id = cursor.lastrowid
    connection.commit()

    task = connection.execute(
        "SELECT * FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    connection.close()

    return dict(task)


def list_tasks(status: str = None):
    connection = get_db_connection()

    if status:
        rows = connection.execute(
            """
            SELECT * FROM tasks
            WHERE status = ?
            ORDER BY id DESC
            """,
            (status,)
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT * FROM tasks ORDER BY id DESC"
        ).fetchall()

    connection.close()

    return [dict(row) for row in rows]


def complete_task(task_id: int):
    connection = get_db_connection()

    cursor = connection.execute(
        """
        UPDATE tasks
        SET status = 'completed'
        WHERE id = ?
        """,
        (task_id,)
    )

    connection.commit()

    if cursor.rowcount == 0:
        connection.close()
        return {"error": f"Task {task_id} not found"}

    task = connection.execute(
        "SELECT * FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    connection.close()

    return dict(task)


def delete_task(task_id: int):
    connection = get_db_connection()

    cursor = connection.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )

    connection.commit()
    connection.close()

    if cursor.rowcount == 0:
        return {"error": f"Task {task_id} not found"}

    return {
        "message": "Task deleted successfully",
        "task_id": task_id
    }

def get_productivity_insights():
    connection = get_db_connection()

    today = date.today().isoformat()

    total = connection.execute(
        "SELECT COUNT(*) FROM tasks"
    ).fetchone()[0]

    completed = connection.execute(
        "SELECT COUNT(*) FROM tasks WHERE status = 'completed'"
    ).fetchone()[0]

    pending = connection.execute(
        "SELECT COUNT(*) FROM tasks WHERE status = 'pending'"
    ).fetchone()[0]

    high_priority_pending = connection.execute(
        """
        SELECT COUNT(*) FROM tasks
        WHERE status = 'pending' AND priority = 'high'
        """
    ).fetchone()[0]

    overdue = connection.execute(
        """
        SELECT COUNT(*) FROM tasks
        WHERE status = 'pending'
        AND due_date IS NOT NULL
        AND due_date != ''
        AND due_date < ?
        """,
        (today,)
    ).fetchone()[0]

    connection.close()

    completion_percentage = (
        round((completed / total) * 100, 2)
        if total > 0 else 0
    )

    return {
        "total_tasks": total,
        "completed_tasks": completed,
        "pending_tasks": pending,
        "high_priority_pending_tasks": high_priority_pending,
        "overdue_tasks": overdue,
        "completion_percentage": completion_percentage,
        "date": today
    }


# --------------------------------
# 3. TOOL DEFINITIONS
# --------------------------------

tools = [
    {
        "type": "function",
        "function": {
            "name": "create_task",
            "description": "Create a new task for the user.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "The task title"
                    },
                    "description": {
                        "type": "string",
                        "description": "Optional task description"
                    },
                    "priority": {
                        "type": "string",
                        "enum": ["low", "medium", "high"]
                    }
                },
                "required": ["title"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_tasks",
            "description": "Get the user's tasks, optionally filtered by status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["pending", "completed"]
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "complete_task",
            "description": "Mark a task as completed using its task ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "integer"
                    }
                },
                "required": ["task_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_task",
            "description": "Delete a task using its task ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "integer"
                    }
                },
                "required": ["task_id"]
            }
        }
    },
    {
    "type": "function",
    "function": {
        "name": "get_productivity_insights",
        "description": (
            "Get productivity statistics including total tasks, "
            "completed tasks, pending tasks, overdue tasks, "
            "high priority pending tasks and completion percentage."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
}
]


# --------------------------------
# 4. TOOL EXECUTION DISPATCHER
# --------------------------------

available_functions = {
    "create_task": create_task,
    "list_tasks": list_tasks,
    "complete_task": complete_task,
    "delete_task": delete_task,
    "get_productivity_insights": get_productivity_insights,
}


def execute_tool(tool_name: str, arguments: dict):

    function = available_functions.get(tool_name)

    if function is None:
        return {"error": "Unknown tool"}

    return function(**arguments)


# --------------------------------
# 5. AI CHAT ENDPOINT
# --------------------------------

@ai_router.post("/ai/chat")
def chat_with_ai(request: ChatRequest):

    messages = [
        {
            "role": "system",
            "content": """
                You are Smart Todo AI, a helpful task management assistant.

                You can create, list, complete, delete tasks and provide
                productivity insights using tools.

                Rules:
                - Use tools when the user asks you to perform a task action.
                - Use get_productivity_insights for productivity statistics.
                - Never invent task counts, dates or percentages.
                - Base insights only on tool results.
                - Never claim an action succeeded unless its tool result confirms it.
                - If a user refers to a task by title, list tasks first to identify
                the correct task ID.
                - If multiple tasks match, ask the user which one they mean.
                - Only delete a task when the user clearly asks you to delete it.
                - Be concise, friendly and practical.
            """
        },
        {
            "role": "user",
            "content": request.message
        }
    ]

    total_start_time = time.time()

    for iteration in range(5):

        # Ask the LLM to respond or select a tool
        llm_start_time = time.time()

        try:
            response = ollama.chat(
                model="qwen3:4b",
                messages=messages,
                tools=tools
            )

        except Exception as error:
            print(f"Ollama error: {error}")

            raise HTTPException(
                status_code=503,
                detail="AI service is currently unavailable. Please try again."
            )

        llm_time = time.time() - llm_start_time

        print(
            f"LLM response time (iteration {iteration + 1}): "
            f"{llm_time:.2f} seconds"
        )

        # If no tool is requested, return the final response
        if not response.message.tool_calls:

            total_time = time.time() - total_start_time

            print(f"Total request time: {total_time:.2f} seconds")

            return {
                "reply": response.message.content,
                "execution_time_seconds": round(total_time, 2)
            }

        # Add assistant tool-call message
        messages.append(response.message)

        # Execute requested tools
        for tool_call in response.message.tool_calls:

            tool_name = tool_call.function.name
            arguments = tool_call.function.arguments

            tool_start_time = time.time()

            try:
                result = execute_tool(tool_name, arguments)

            except Exception as error:
                print(f"Tool execution error: {error}")

                result = {
                    "error": "Unable to execute the requested action."
                }
            tool_time = time.time() - tool_start_time

            print(
                f"Tool execution time ({tool_name}): "
                f"{tool_time:.4f} seconds"
            )

            # Send tool result back to the LLM
            messages.append({
                "role": "tool",
                "content": json.dumps(result)
            })

    total_time = time.time() - total_start_time

    print(f"Total request time: {total_time:.2f} seconds")

    return {
        "reply": "I couldn't complete that request. Please try again.",
        "execution_time_seconds": round(total_time, 2)
    }

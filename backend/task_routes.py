
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from database import get_db_connection

router = APIRouter()


# Data required when creating a task
class TaskCreate(BaseModel):
    title: str = Field(min_length=1)
    description: Optional[str] = None
    priority: str = "medium"
    status: str = "pending"
    due_date: Optional[str] = None


# Data allowed when updating a task
class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1)
    description: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    due_date: Optional[str] = None


# CREATE TASK
@router.post("/tasks")
def create_task(task: TaskCreate):

    connection = get_db_connection()

    cursor = connection.execute(
        """
        INSERT INTO tasks
        (title, description, priority, status, due_date)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            task.title,
            task.description,
            task.priority,
            task.status,
            task.due_date
        )
    )

    task_id = cursor.lastrowid
    connection.commit()

    new_task = connection.execute(
        "SELECT * FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    connection.close()

    return dict(new_task)


# READ ALL TASKS
@router.get("/tasks")
def get_tasks(status: Optional[str] = None):

    connection = get_db_connection()

    if status:
        tasks = connection.execute(
            "SELECT * FROM tasks WHERE status = ? ORDER BY id DESC",
            (status,)
        ).fetchall()
    else:
        tasks = connection.execute(
            "SELECT * FROM tasks ORDER BY id DESC"
        ).fetchall()

    connection.close()

    return [dict(task) for task in tasks]


# READ ONE TASK
@router.get("/tasks/{task_id}")
def get_task(task_id: int):

    connection = get_db_connection()

    task = connection.execute(
        "SELECT * FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    connection.close()

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return dict(task)


# UPDATE TASK
@router.put("/tasks/{task_id}")
def update_task(task_id: int, task: TaskUpdate):

    updates = task.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(status_code=400, detail="No updates provided")

    allowed_fields = {
        "title", "description", "priority", "status", "due_date"
    }

    if not set(updates).issubset(allowed_fields):
        raise HTTPException(status_code=400, detail="Invalid fields")

    connection = get_db_connection()

    existing_task = connection.execute(
        "SELECT * FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    if existing_task is None:
        connection.close()
        raise HTTPException(status_code=404, detail="Task not found")

    set_clause = ", ".join(
        f"{field} = ?" for field in updates
    )

    values = list(updates.values()) + [task_id]

    connection.execute(
        f"UPDATE tasks SET {set_clause} WHERE id = ?",
        values
    )

    connection.commit()

    updated_task = connection.execute(
        "SELECT * FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    connection.close()

    return dict(updated_task)


# DELETE TASK
@router.delete("/tasks/{task_id}")
def delete_task(task_id: int):

    connection = get_db_connection()

    cursor = connection.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )

    connection.commit()
    connection.close()

    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Task not found")

    return {
        "message": "Task deleted successfully",
        "task_id": task_id
    }

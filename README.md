
# Smart Todo AI

An AI-powered task management application built using React, FastAPI, SQLite, and Ollama.

## Features

- Create, view, update, and delete tasks
- Manage tasks using natural language
- AI-powered task management through chat
- Productivity insights and statistics
- Local LLM integration using Qwen3

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Database | SQLite |
| AI Model | Qwen3 4B |
| AI Integration | Ollama |

## Run Locally

### Backend
cd backend
source venv/bin/activate
uvicorn main:app --reload

### Frontend
cd frontend
npm install
npm run dev

### AI Model
ollama run qwen3:4b

## API Documentation

http://localhost:8000/docs

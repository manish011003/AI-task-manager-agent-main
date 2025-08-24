
# Task Manager Agent

A WebSocket-powered AI agent that helps users organize, manage, and track their tasks efficiently. This project demonstrates an easy use case of tools and function calling with an LLM agent, making it a great starting point for developers interested in building AI-powered assistants with external tool integration.

**Demo Purpose:**

This project was created to demonstrate an easy use case of tools and function calling with LLM agents. It is ideal for learning, prototyping, or as a foundation for more advanced agent-based applications.

## 🚀 Features

- **Real-time WebSocket Communication**: Interactive chat interface with instant responses
- **Task Management**: Create, update, delete, and list tasks with priorities and due dates
- **Notion Integration**: Syncs tasks with a Notion database (optional)
- **Session Management**: Maintains conversation context across multiple interactions
- **API Security**: Protected endpoints with API key authentication


## 🏗️ Architecture

The system consists of two main components:

1. **WebSocket Agent** ([main.py](main.py)): Core AI agent with FastAPI WebSocket server
2. **Streamlit Frontend** ([frontend.py](frontend.py)): Optional web interface for testing and demo

### WebSocket Agent

The agent is built using the `openai-agents` library and provides:

- **Task Management Tools**: Create, update, delete, and list tasks
- **Notion Integration**: Syncs tasks with Notion (if configured)
- **Conversation Memory**: Maintains context throughout the chat session
- **Error Handling**: Robust error management and user feedback


## 🛠️ Setup

### Prerequisites

- Python 3.13+
- OpenAI API key
- Notion API access (optional, for Notion sync)

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd task-manager-agent
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment variables in `.env`:
```env
OPENAI_API_KEY=your_openai_api_key
API_KEY=your_api_security_key
NOTION_API_KEY=your_notion_api_key
NOTION_TASKS_DB_ID=your_notion_tasks_db_id
```

4. Run the WebSocket server:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```


## 🔌 WebSocket API

### Connection

Connect to the WebSocket endpoint:
```
ws://localhost:8000/ws/chat
```

### Message Format

Send messages as JSON with the following structure:

```json
{
  "session_id": "unique-session-id",
  "message": "Create a task to review code for the new feature",
  "user_id": "user123",
  "timestamp": "2025-01-01T10:00:00Z",
  "message_type": "chat"
}
```

### Response Format

Receive responses in the following format:

```json
{
  "session_id": "unique-session-id",
  "message": "Task 'Review code for the new feature' created successfully.",
  "sender": "agent",
  "timestamp": "2025-01-01T10:00:01Z",
  "message_type": "response",
  "success": true,
  "error": null
}
```

### Special Commands

- Send `"/clear"` or set `message_type: "clear"` to reset conversation history


## 🛠️ Available Tools

The agent has access to several function tools for task management:

### 1. Create Task
- **Function**: [`create_task`](main.py)
- **Purpose**: Create a new task with a title and optional due date

### 2. List Tasks
- **Function**: [`list_tasks`](main.py)
- **Purpose**: List all current tasks with their status and priority

### 3. Update Task Status
- **Function**: [`update_task_status`](main.py)
- **Purpose**: Update the status of a task (e.g., mark as done)

### 4. Delete Task
- **Function**: [`delete_task`](main.py)
- **Purpose**: Delete a task by name

### 5. Count Tasks
- **Function**: [`count_tasks`](main.py)
- **Purpose**: Get the total number of tasks


## 📋 REST API Endpoints

### Health Check
```
GET /
```
Returns API status (requires API key authentication)

### Clear Chat History
```
POST /clear-chat
```
Clears the global conversation history


## 🐳 Docker Deployment

The project includes a [Dockerfile](Dockerfile) for containerized deployment:

```bash
# Build the image
docker build -t task-manager-agent .

# Run the container
docker run -p 8000:8000 --env-file .env task-manager-agent
```


## 💡 Usage Examples

### Create a Task
```json
{
  "session_id": "session123",
  "message": "Create a task to review code for the new feature",
  "message_type": "chat"
}
```

### List All Tasks
```json
{
  "session_id": "session123",
  "message": "List all my tasks",
  "message_type": "chat"
}
```

### Mark a Task as Done
```json
{
  "session_id": "session123",
  "message": "Mark task 'Review code for the new feature' as done",
  "message_type": "chat"
}
```


## 🧪 Testing with Frontend

An optional Streamlit frontend is provided for testing and demo:

```bash
streamlit run frontend.py
```

Access the web interface at `http://localhost:8501`


## 📊 Task Data Structure

The agent works with task data stored in Notion (if configured) and can manage tasks with the following properties:

- **Title**
- **Due Date** (optional)
- **Status** (Not Started, In Progress, Done)
- **Priority** (Low, Medium, High)


## 🔧 Configuration

Key configuration options in [main.py](main.py):

- **Model**: GPT-4o for optimal reasoning
- **Session Management**: UUID-based session tracking
- **Error Handling**: Comprehensive exception management
- **API Security**: Header-based authentication


## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with the WebSocket API or Streamlit frontend
5. Submit a pull request


## 📝 License

This project is licensed under the MIT License.

---

Built with ❤️ by Manish Biswas (https://manishb.in)
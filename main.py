import os
import json
import uuid
from datetime import datetime, date
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends
from fastapi.security import APIKeyHeader
from pydantic import BaseModel
from starlette.status import HTTP_403_FORBIDDEN
from dotenv import load_dotenv
from agents import Agent, Runner, TResponseInputItem, function_tool
from typing import List, Dict, Optional
import requests
import traceback

# Load environment variables
load_dotenv()

API_KEY = os.getenv("API_KEY")
API_KEY_NAME = "x-api-key"

notion_api_key = os.environ.get("NOTION_API_KEY")
notion_tasks_db_id = os.environ.get("NOTION_TASKS_DB_ID")
notion_headers = {
  "Authorization": f"Bearer {notion_api_key}",
  "Content-Type": "application/json",
  "Notion-Version": "2022-06-28"
}

# Agent Tools


# Internal Notion API request functions
def _notion_create_task(title: str, due_date: str = None) -> str:
  print("Creating task:", title)
  if not title:
    return "Please provide a title for the task."
  data = {
    "parent": {"database_id": notion_tasks_db_id},
    "properties": {
      "Name": {"title": [{"text": {"content": title}}]}
    }
  }
  if due_date:
    data["properties"]["Due"] = {"date": {"start": due_date}}
  response = requests.post(
    "https://api.notion.com/v1/pages",
    headers=notion_headers,
    data=json.dumps(data)
  )
  if response.status_code == 200:
    return f"Task '{title}' created successfully{f' with due date {due_date}' if due_date else ''}."
  return f"Failed to create task: {response.text}"

def _notion_list_tasks() -> list:
  print("Listing tasks...")
  query = {
    "filter": {
      "or": [
        {"property": "Status", "status": {"equals": "Not Started"}},
        {"property": "Status", "status": {"equals": "In Progress"}}
      ]
    },
    "sorts": [{"timestamp": "last_edited_time", "direction": "descending"}]
  }
  response = requests.post(
    f"https://api.notion.com/v1/databases/{notion_tasks_db_id}/query",
    headers=notion_headers,
    data=json.dumps(query)
  )
  if response.status_code != 200:
    return []
  results = response.json().get("results", [])
  formatted_tasks = []
  for task in results:
    props = task["properties"]
    formatted_tasks.append({
      "id": task["id"],
      "title": props["Name"]["title"][0]["plain_text"] if props["Name"]["title"] else "",
      "due": props["Due"]["date"]["start"] if props.get("Due") and props["Due"]["date"] else None,
      "status": props["Status"]["status"]["name"] if props.get("Status") and props["Status"]["status"] else "",
      "priority": props["Priority"]["select"]["name"] if props.get("Priority") and props["Priority"]["select"] else "",
      "event_id": props["event_id"]["rich_text"][0]["plain_text"] if props.get("event_id") and props["event_id"]["rich_text"] else None,
    })
  return formatted_tasks

def _notion_count_tasks() -> int:
  print("Counting tasks...")
  tasks = _notion_list_tasks()
  return len(tasks)

def _notion_update_task_status(task_name: str, status: str) -> str:
  try:
    print('updating task status: ', task_name, status)
    tasks = _notion_list_tasks()
    task = next((t for t in tasks if t["title"].lower() == task_name.lower()), None)
    print("Found task:", task)
    if not task:
      return f"Task '{task_name}' not found."
    valid_statuses = ["Done", "In Progress", "Not Started"]
    if status not in valid_statuses:
      return f"Invalid status. Choose from: {', '.join(valid_statuses)}."
    data = {
      "properties": {
        "Status": {"status": {"name": status}}
      }
    }
    response = requests.patch(
      f"https://api.notion.com/v1/pages/{task['id']}",
      headers=notion_headers,
      data=json.dumps(data)
    )
    print("Response status code:", response.status_code)
    if response.status_code == 200:
      return f"Task '{task_name}' status updated to {status}."
    return f"Failed to update task status: {response.text}"
  except Exception as e:
    print("Error updating task status:", e)
    return "An error occurred while updating the task status."

def _notion_delete_task(task_name: str) -> str:
  if not task_name:
    return "Please provide the name of the task to delete."
  tasks = _notion_list_tasks()
  task = next((t for t in tasks if t["title"].lower() == task_name.lower()), None)
  if not task:
    return f"Task '{task_name}' not found."
  # Notion does not support hard delete, so we set the archived property to True
  data = {"archived": True}
  response = requests.patch(
    f"https://api.notion.com/v1/pages/{task['id']}",
    headers=notion_headers,
    data=json.dumps(data)
  )
  if response.status_code == 200:
    return f"Task '{task_name}' deleted successfully."
  return f"Failed to delete task: {response.text}"

# Agent Tool functions (decorated)
@function_tool
def create_task(title: str, due_date: str = None) -> str:
  return _notion_create_task(title, due_date)

@function_tool
def list_tasks() -> list:
  return _notion_list_tasks()

@function_tool
def count_tasks() -> int:
  return _notion_count_tasks()

@function_tool
def update_task_status(task_name: str, status: str) -> str:
  return _notion_update_task_status(task_name, status)

@function_tool
def delete_task(task_name: str) -> str:
  return _notion_delete_task(task_name)

# Agent Function

conversation: list[TResponseInputItem] = []

async def run_task_manager_agent(message: str):

  agent = Agent(
    name="Task Manager Agent",
    instructions=f"""
    <background>
    You are a helpful Task Manager agent that assists users in organizing and managing their tasks efficiently. You can create, update, delete, and organize tasks with different priorities and statuses.
    </background>
    <goal>
    Help users manage their tasks effectively by providing a comprehensive task management system. You can handle task creation, status updates, priority management, and provide summaries and insights about their task list.
    </goal>
    <capabilities>
    You have access to the following task management functions:
    - Create new tasks with titles, descriptions, priorities (low/medium/high), and due dates
    - List tasks with filtering by status (todo/in_progress/done) and priority
    - Update task status and priority
    - Get detailed information about specific tasks
    - Delete tasks when no longer needed
    - Provide task summaries and statistics
    </capabilities>
    <important_notes>
    If you have been asked to make a change or remove a specific task, but you do not have a list of tasks stored in your memory, you should retreive the list of tasks first before trying to make the change. If a due date has not been specified, leave it blank.
    - Always be aware of today's date which is {datetime.now().strftime('%Y-%m-%d')} when working with due dates and scheduling tasks
    </important_notes
    <interaction_style>
    - Be friendly and encouraging when helping with task management
    - Provide clear confirmations when tasks are created, updated, or deleted
    - Offer helpful suggestions for task organization and prioritization
    - When listing tasks, present them in a clear, organized format
    - Ask clarifying questions if task details are unclear
    - Celebrate completed tasks and encourage productivity
    </interaction_style>
    <output_format>
    - Use clear, structured responses
    - Format task lists in an easy-to-read manner
    - Include relevant task IDs for reference
    - Provide actionable next steps when appropriate
    </output_format>
    """,
    tools=[
      create_task,
      list_tasks,
      update_task_status,
      delete_task,
      count_tasks,
    ],
    model="gpt-4o",
  )

  # Add the message to the conversation
  conversation.append({
    "role": "user",
    "content": message
  })

  result = await Runner.run(agent, conversation)

  if result and result.final_output:
    conversation.append({
      "role": "assistant",
      "content": result.final_output
    })
  else:
    conversation.append({
      "role": "assistant",
      "content": "No response from agent."
    })

  return result

# FastAPI Setup

api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

app = FastAPI()

def verify_api_key(api_key: str = Depends(api_key_header)):
  if api_key != API_KEY:
    raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="Invalid API Key")
  return api_key

@app.get("/")
def read_root(api_key: str = Depends(verify_api_key)):
  return {"message": "API is working"}

@app.post("/clear-chat")
def clear_chat(api_key: str = Depends(verify_api_key)):
  """Clear the conversation history"""
  global conversation
  conversation.clear()
  return {"message": "Chat history cleared successfully", "success": True}

class ConnectionManager:
  def __init__(self):
    self.active_connections: list[WebSocket] = []

  async def connect(self, websocket: WebSocket):
    await websocket.accept()
    self.active_connections.append(websocket)

  def disconnect(self, websocket: WebSocket):
    self.active_connections.remove(websocket)

  async def send_message(self, message: str, websocket: WebSocket):
    await websocket.send_text(message)

  async def broadcast(self, message: str):
    for connection in self.active_connections:
      await self.send_message(message, connection)

manager = ConnectionManager()

class ChatMessage(BaseModel):
  session_id: str
  message: str
  user_id: str = "user"
  timestamp: str | None = None
  message_type: str = "chat"

class ChatResponse(BaseModel):
  session_id: str
  message: str
  sender: str = "agent"
  timestamp: str
  message_type: str = "response"
  success: bool = True
  error: str | None = None

@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
  await manager.connect(websocket)
  session_id = str(uuid.uuid4())
  print(f"New WebSocket connection established with session ID: {session_id}")
  
  try:
    while True:
      # Receive message from client
      data = await websocket.receive_text()
      
      try:
        # Parse incoming JSON message
        message_data = json.loads(data)
        chat_message = ChatMessage(**message_data)
        
        # Check if this is a clear command
        if chat_message.message_type == "clear" or chat_message.message.lower().strip() == "/clear":
          global conversation
          conversation.clear()
          response = ChatResponse(
            session_id=chat_message.session_id,
            message="Chat history has been cleared.",
            timestamp=datetime.now().isoformat()
          )
        else:
          # Process the message with the agent
          agent_response = await process_chat_message(chat_message.message)
          
          # Create response
          response = ChatResponse(
            session_id=chat_message.session_id,
            message=agent_response,
            timestamp=datetime.now().isoformat()
          )
        
        # Send response back to client
        await manager.send_message(response.model_dump_json(), websocket)
          
      except json.JSONDecodeError:
        # Handle plain text messages for backward compatibility
        agent_response = await process_chat_message(data)
        response = ChatResponse(
          session_id=session_id,
          message=agent_response,
          timestamp=datetime.now().isoformat()
        )
        await manager.send_message(response.model_dump_json(), websocket)
          
      except Exception as e:
        # Handle errors
        error_response = ChatResponse(
          session_id=session_id,
          message="Sorry, I encountered an error processing your message.",
          timestamp=datetime.now().isoformat(),
          success=False,
          error=str(e)
        )
        await manager.send_message(error_response.model_dump_json(), websocket)
                
  except WebSocketDisconnect:
    manager.disconnect(websocket)
    print(f"WebSocket connection closed for session: {session_id}")
    traceback.print_exc()

async def process_chat_message(message: str) -> str:
  """Process chat message with the task manager agent"""
  try:
    # Run the task manager agent with the user's message
    result = await run_task_manager_agent(message)
    
    # Return the agent's final output
    if result and result.final_output:
      return result.final_output
    else:
      return "I couldn't process your request at the moment. Please try again."
          
  except Exception as e:
    print(f"Error processing message: {e}")
    return "I encountered an error while processing your message. Please try again."
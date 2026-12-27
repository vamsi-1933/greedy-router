from pydantic import BaseModel

class ChatRequest(BaseModel):
    prompt: str
    user_id: str = "test-user"
    policy: str = "auto_router"
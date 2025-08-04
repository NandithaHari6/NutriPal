
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
import json
from pydantic import BaseModel
from typing import List, Optional
import base64

from .graph import app as langgraph_app

app = FastAPI()

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

class UserPreferences(BaseModel):
    dietary: Optional[List[str]] = []
    health_conditions: Optional[List[str]] = []
    allergies: Optional[List[str]] = []

@app.post("/analyze-ingredients/")
async def analyze_ingredients(
    file: UploadFile = File(...),
    user_preferences_str: str = Form(...)
):
    try:
        user_preferences = json.loads(user_preferences_str)
        image_data = await file.read()
        image_b64 = base64.b64encode(image_data).decode("utf-8")

        inputs = {
            "user_preferences": user_preferences,
            "image_data": image_b64
        }

        result = langgraph_app.invoke(inputs)
        
    
        return result["analysis_results"]
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

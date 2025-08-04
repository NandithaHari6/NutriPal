

from langgraph.graph import StateGraph, END
from typing import TypedDict, Annotated, List
import base64
from doctr.io import DocumentFile
from doctr.models import ocr_predictor
import tensorflow as tf
import numpy as np
import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from dotenv import load_dotenv

load_dotenv()

class GraphState(TypedDict):
    user_preferences: dict
    image_data: str
    ingredient_text: str
    analysis_results: dict
    error_message: str

def extract_text_from_image(state):
    print("---EXTRACTING TEXT FROM IMAGE---")
    try:
        image_data = base64.b64decode(state["image_data"])
        
        # Temporarily write image to disk for doctr
        with open("temp_image.jpg", "wb") as f:
            f.write(image_data)

        model = ocr_predictor(pretrained=True)
        doc = DocumentFile.from_images(["temp_image.jpg"])
        result = model(doc)
        
        # Clean up temporary image
        os.remove("temp_image.jpg")

        # Extract text from the result
        json_output = result.export()
        text = ""
        for page in json_output['pages']:
            for block in page['blocks']:
                for line in block['lines']:
                    for word in line['words']:
                        text += word['value'] + " "
                    text += "\n"
        print("ocr result", text)
        return {"ingredient_text": text.strip(), "error_message": None}
    except Exception as e:
        return {"ingredient_text": None, "error_message": str(e)}

def analyze_ingredients(state):
    print("---ANALYZING INGREDIENTS---")
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert at analyzing food ingredient lists based on user preferences. Your goal is to provide a structured JSON output.. If the food contains an item that user is allergic to , answer must be /'yes you are allergic /' and mention the name of the item in the ingredient list that user is allergic to, otherwise simply say '/No  you are not allergic to any items mentioned in ingredient list, it is safe to consume. If the food contains an item that user that is not consumed by a person with the selected dietry preference , answer must be /'yes this contains ingredients that you do not consume /' and mention the name of the item in the ingredient list that deviates from user's dietry preference, , otherwise simply say 'all ingredients align with your dietry prefernece, it is safe to consume. For example, egg in the ingredient list of a vegeterian must give a yes and egg in list of an eggiterian should give safe to consume"),
        ("user", """Analyze the following ingredient list based on the user's preferences.
        
        User Preferences:
        - Dietary: {dietary}
        - Health Conditions: {health_conditions}
        - Allergies: {allergies}

        Ingredient List:
        {ingredient_text}

        Provide a JSON output with the following format:
        {{
            "dietry_preferences": "yes/no, if no the condratictory ingredient",
            "health_condition": "yes/no, if no the problem causing ingredient",
            "allergens": "yes/no, if no the problem causing allergen",
            "ingredients": "list of all ingredients",
            "health_score": "a score from 1 to 10",
            "banned_ingredients": "yes/no, if yes:banned_ingredient"
        }}
        """)
    ])
    
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
    parser = JsonOutputParser()
    
    chain = prompt | llm | parser
    
    try:
        result = chain.invoke({
            "dietary": ", ".join(state["user_preferences"].get("dietary", [])),
            "health_conditions": ", ".join(state["user_preferences"].get("health_conditions", [])),
            "allergies": ", ".join(state["user_preferences"].get("allergies", [])),
            "ingredient_text": state["ingredient_text"]
        })
        return {"analysis_results": result}
    except Exception as e:
        return {"error_message": str(e)}

def check_ocr_success(state):
    if state.get("error_message"):
        return "end"
    else:
        return "analyze"

# Define the graph
workflow = StateGraph(GraphState)

workflow.add_node("extract_text", extract_text_from_image)
workflow.add_node("analyze", analyze_ingredients)

workflow.set_entry_point("extract_text")

workflow.add_conditional_edges(
    "extract_text",
    check_ocr_success,
    {
        "analyze": "analyze",
        "end": END
    }
)
workflow.add_edge("analyze", END)

app = workflow.compile()

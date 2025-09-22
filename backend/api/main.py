# # /app/api/main.py

# import os
# import io
# from fastapi import FastAPI, HTTPException, UploadFile, File, Form
# from typing import Dict, Any, Optional
# from dotenv import load_dotenv
# import pypdf

# # --- Load Environment Variables & Set Up Path ---
# load_dotenv()
# import sys
# sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# # --- Import Your LangGraph Agents ---
# from agents.script_parser_agent import script_parser_agent
# from agents.asset_generator_agent import asset_generator_agent
# from agents.shot_division_agent import shot_division_agent

# # --- Initialize FastAPI App ---
# app = FastAPI(
#     title="Filmmaking Pipeline Server",
#     description="An API with separate endpoints for each stage of the filmmaking pipeline.",
#     version="2.1.0"
# )

# # --- Reusable Helper Functions for Agent Logic & Input Handling ---

# async def get_script_text_from_request(file: Optional[UploadFile], script_text: Optional[str]) -> str:
#     """Extracts raw text from either a file upload or a form field."""
#     if file:
#         filename = file.filename.lower()
#         contents = await file.read()
#         if filename.endswith(('.txt', '.fdx')):
#             return contents.decode('utf-8')
#         elif filename.endswith('.pdf'):
#             try:
#                 pdf_reader = pypdf.PdfReader(io.BytesIO(contents))
#                 return "\n".join([page.extract_text() for page in pdf_reader.pages])
#             except Exception as e:
#                 raise HTTPException(status_code=400, detail=f"Error processing PDF: {e}")
#         else:
#             raise HTTPException(status_code=400, detail="Unsupported file type. Use .txt, .pdf, or .fdx.")
#     elif script_text:
#         return script_text
#     else:
#         raise HTTPException(status_code=400, detail="No script provided. Please upload a file or paste text.")

# async def run_parser(script_text: str) -> Dict[str, Any]:
#     """Runs the script parsing agent."""
#     print("--- PIPELINE STEP 1: PARSING SCRIPT ---")
#     parser_input = {"script_text": script_text}
#     parser_result = script_parser_agent.invoke(parser_input)
#     if parser_result.get("error"):
#         raise HTTPException(status_code=500, detail=f"Error during Parsing: {parser_result['error']}")
#     full_project_json = parser_result.get("final_project")
#     if not full_project_json:
#         raise HTTPException(status_code=500, detail="Parsing agent ran but returned no project data.")
#     return full_project_json

# async def run_asset_generator(full_project_json: Dict[str, Any]) -> Dict[str, Any]:
#     """Runs the asset generation agent."""
#     print("--- PIPELINE STEP 2: GENERATING ASSETS ---")
#     asset_input = {"full_project_json": full_project_json, "style_bible": {}}
#     asset_result = asset_generator_agent.invoke(asset_input)
#     if asset_result.get("error"):
#         raise HTTPException(status_code=500, detail=f"Error during Asset Generation: {asset_result['error']}")
#     generated_assets = asset_result.get("generated_assets")
#     if not generated_assets:
#          raise HTTPException(status_code=500, detail="Asset generation agent ran but returned no assets.")
#     return generated_assets

# async def run_shot_division(full_project_json: Dict[str, Any]) -> Dict[str, Any]:
#     """Runs the shot division agent."""
#     print("--- PIPELINE STEP 3: DIVIDING SHOTS ---")
#     shot_division_input = {"full_project_json": full_project_json, "style_bible": {}}
#     shot_division_result = shot_division_agent.invoke(shot_division_input)
#     if shot_division_result.get("error"):
#         raise HTTPException(status_code=500, detail=f"Error during Shot Division: {shot_division_result['error']}")
#     final_shot_list = shot_division_result.get("final_output")
#     if not final_shot_list:
#         raise HTTPException(status_code=500, detail="Shot division agent ran but returned no final output.")
#     return final_shot_list


# # --- Main API Endpoints ---

# @app.post("/parse-script", summary="Run Parsing Pipeline Only")
# async def parse_only_endpoint(
#     file: Optional[UploadFile] = File(None, description="Upload a script file."),
#     script_text: Optional[str] = Form(None, description="Paste script text directly.")
# ):
#     """Takes a script and returns the detailed parsed project structure."""
#     text_content = await get_script_text_from_request(file, script_text)
#     parsed_project = await run_parser(text_content)
#     return parsed_project

# @app.post("/generate-assets", summary="Run Parse & Asset Generation Pipeline")
# async def generate_assets_endpoint(
#     file: Optional[UploadFile] = File(None, description="Upload a script file."),
#     script_text: Optional[str] = Form(None, description="Paste script text directly.")
# ):
#     """Takes a script, parses it, and returns the generated asset packs."""
#     text_content = await get_script_text_from_request(file, script_text)
#     parsed_project = await run_parser(text_content)
#     generated_assets = await run_asset_generator(parsed_project)
#     return generated_assets

# @app.post("/generate-shot-division", summary="Run Full Parse, Asset, & Shot Division Pipeline")
# async def generate_shots_endpoint(
#     file: Optional[UploadFile] = File(None, description="Upload a script file."),
#     script_text: Optional[str] = Form(None, description="Paste script text directly.")
# ):
#     """Takes a script and runs the entire pipeline, returning the final shot list."""
#     text_content = await get_script_text_from_request(file, script_text)
#     parsed_project = await run_parser(text_content)
#     await run_asset_generator(parsed_project) # Run this step, but we don't need its output for the next
#     final_shot_list = await run_shot_division(parsed_project)
#     return final_shot_list


# @app.get("/", summary="Health Check")
# def read_root():
#     """A simple health check endpoint to confirm the server is running."""
#     return {"status": "ok", "message": "Filmmaking Pipeline Server is running."}


# /app/api/main.py
# /backend/app/api/main.py
# /backend/api/main.py

import os
import io
import uuid
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any, Optional
from dotenv import load_dotenv
import pypdf
from pydantic import BaseModel

# --- Load Environment Variables ---
# The .env file should be in the root 'filmmaking-agent' directory
load_dotenv()

# --- Import Your LangGraph Agents ---
# The server command will handle the path, so we can import directly
from backend.agents.script_parser_agent import script_parser_agent
from backend.agents.asset_generator_agent import asset_generator_agent
from backend.agents.shot_division_agent import shot_division_agent

# --- Initialize FastAPI App ---
app = FastAPI(
    title="Interactive Filmmaking Server",
    description="An API for a stateful, step-by-step filmmaking pipeline with user editing.",
    version="4.2.0"
)

# --- Add CORS Middleware ---
origins = [
    "null",  # for local file://
    "http://127.0.0.1",
    "http://localhost",
    "http://127.0.0.1:5500",
    "http://localhost:5500",

]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- In-Memory Project Storage ---
project_storage: Dict[str, Dict[str, Any]] = {}

# --- Pydantic model for receiving intermediate project data ---
class ProjectDataInput(BaseModel):
    full_project_json: Dict[str, Any]

# --- Reusable Helper Functions ---
async def get_script_text_from_request(file: Optional[UploadFile], script_text: Optional[str]) -> str:
    if file:
        filename = file.filename.lower()
        contents = await file.read()
        if filename.endswith(('.txt', '.fdx')):
            return contents.decode('utf-8')
        elif filename.endswith('.pdf'):
            try:
                pdf_reader = pypdf.PdfReader(io.BytesIO(contents))
                return "\n".join([page.extract_text() for page in pdf_reader.pages])
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Error processing PDF: {e}")
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type.")
    elif script_text:
        return script_text
    else:
        raise HTTPException(status_code=400, detail="No script provided.")

# --- Main Interactive API Endpoints ---
@app.post("/start-project", summary="Step 1: Start a Project and Parse the Script")
async def start_project_endpoint(
    file: Optional[UploadFile] = File(None),
    script_text: Optional[str] = Form(None)
):
    text_content = await get_script_text_from_request(file, script_text)
    
    print("--- PIPELINE STEP 1: PARSING SCRIPT ---")
    parser_input = {"script_text": text_content}
    parser_result = script_parser_agent.invoke(parser_input)
    if parser_result.get("error"):
        raise HTTPException(status_code=500, detail=f"Error during Parsing: {parser_result['error']}")
    
    parsed_project = parser_result.get("final_project")
    if not parsed_project:
        raise HTTPException(status_code=500, detail="Parsing agent returned no project data.")

    project_id = str(uuid.uuid4())
    project_storage[project_id] = {"parsed_data": parsed_project}
    
    print(f"--- Project {project_id} created. Pausing for user input. ---")
    
    return {"project_id": project_id, "parsed_data": parsed_project}


@app.post("/continue-project/{project_id}", summary="Step 2: Continue Project with Edited Data")
async def continue_project_endpoint(project_id: str, request: ProjectDataInput):
    if project_id not in project_storage:
        raise HTTPException(status_code=404, detail="Project not found.")

    edited_parsed_data = request.full_project_json
    
    print(f"--- Resuming Project {project_id}. STEP 2: GENERATING ASSETS ---")
    asset_input = {"full_project_json": edited_parsed_data, "style_bible": {}}
    asset_result = asset_generator_agent.invoke(asset_input)
    if asset_result.get("error"):
        raise HTTPException(status_code=500, detail=f"Error during Asset Generation: {asset_result['error']}")

    print(f"--- Project {project_id}. STEP 3: DIVIDING SHOTS ---")
    shot_division_input = {"full_project_json": edited_parsed_data, "style_bible": {}}
    shot_division_result = shot_division_agent.invoke(shot_division_input)
    if shot_division_result.get("error"):
        raise HTTPException(status_code=500, detail=f"Error during Shot Division: {shot_division_result['error']}")
    
    final_shot_list = shot_division_result.get("final_output")
    if not final_shot_list:
        raise HTTPException(status_code=500, detail="Shot division agent returned no final output.")

    del project_storage[project_id]
    
    print(f"--- Project {project_id} COMPLETED SUCCESSFULLY ---")
    return final_shot_list

@app.get("/", summary="Health Check")
def read_root():
    return {"status": "ok", "message": "Filmmaking Pipeline Server is running."}

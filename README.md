# AI Filmmaking Pipeline Agent

## 🎬 Objective

This project is an AI-powered, multi-agent system designed to automate the pre-production pipeline for filmmakers and content creators. The goal is to transform a raw film script into a complete, storyboard-ready package with detailed character assets, environment guides, and a cinematic shot list, all through an interactive web interface.

## ✨ Current Status

The project is currently in a functional prototype stage. It consists of:
* A **stateful backend server** built with FastAPI.
* A **three-agent pipeline** orchestrated by LangGraph using Google's Gemini models.
* An **interactive frontend** that allows users to upload a script, edit the parsed data, and continue the workflow to generate the final output.

---
## 🛠️ Tech Stack

* **Backend**: Python, FastAPI
* **AI Framework**: LangChain, LangGraph
* **LLM**: Google Gemini 2.0 Flash
* **Data Validation**: Pydantic
* **Server**: Uvicorn
* **Frontend**: HTML, JavaScript, Tailwind CSS

---
## 🚀 How to Run the Application

### Prerequisites
1.  Python 3.10+
2.  Google Cloud SDK installed and authenticated (`gcloud auth application-default login`).

### Backend Setup (Terminal 1)

1.  **Navigate to the project root**:
    ```bash
    cd /path/to/your/filmmaking-agent
    ```
2.  **Create and activate a virtual environment** inside the `backend` folder:
    ```bash
    python -m venv backend/.venv
    source backend/.venv/bin/activate
    ```
3.  **Install dependencies**:
    ```bash
    pip install -r backend/requirements.txt
    ```
4.  **Set up your `.env` file**: Create a `.env` file in the `backend` directory and add your Google API key:
    ```
    GOOGLE_API_KEY="YOUR_API_KEY_HERE"
    ```
5.  **Run the backend server** from the **root `filmmaking-agent` directory**:
    ```bash
    uvicorn backend.api.main:app --reload
    ```
    The server will be running at `http://127.0.0.1:8000`. Leave this terminal open.

### Frontend Setup (Terminal 2)

1.  **Navigate to the `frontend` directory**:
    ```bash
    cd /path/to/your/filmmaking-agent/frontend
    ```
2.  **Start the simple Python web server**:
    ```bash
    python -m http.server 8080
    ```
3.  **Access the application** by opening `http://localhost:8080` in your web browser.

---
## 🤖 The Agents & Workflow

The application uses a stateful, interactive workflow that gives the user creative control at a critical checkpoint.

### Interactive Workflow
1.  **Start Project**: The user uploads a script to the `/start-project` endpoint. The **Script Parsing Agent** runs, and the server saves the state, returning a unique `project_id` and the parsed JSON.
2.  **User Edit**: The frontend displays this JSON in an editable text area. The user can correct character descriptions, tweak beat purposes, or make any other changes.
3.  **Continue Project**: The user submits the (potentially edited) JSON to the `/continue-project/{project_id}` endpoint. The server retrieves the project and runs the remaining agents in sequence:
    * The **Asset Generation Agent** runs to create prompts.
    * The **Shot Division Agent** runs to create the final shot list.
    * The final storyboard-ready JSON is returned to the user.

### Agent Descriptions
1.  **Script Parsing Agent**: Performs a deep, storyboard-aware analysis of the script. It extracts characters with detailed attributes, breaks scenes into narrative beats with purpose and emotion, identifies props, and atomizes dialogue.
2.  **Asset Generation Agent**: Acts as a "Creative Director." It takes the parsed project data and a Style Bible to generate a complete list of cinematic and story-aligned prompts for every required visual asset (character turnarounds, expressions, action poses, environment angles, etc.).
3.  **Shot Division Agent**: Acts as a "Cinematographer." It translates each scene's narrative beats into a sequence of concrete cinematic shots, specifying shot types, camera angles, lens choices, and movement to visually tell the story.

---
## 🗺️ The Plan Ahead (Roadmap)

This prototype has laid a strong foundation. Here are the next steps to build a complete end-to-end tool:

* **Implement Real Image Generation**:
    * Replace the simulation in the Asset Generation Agent with actual calls to an image generation model (like Imagen via Vertex AI) to create the visual assets based on the generated prompts.

* **Add a Storyboard/Animatic Agent (Agent 4)**:
    * Create a new agent that takes the shot list and the generated image assets.
    * Use a tool like **FFmpeg** to stitch the images together according to the shot list timings, creating a simple video animatic.

* **Integrate Audio Generation**:
    * Add a new agent that uses a Text-to-Speech service (e.g., ElevenLabs) to generate dialogue audio for each line in the script.
    * Mux this audio into the video animatic created by the Storyboard Agent.

* **Persistent State Management**:
    * Replace the current in-memory `project_storage` with a robust database solution like **Postgres** (for metadata) and **Redis** (for session management/job queues). This will allow projects to be saved and revisited.

* **Robust Background Jobs**:
    * Integrate a job queue system (e.g., **Celery/BullMQ + Redis**) to handle long-running tasks like image generation and video rendering in the background, improving UI responsiveness.

* **UI/UX Enhancements**:
    * Develop the frontend into a more sophisticated interface that displays the data in a visually appealing way (e.g., showing character sheets, shot lists, and the final storyboard) instead of just raw JSON.

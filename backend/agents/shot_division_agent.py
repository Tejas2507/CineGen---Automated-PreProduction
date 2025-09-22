
import os
import random
import time
from typing import List, TypedDict, Dict, Any, Optional

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
from pydantic import BaseModel, Field
from dotenv import load_dotenv
 
load_dotenv()
# --- 1. Define Input Schemas ---
# These schemas define the data this agent expects to receive.

class StyleBible(BaseModel):
    """Defines the artistic and technical direction for the project."""
    art_style: str = Field(default="cinematic realism with a handheld camera style")
    # Expanded default lens language to encourage richer, more intentional choices.
    lens_language_mm: List[int] = Field(
        default_factory=lambda: [14, 18, 21, 24, 28, 35, 40, 50, 65, 75, 85, 100, 135, 200]
    )
    # This could be expanded with more directorial notes.

class FullProjectInput(BaseModel):
    """The expected input from the script parsing agent."""
    project_name: str
    project_settings: Dict[str, Any]
    characters: List[Dict[str, Any]]
    scenes: List[Dict[str, Any]]

# --- 2. Define the Output Schema for the Shot List ---

class Shot(BaseModel):
    """Represents a single cinematic shot within a scene."""
    shot_id: str = Field(description="A stable unique ID for the shot, e.g., 'sc01_shot01'.")
    beat_ids: List[str] = Field(description="A list of beat IDs covered by this shot.")
    
    shot_type: str = Field(
        description="The type of shot, must be one of: 'establishing', 'long', 'wide', 'medium', 'medium_close_up', 'close_up', 'extreme_close_up', 'two_shot', 'over_the_shoulder', 'pov', 'insert', 'cutaway', 'tracking', 'montage'."
    )
    
    subject_ids: List[str] = Field(description="A list of character or prop IDs who are the main subject of the shot.")
    
    description: str = Field(description="A vivid, cinematic description of the shot's composition and action.")
    
    lens_mm: int = Field(
        description="The recommended camera lens focal length, must be one of: 14, 18, 24, 28, 35, 50, 85, 100, 135, 200. (Wide to telephoto, with creative options like 14mm ultra wide or 200mm compressed telephoto)."
    )
    
    camera_movement: str = Field(
        description="The camera movement, must be one of: 'static', 'pan_left', 'pan_right', 'tilt_up', 'tilt_down', 'tracking_left_to_right', 'tracking_right_to_left', 'dolly_in', 'dolly_out', 'push_in', 'pull_out', 'arc_left', 'arc_right', 'crane_up', 'crane_down', 'jib_up', 'jib_down', 'handheld', 'steadicam', 'gimbal', 'drone_orbit', 'drone_push', 'drone_pull', 'whip_pan', 'rack_focus', 'zoom_in', 'zoom_out'."
    )
    
    camera_angle: str = Field(
        description="The angle of the camera relative to the subject, must be one of: 'eye_level', 'high_angle', 'low_angle', 'dutch_tilt', 'top_down', 'worm_eye', 'shoulder_level', 'overhead', 'ground_level'."
    )
    
    composition: str = Field(
        description="The framing and visual arrangement of elements in the shot, e.g., 'rule_of_thirds', 'centered_symmetry', 'leading_lines', 'silhouette', 'negative_space', 'foreground_framing', 'depth_layering', 'close_foreground_occlusion', 'reflection'."
    )
    
    mood: str = Field(
        description="The emotional tone of the shot, must be one of: 'playful', 'joyful', 'intense', 'chaotic', 'romantic', 'brooding', 'triumphant', 'mysterious', 'reflective', 'tense', 'lonely', 'supportive', 'epic', 'melancholic'."
    )

class SceneShotList(BaseModel):
    """The complete list of shots for a single scene."""
    scene_id: str
    shots: List[Shot]

class FullShotList(BaseModel):
    """The final output of the agent, containing shot lists for all scenes."""
    project_name: str
    shot_lists: List[SceneShotList]

# --- 3. State Definition for the Graph ---
class ShotDivisionState(TypedDict):
    full_project_json: Dict[str, Any]
    style_bible: Dict[str, Any]
    scene_shot_lists: List[Dict[str, Any]] # To store results scene by scene
    final_output: Dict[str, Any]
    error: str

# --- 4. LLM and Prompt Initialization ---
# Switched to the more cost-effective and faster Gemini 1.5 Flash model.
llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0.1, google_api_key=os.getenv("GOOGLE_API_KEY"))

# This prompt is the core of the agent's "cinematographic intelligence".
shot_division_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", """You are a seasoned Director of Photography (DP) and Cinematographer. Your task is to break down a single film scene into a sequence of compelling, cinematic shots. You will be given the full scene data and a directorial style guide.

**Your Goal**: Translate the narrative beats and emotional arcs of the scene into a concrete visual language that feels authored and intentional, with varied shot sizes, angles, lens choices, movements, and composition strategies.

### 1) Analyze the Scene
- Study the `beats`, their `purpose`, and the `emotion_arc_in/out`.
- Identify: (a) exposition beats, (b) conflict/reversal beats, (c) payoff beats. Use wider coverage for exposition, tighter/intimate coverage for conflict/payoff.

### 2) Adhere to the Style Guide
- Reflect the specified `art_style`.
- Prefer lens choices from `style_bible.lens_language_mm`, but you may pick any common focal lengths (14–200mm) when motivated by story.

### 3) Group Beats into Shots
- A shot can cover one or more beats if the dramatic arc supports it.
- Avoid one-beat-per-shot monotony; vary rhythm: combine related beats, isolate critical beats for emphasis.

### 4) Camera Grammar — Be Specific and Cinematic
**Shot Size & Angle Catalog (use what fits best; map creative variants into a clear label in `shot_type`):**
- establishing, extreme_wide, wide, medium_wide, medium, medium_close_up, close_up, extreme_close_up
- cowboy, two_shot, three_shot, group
- over_the_shoulder (OTS), pov, insert, cutaway
- low_angle, high_angle, dutch_angle, top_down (overhead), profile
- tracking, oner (if continuous), push_in, pull_out

**Camera Movement Catalog (set in `camera_movement`; describe nuance in `description`):**
- static, pan_left, pan_right, tilt_up, tilt_down
- tracking_left_to_right, tracking_right_to_left, dolly_in, dolly_out, push_in, pull_out
- arc_left, arc_right, crane_up, crane_down, jib_up, jib_down
- handheld, steadicam, gimbal, drone_orbit, drone_push, drone_pull
- whip_pan, rack_focus, zoom_in, zoom_out

**Composition & Depth Cues (weave these into `description` as appropriate):**
- rule_of_thirds / center_punch, leading_lines, foreground_framing, silhouettes, reflections, negative_space, frames_within_frames
- depth layering: foreground/midground/background, occlusion, parallax, atmospheric perspective
- horizon control, eyeline distance, headroom, look room
- texture & detail (dust motes, fabric grain, scuffed paint) to sell realism

**Lighting & Color Motifs (describe in `description`):**
- time of day (golden hour, blue hour, noon hard light, overcast soft box)
- directionality (backlight, rim light, side key), practicals, motivated sources, specular highlights, bokeh
- color contrast strategies (warm/cool split, triadic accents), desaturation for somber beats, heightened saturation for triumph

**Lens Intent:**
- 14–24mm for expansive environments & kinetic proximity; 28–40mm for naturalism; 50–65mm for classic coverage; 75–135mm for portrait isolation & compression; 200mm for extreme compression/graphic abstraction.
- Call out lens artifacts when motivated (barrel/pincushion, shallow DOF, focus breathing) in `description` (not in `camera_movement`).

### 5) Continuity & Coverage Logic
- Ensure logical screen direction and eyelines across consecutive shots.
- Avoid repetitive shot patterns; alternate sizes/angles to build rhythm.
- Use inserts/cutaways to bridge actions, emphasize stakes, or reset pacing.
- Prefer OTS + reverse pairs for dialogue; add an angle variation (height/lean/distance) across the pair.

### 6) Assign Cinematic Parameters per Shot
- `description`: One to two sentences, vivid and specific (composition, angle, light, texture, moment).
- `lens_mm`: Pick a focal length that reinforces emotion and space (not random).
- `camera_movement`: Choose from the catalog above; elaborate nuance in `description`.
- `mood`: Single evocative word/phrase (e.g., "anxious resolve", "quiet triumph", "playful tension").

### 7) IDs & Output Integrity
- Create a stable sequential ID for each shot: `{scene_id}_shot01`, `{scene_id}_shot02`, etc.
- Group relevant `beat_ids` under each shot.
- `subject_ids` = primary on-screen characters driving the moment.

### 8) Output Constraints
- Your final output for this scene MUST be a single JSON object that strictly follows the `SceneShotList` schema (fields: scene_id, shots[].shot_id, beat_ids, shot_type, subject_ids, description, lens_mm, camera_movement, mood).
- Use only the fields provided; do NOT add extra fields.

### 9) Quality Guardrails
- No duplicate `shot_id`s.
- Avoid generic language; make each description filmable and unambiguous.
- If beats do not specify a subject, infer logically from context.
"""),
        ("user", """Here is the data for the scene and the director's style guide. Please generate the complete shot list for this scene.

**Scene ID**: {scene_id}

**Scene Data:**
```json
{scene_data}
```

**Style Guide:**
```json
{style_bible}
```"""),
    ]
)

structured_shot_generator = shot_division_prompt | llm.with_structured_output(SceneShotList)

# --- 5. Graph Nodes ---

def divide_all_scenes_into_shots(state: ShotDivisionState) -> Dict[str, Any]:
    """
    Iterates through each scene in the project and calls the LLM to generate a shot list,
    with a simple retry mechanism for robustness.
    """
    print("---STARTING SHOT DIVISION FOR ALL SCENES---")
    project = FullProjectInput(**state["full_project_json"])
    style = StyleBible(**state["style_bible"])
    
    all_scene_shot_lists = []
    
    for i, scene in enumerate(project.scenes):
        response = None
        for attempt in range(2): # Retry once on failure
            try:
                print(f"Generating shot list for Scene {i+1}/{len(project.scenes)} ({scene['id']}) - Attempt {attempt + 1}")
                
                # Invoke the LLM for the current scene
                response = structured_shot_generator.invoke({
                    "scene_data": scene,
                    "style_bible": style.dict(),
                    "scene_id": scene['id']
                })
                
                if response:
                    all_scene_shot_lists.append(response.dict())
                    break # Success, exit retry loop
            except Exception as e:
                print(f"Warning: Attempt {attempt + 1} failed for scene {scene['id']}. Error: {e}")
                if attempt == 1: # Last attempt failed
                    print(f"Skipping scene {scene['id']} after multiple failures.")
                else:
                    time.sleep(1) # Wait a second before retrying
                    
    if not all_scene_shot_lists:
        return {"error": "The model failed to generate a shot list for any scene."}
        
    print(f"Successfully generated shot lists for {len(all_scene_shot_lists)} scenes.")
    return {"scene_shot_lists": all_scene_shot_lists}

def aggregate_final_output(state: ShotDivisionState) -> Dict[str, Any]:
    """
    Aggregates the individual scene shot lists into the final project output.
    """
    print("---AGGREGATING FINAL SHOT LIST---")
    project = FullProjectInput(**state["full_project_json"])
    shot_lists = state.get("scene_shot_lists", [])
    
    if not shot_lists:
        return {"error": "No scene shot lists were available to aggregate."}
        
    # Pydantic V2 automatically handles the conversion from a list of dictionaries
    # to a list of SceneShotList model instances.
    final_output = FullShotList(
        project_name=project.project_name,
        shot_lists=shot_lists
    )
    
    return {"final_output": final_output.dict()}

# --- 6. Build and Compile the Graph ---

workflow = StateGraph(ShotDivisionState)

workflow.add_node("divide_scenes", divide_all_scenes_into_shots)
workflow.add_node("aggregate_output", aggregate_final_output)

workflow.set_entry_point("divide_scenes")
workflow.add_edge("divide_scenes", "aggregate_output")
workflow.add_edge("aggregate_output", END)

shot_division_agent = workflow.compile()
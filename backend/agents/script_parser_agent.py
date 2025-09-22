# # app/agents/script_parser_agent.py

# import re
# from typing import List, TypedDict, Dict, Any

# from dotenv import load_dotenv
# from pydantic import BaseModel, Field
# from langchain_core.prompts import ChatPromptTemplate
# from langchain_google_genai import ChatGoogleGenerativeAI
# from langgraph.graph import StateGraph, END

# # --- 1. Define the detailed output schemas using Pydantic ---

# load_dotenv()

# class Beat(BaseModel):
#     """Represents a single beat or moment within a scene, tagged with an emotion."""
#     beat_description: str = Field(description="A short description of the action or dialogue in this beat.")
#     emotion: str = Field(description="The dominant emotion of this beat (e.g., 'Tense', 'Comedic', 'Melancholy').")

# class CharacterInfo(BaseModel):
#     """Represents a character with a brief description."""
#     name: str = Field(description="The name of the character.")
#     description: str = Field(description="A brief description of the character's appearance, personality, or role in the scene.")

# class ParsedScene(BaseModel):
#     """Structured representation of a single parsed scene."""
#     scene_heading: str = Field(description="The original scene heading (e.g., 'INT. COFFEE SHOP - DAY').")
#     summary: str = Field(description="A concise summary of the events that occur in this scene.")
#     characters: List[CharacterInfo] = Field(description="A list of characters present in this scene with their descriptions.")
#     location: str = Field(description="The primary location of the scene.")
#     time_of_day: str = Field(description="The time of day the scene takes place.")
#     beats: List[Beat] = Field(description="A list of sequential beats that make up the scene.")
#     estimated_duration_seconds: int = Field(description="An estimated duration of the scene in seconds.")

# class FinalParsedScript(BaseModel):
#     """The final, aggregated output for the entire script."""
#     title: str = Field(description="The title of the script, if available.", default="Untitled Script")
#     characters: List[CharacterInfo] = Field(description="A consolidated list of all unique characters in the script.")
#     scenes: List[ParsedScene] = Field(description="A list of all parsed scenes.")
#     total_estimated_duration_seconds: int = Field(description="The total estimated duration of the entire script in seconds.")

# # --- 2. Define the state for the LangGraph workflow ---

# class ScriptParsingState(TypedDict):
#     script_text: str
#     scene_texts: List[str]
#     parsed_scenes: List[Dict[str, Any]]
#     final_output: Dict[str, Any]
#     error: str

# # --- 3. Initialize the LLM ---

# # Using Gemini 1.5 Flash model
# llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash-latest", temperature=0.2)

# # Create a prompt template that instructs the LLM to parse a single scene
# scene_parser_prompt = ChatPromptTemplate.from_messages(
#     [
#         ("system", "You are an expert filmmaking assistant. Your task is to parse a single film script scene and extract detailed information in a structured JSON format. Analyze the action, dialogue, and subtext to identify characters, beats, emotions, and estimate the scene's duration."),
#         ("user", "Please parse the following scene:\n\n---\n{scene_text}\n---"),
#     ]
# )

# # Chain the prompt with the LLM and instruct it to use the ParsedScene schema
# structured_llm_parser = scene_parser_prompt | llm.with_structured_output(ParsedScene)

# # --- 4. Define the nodes for the graph ---

# def chunk_script_into_scenes(state: ScriptParsingState) -> Dict[str, Any]:
#     """
#     Splits the full script text into a list of scene strings.
#     Uses regex to find scene headings (INT., EXT., etc.).
#     """
#     print("---CHUNKING SCRIPT INTO SCENES---")
#     script_text = state["script_text"]
#     # Regex to split the script by scene headings
#     scene_headings_pattern = r'(?=\b(?:INT\.|EXT\.|I/E\.)\s.*)'
#     scenes = [scene.strip() for scene in re.split(scene_headings_pattern, script_text) if scene.strip()]
#     if not scenes:
#         return {"error": "No scenes found. Check script formatting."}
#     print(f"Found {len(scenes)} scenes.")
#     return {"scene_texts": scenes, "parsed_scenes": []}


# def parse_all_scenes(state: ScriptParsingState) -> Dict[str, Any]:
#     """
#     Invokes the LLM for each scene text to get structured data.
#     This uses .batch() for parallel processing of scenes.
#     """
#     print("---PARSING ALL SCENES---")
#     scene_texts = state.get("scene_texts", [])
#     if not scene_texts:
#         return {"error": "Scene texts are missing."}
    
#     # Use batch processing for efficiency
#     try:
#         parsed_scene_objects = structured_llm_parser.batch(
#             [{"scene_text": text} for text in scene_texts],
#             config={"max_concurrency": 5} # Adjust concurrency as needed
#         )
#         # Convert Pydantic objects to dictionaries for state
#         parsed_scenes_dicts = [p.dict() for p in parsed_scene_objects]
#         print(f"Successfully parsed {len(parsed_scenes_dicts)} scenes.")
#         return {"parsed_scenes": parsed_scenes_dicts}
#     except Exception as e:
#         print(f"An error occurred during scene parsing: {e}")
#         return {"error": f"Failed to parse scenes: {e}"}


# def aggregate_results(state: ScriptParsingState) -> Dict[str, Any]:
#     """
#     Aggregates the parsed data from all scenes into the final structure.
#     """
#     print("---AGGREGATING RESULTS---")
#     parsed_scenes = state.get("parsed_scenes", [])
#     if not parsed_scenes:
#         return {"error": "No parsed scenes to aggregate."}

#     all_characters = {}
#     total_duration = 0

#     for scene in parsed_scenes:
#         total_duration += scene.get("estimated_duration_seconds", 0)
#         for char_info in scene.get("characters", []):
#             # Avoid duplicate characters, keeping the first description found
#             if char_info['name'] not in all_characters:
#                 all_characters[char_info['name']] = char_info

#     final_script = FinalParsedScript(
#         scenes=parsed_scenes,
#         characters=list(all_characters.values()),
#         total_estimated_duration_seconds=total_duration
#     )
    
#     return {"final_output": final_script.dict()}

# # --- 5. Build the graph ---

# workflow = StateGraph(ScriptParsingState)

# workflow.add_node("chunk_scenes", chunk_script_into_scenes)
# workflow.add_node("parse_scenes", parse_all_scenes)
# workflow.add_node("aggregate_results", aggregate_results)

# workflow.set_entry_point("chunk_scenes")
# workflow.add_edge("chunk_scenes", "parse_scenes")
# workflow.add_edge("parse_scenes", "aggregate_results")
# workflow.add_edge("aggregate_results", END)

# script_parser_agent = workflow.compile()

# # --- Example Usage ---
# if __name__ == "__main__":
#     import json

#     sample_script = """
#     INT. DINER - NIGHT

#     Rain streaks down the windows of a nearly empty diner.
#     DAVID (40s), haggard and weary, nurses a cup of coffee. He stares at a faded photograph on the table.

#     A young, cheerful WAITRESS (20s) approaches his booth.

#     WAITRESS
#     More coffee, hon? You've been staring at that picture for an hour.

#     David looks up, startled. He forces a weak smile.

#     DAVID
#     (Quietly)
#     No, thank you. Just... thinking.

#     The waitress gives him a sympathetic look and moves on. David sighs, the weight of the world on his shoulders. He picks up the photo again. A tear rolls down his cheek.

#     EXT. ALLEYWAY - CONTINUOUS

#     The back door of the diner opens, and the WAITRESS steps out to throw away some trash.
#     She sees a shadowy FIGURE lurking near the dumpsters. She freezes.

#     WAITRESS
#     (Whispering)
#     Who's there?

#     The figure doesn't move. The waitress slowly backs away towards the door, her heart pounding in her chest.
#     """

#     inputs = {"script_text": sample_script}
#     result = script_parser_agent.invoke(inputs)

#     if "error" in result and result["error"]:
#         print(f"An error occurred: {result['error']}")
#     else:
#         # Pretty-print the final JSON output
#         final_json = json.dumps(result.get("final_output", {}), indent=2)
#         print(final_json)

# app/agents/script_parser_agent.py
# app/agents/script_parser_agent.py
# app/agents/script_parser_agent.py

import os
import re
import uuid
from typing import List, TypedDict, Dict, Any, Optional

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
from pydantic import BaseModel, Field

# --- 1. Schemas ---
# Schemas are updated to reflect the new, more robust workflow.

class ProjectSettings(BaseModel):
    fps: int = Field(default=24)
    default_aspect_ratio: str = Field(default="16:9")

class Character(BaseModel):
    id: str = Field(description="Stable unique identifier, e.g., 'char_ram'.")
    name: str
    age_range: str
    physical_markers: List[str] = Field(default_factory=list)
    wardrobe_palette: List[str] = Field(default_factory=list)
    silhouette_notes: str
    expression_set: List[str] = Field(default_factory=list)
    props_frequently_with: List[str] = Field(default_factory=list)

class Slugline(BaseModel):
    int_ext: str
    location: str
    time_of_day: str

class Beat(BaseModel):
    id: str = Field(description="Stable unique identifier for the beat, e.g., 'sc01_b1'.")
    description: str
    purpose: str
    emotion_arc_in: str
    emotion_arc_out: str
    required_props: List[str] = Field(default_factory=list)
    pose_tags: List[str] = Field(default_factory=list)
    continuity_notes: List[str] = Field(default_factory=list)

class Dialogue(BaseModel):
    id: str = Field(description="Stable unique identifier for the dialogue line, e.g., 'd1'.")
    speaker_id: str
    text: str
    beat_id: str
    parenthetical: Optional[str] = None

class Prop(BaseModel):
    id: str = Field(description="Stable unique identifier for the prop, e.g., 'prop_bicycle'.")
    name: str
    state: str

class Scene(BaseModel):
    # This schema is now simpler for the LLM to generate accurately.
    id: str = Field(description="Stable unique identifier for the scene, e.g., 'sc_01'.")
    scene_number: int
    slugline: Slugline
    summary: str
    ambience: List[str] = Field(default_factory=list)
    sfx_cues: List[str] = Field(default_factory=list)
    props: List[Prop] = Field(default_factory=list)
    beats: List[Beat]
    dialogue: List[Dialogue]
    vo: List[Dialogue] = Field(default_factory=list)
    # The LLM will now only extract the names, not the full character objects.
    character_names: List[str] = Field(description="A list of character NAMES that appear in this scene.")

class CharacterList(BaseModel):
    """A Pydantic model to hold the output of the character profiling step."""
    characters: List[Character]

class FullProject(BaseModel):
    project_name: str = Field(default="Untitled Project")
    project_settings: ProjectSettings = Field(default_factory=ProjectSettings)
    characters: List[Character]
    scenes: List[Scene]

# --- 2. State Definition ---
class ScriptParsingState(TypedDict):
    script_text: str
    scene_texts: List[str]
    parsed_scenes: List[Dict[str, Any]]
    character_profiles: List[Dict[str, Any]] # New state field
    final_project: Dict[str, Any]
    error: str

# --- 3. LLM and Prompt Initialization ---
llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0.1)

# Prompt for parsing a single scene (now simpler)
scene_parser_prompt = ChatPromptTemplate.from_messages(
    [
    ("system", 
     "You are a professional script breakdown artist. "
     "Parse a SINGLE film scene into a structured JSON (Scene schema). "
     "Enrich slugline with ambience cues, e.g., 'dimly lit', 'rain-slicked'. "
     "Extract beats with PURPOSE and EMOTIONAL ARC clearly noted. "
     "List props explicitly with state (e.g., 'rusty bicycle'). "
     "Keep character_names as names only."),
    ("user", "Parse scene number {scene_number}:\n\n---\n{scene_text}\n---"),
])
structured_scene_parser = scene_parser_prompt | llm.with_structured_output(Scene)

# New prompt for generating detailed character profiles
character_profiler_prompt = ChatPromptTemplate.from_messages(
    [
        ("system",
     "You are a character designer. Based on the full script, create profiles. "
     "Include silhouette notes, props often carried, wardrobe palette, quirks. "
     "Age range should be descriptive (e.g., 'mid-teens', 'late 40s'). "
     "Expression set: 5-6 emotionally varied expressions."),
    ("user", "Full Script:\n{script_text}\n\nCharacters:\n{character_names}"),
])
structured_character_profiler = character_profiler_prompt | llm.with_structured_output(CharacterList)


# --- 4. Graph Nodes ---

def chunk_script_into_scenes(state: ScriptParsingState) -> Dict[str, Any]:
    print("---CHUNKING SCRIPT INTO SCENES---")
    script_text = state["script_text"]
    scene_headings_pattern = r'(?=\b(?:INT\.|EXT\.|I/E\.)\s.*)'
    scenes = [scene.strip() for scene in re.split(scene_headings_pattern, script_text) if scene.strip()]
    if not scenes: return {"error": "No scenes found."}
    print(f"Found {len(scenes)} scenes.")
    return {"scene_texts": scenes}

def parse_all_scenes(state: ScriptParsingState) -> Dict[str, Any]:
    print("---PARSING ALL SCENES---")
    scene_texts = state.get("scene_texts", [])
    parsed_scenes_list = []
    for i, text in enumerate(scene_texts):
        try:
            print(f"Parsing scene {i+1}/{len(scene_texts)}...")
            response = structured_scene_parser.invoke({"scene_text": text, "scene_number": i + 1})
            parsed_scenes_list.append(response.dict())
        except Exception as e:
            print(f"Warning: Could not parse scene {i+1}. Error: {e}")
            continue
    if not parsed_scenes_list: return {"error": "The model failed to parse any scenes."}
    print(f"Successfully parsed {len(parsed_scenes_list)} scenes.")
    return {"parsed_scenes": parsed_scenes_list}

def generate_character_profiles(state: ScriptParsingState) -> Dict[str, Any]:
    """A new node to generate character profiles in a dedicated step."""
    print("---GENERATING CHARACTER PROFILES---")
    parsed_scenes = state.get("parsed_scenes", [])
    script_text = state["script_text"]
    
    # Collect all unique character names from all scenes
    unique_character_names = set()
    for scene in parsed_scenes:
        for name in scene.get("character_names", []):
            unique_character_names.add(name)
            
    if not unique_character_names:
        return {"character_profiles": []} # No characters to profile

    try:
        response = structured_character_profiler.invoke({
            "script_text": script_text,
            "character_names": list(unique_character_names)
        })
        print(f"Successfully generated {len(response.characters)} character profiles.")
        return {"character_profiles": [char.dict() for char in response.characters]}
    except Exception as e:
        print(f"Error generating character profiles: {e}")
        return {"error": f"Failed to generate character profiles: {e}"}

def aggregate_results(state: ScriptParsingState) -> Dict[str, Any]:
    print("---AGGREGATING FINAL PROJECT---")
    parsed_scenes = state.get("parsed_scenes", [])
    character_profiles = state.get("character_profiles", [])
    if not parsed_scenes: return {"error": "No parsed scenes available to aggregate."}

    # The character profiles are already generated, so we just add them.
    final_project_data = FullProject(
        characters=character_profiles,
        scenes=parsed_scenes
    )
    return {"final_project": final_project_data.dict()}

# --- 5. Build and Compile the Graph ---

workflow = StateGraph(ScriptParsingState)
workflow.add_node("chunk_scenes", chunk_script_into_scenes)
workflow.add_node("parse_scenes", parse_all_scenes)
workflow.add_node("generate_profiles", generate_character_profiles)
workflow.add_node("aggregate_results", aggregate_results)

workflow.set_entry_point("chunk_scenes")
workflow.add_edge("chunk_scenes", "parse_scenes")
workflow.add_edge("parse_scenes", "generate_profiles")
workflow.add_edge("generate_profiles", "aggregate_results")
workflow.add_edge("aggregate_results", END)

script_parser_agent = workflow.compile()

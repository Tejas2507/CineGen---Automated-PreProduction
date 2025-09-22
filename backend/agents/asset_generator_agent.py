# # app/agents/asset_generator_agent.py

# import base64
# import os
# from typing import List, TypedDict, Dict, Any

# from dotenv import load_dotenv
# from pydantic import BaseModel, Field
# from langchain_core.prompts import ChatPromptTemplate
# from langchain_google_genai import ChatGoogleGenerativeAI
# from langgraph.graph import StateGraph, END


# # We will use the Gemini API for prompt generation and Imagen for image generation
# # For this example, we'll simulate the Imagen call.
# # from google.cloud import aiplatform
# # from google.cloud.aiplatform.gapic.preview import prediction_service_client

# # --- 1. Define the schemas ---

# load_dotenv()

# class ImagePrompt(BaseModel):
#     """A detailed, descriptive prompt for an image generation model."""
#     asset_name: str = Field(description="The name of the asset, e.g., the character's name or the location.")
#     asset_type: str = Field(description="The type of asset, e.g., 'Character Concept' or 'Environment Concept'.")
#     prompt: str = Field(description="A highly detailed prompt for a text-to-image model, including style, lighting, and composition.")

# class GeneratedAsset(BaseModel):
#     """Represents a generated visual asset."""
#     asset_name: str
#     asset_type: str
#     prompt: str
#     image_b64: str # The generated image encoded in base64

# # --- 2. Define the state for the LangGraph workflow ---

# class AssetGenerationState(TypedDict):
#     parsed_script: Dict[str, Any]
#     image_prompts: List[Dict[str, Any]]
#     generated_assets: List[Dict[str, Any]]
#     error: str

# # --- 3. Initialize the LLM for Prompt Generation ---

# # Using Gemini 1.5 Flash for generating the detailed image prompts
# prompt_llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash-latest", temperature=0.3)

# # Create a prompt template for generating image prompts
# image_prompt_generation_template = ChatPromptTemplate.from_messages(
#     [
#         ("system", "You are a creative director and concept artist. Your task is to write a detailed, text-to-image prompt based on a character or environment description from a film script. The prompt should be suitable for a model like Imagen or Midjourney. Specify art style (e.g., 'photorealistic', 'cinematic concept art'), lighting, mood, and key visual elements which perfectly suits the mood of the script/scene."),
#         ("user", "Please generate a prompt for the following asset:\n\nAsset Name: {name}\nAsset Type: {asset_type}\nDescription: {description}"),
#     ]
# )

# # Chain the prompt with the LLM to get structured output
# structured_prompt_generator = image_prompt_generation_template | prompt_llm.with_structured_output(ImagePrompt)

# # --- 4. Define the nodes for the graph ---

# def create_image_prompts(state: AssetGenerationState) -> Dict[str, Any]:
#     """
#     Generates detailed image prompts for characters and key locations.
#     """
#     print("---CREATING IMAGE PROMPTS---")
#     parsed_script = state["parsed_script"]
#     characters = parsed_script.get("characters", [])
#     scenes = parsed_script.get("scenes", [])
    
#     requests = []
    
#     # Create prompts for characters
#     for char in characters:
#         requests.append({
#             "name": char.get("name"),
#             "asset_type": "Character Concept",
#             "description": char.get("description")
#         })
        
#     # Create prompts for unique locations
#     unique_locations = {scene.get("location") for scene in scenes if scene.get("location")}
#     for loc in unique_locations:
#         # Find the summary of the first scene at this location for context
#         scene_summary = next((s.get("summary") for s in scenes if s.get("location") == loc), "A key location in the story.")
#         requests.append({
#             "name": loc,
#             "asset_type": "Environment Concept",
#             "description": f"Location: {loc}. Scene context: {scene_summary}"
#         })

#     try:
#         image_prompts = structured_prompt_generator.batch(requests, config={"max_concurrency": 5})
#         print(f"Successfully generated {len(image_prompts)} image prompts.")
#         return {"image_prompts": [p.dict() for p in image_prompts]}
#     except Exception as e:
#         print(f"Error generating image prompts: {e}")
#         return {"error": str(e)}

# def generate_images_from_prompts(state: AssetGenerationState) -> Dict[str, Any]:
#     """
#     Calls an image generation model for each prompt.
#     *** THIS IS A SIMULATION ***
#     In a real application, you would call the Imagen API here.
#     """
#     print("---GENERATING IMAGES (SIMULATION)---")
#     image_prompts = state.get("image_prompts", [])
#     generated_assets = []

#     for prompt_data in image_prompts:
#         print(f"Generating image for: {prompt_data['asset_name']}")
#         print(f"  Prompt: {prompt_data['prompt']}")
        
#         # *** START REAL IMPLEMENTATION HERE ***
#         # 1. Authenticate with Google Cloud
#         # 2. Initialize the Imagen client
#         # 3. Call the prediction endpoint with the prompt
#         # 4. Get the base64 image data from the response
#         # Example (pseudo-code):
#         # response = imagen_client.predict(prompt=prompt_data['prompt'])
#         # image_b64 = response.predictions[0].bytes_base64_encoded
#         # *** END REAL IMPLEMENTATION HERE ***

#         # For now, we'll use a placeholder base64 string (a tiny red dot)
#         placeholder_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/wcAAwAB/epv2AAAAABJRU5ErkJggg=="
        
#         asset = GeneratedAsset(
#             asset_name=prompt_data["asset_name"],
#             asset_type=prompt_data["asset_type"],
#             prompt=prompt_data["prompt"],
#             image_b64=placeholder_b64
#         )
#         generated_assets.append(asset.dict())

#     print(f"Successfully generated {len(generated_assets)} assets.")
#     return {"generated_assets": generated_assets}

# # --- 5. Build the graph ---

# workflow = StateGraph(AssetGenerationState)

# workflow.add_node("create_image_prompts", create_image_prompts)
# workflow.add_node("generate_images", generate_images_from_prompts)

# workflow.set_entry_point("create_image_prompts")
# workflow.add_edge("create_image_prompts", "generate_images")
# workflow.add_edge("generate_images", END)

# asset_generator_agent = workflow.compile()

# # --- Example Usage ---
# if __name__ == "__main__":
#     import json

#     # This is the expected output from the script_parser_agent
#     sample_parsed_script = {
#         "title": "Untitled Script",
#         "characters": [
#             {
#                 "name": "DAVID",
#                 "description": "40s, haggard and weary, with the weight of the world on his shoulders."
#             },
#             {
#                 "name": "WAITRESS",
#                 "description": "20s, young and cheerful with a sympathetic nature."
#             }
#         ],
#         "scenes": [
#             {
#                 "scene_heading": "INT. DINER - NIGHT",
#                 "summary": "A weary man named David sits in a rainy diner, looking at a photograph, when a cheerful waitress offers him more coffee.",
#                 "characters": [
#                     {"name": "DAVID", "description": "40s, haggard and weary..."},
#                     {"name": "WAITRESS", "description": "20s, young and cheerful..."}
#                 ],
#                 "location": "Diner",
#                 "time_of_day": "Night",
#                 "beats": [],
#                 "estimated_duration_seconds": 60
#             },
#             {
#                 "scene_heading": "EXT. ALLEYWAY - CONTINUOUS",
#                 "summary": "The waitress takes out the trash and is startled by a shadowy figure lurking in the alleyway.",
#                 "characters": [{"name": "WAITRESS", "description": "20s, young and cheerful..."}],
#                 "location": "Alleyway",
#                 "time_of_day": "Night",
#                 "beats": [],
#                 "estimated_duration_seconds": 30
#             }
#         ],
#         "total_estimated_duration_seconds": 90
#     }

#     inputs = {"parsed_script": sample_parsed_script}
#     result = asset_generator_agent.invoke(inputs)

#     if "error" in result and result["error"]:
#         print(f"An error occurred: {result['error']}")
#     else:
#         final_json = json.dumps(result.get("generated_assets", {}), indent=2)
#         print("\n--- FINAL GENERATED ASSETS ---")
#         print(final_json)



import os
import random
from typing import List, TypedDict, Dict, Any, Optional

from langchain_google_genai import ChatGoogleGenerativeAI 
# from langchain_google_vertexai import ImageGenerationModel 
from langchain_core.prompts import ChatPromptTemplate 
from langgraph.graph import StateGraph, END
from pydantic import BaseModel, Field

# --- 1. Define Input and Style Bible Schemas ---

class StyleBible(BaseModel):
    """Defines the artistic and technical direction for the project."""
    render_model: str = Field(default="imagegeneration@006")
    art_style_tags: List[str] = Field(default_factory=lambda: ["cinematic", "semi-real", "warm desaturated colors"])
    color_palette: Dict[str, str] = Field(default_factory=dict, description="Key color mappings, e.g., {'school_house': '#A02C2C'}")
    lens_language_mm: List[int] = Field(default_factory=lambda: [35, 50, 85], description="Preferred camera lens focal lengths.")
    base_seed: int = Field(default_factory=lambda: random.randint(10000, 99999))

class FullProjectInput(BaseModel):
    """The expected input from the script parsing agent."""
    project_name: str
    project_settings: Dict[str, Any]
    characters: List[Dict[str, Any]]
    scenes: List[Dict[str, Any]]

# --- 2. Define the Schemas for the Final Asset Pack Output ---

class GeneratedImageView(BaseModel):
    view: str # e.g., "front", "3q_left", "profile_right"
    image_b64: str = Field(description="Base64 encoded string of the generated image.")
    prompt: str

class GeneratedExpressionView(BaseModel):
    label: str # e.g., "embarrassed", "determined"
    image_b64: str
    prompt: str

class GeneratedActionPoseView(BaseModel):
    label: str # e.g., "wobbly-riding", "crashing"
    beat_id: str
    image_b64: str
    prompt: str

class CharacterAssetPack(BaseModel):
    id: str    
    name: str
    base_seed: int
    style_tags: List[str]
    turnarounds: List[GeneratedImageView] = Field(default_factory=list)
    expressions: List[GeneratedExpressionView] = Field(default_factory=list)
    action_poses: List[GeneratedActionPoseView] = Field(default_factory=list)
    silhouette_mask_b64: Optional[str] = None
    palette: List[str]

class EnvironmentAngleView(BaseModel):
    label: str # e.g., "establish_LtoR", "OTS_sidewalk"
    image_b64: str
    prompt: str

class EnvironmentAssetPack(BaseModel):
    id: str
    name: str
    time_of_day: str
    base_seed: int
    angles: List[EnvironmentAngleView] = Field(default_factory=list)
    suggested_lenses_mm: List[int]

class PropOrthographicView(BaseModel):
    view: str # e.g., "side", "top"
    image_b64: str
    prompt: str

class PropAssetPack(BaseModel):
    id: str
    name: str
    orthos: List[PropOrthographicView] = Field(default_factory=list)

class FinalAssetOutput(BaseModel):
    characters: List[CharacterAssetPack] = Field(default_factory=list)
    environments: List[EnvironmentAssetPack] = Field(default_factory=list)
    props: List[PropAssetPack] = Field(default_factory=list)

# --- 3. State Definition for the Graph ---
class AssetGenerationState(TypedDict):
    full_project_json: Dict[str, Any]
    style_bible: Dict[str, Any]
    image_prompts: List[Dict[str, Any]]
    generated_assets: Dict[str, Any]
    error: str

# --- 4. Graph Nodes ---

def create_image_prompts(state: AssetGenerationState) -> Dict[str, Any]:
    """
    Systematically generates a list of all image prompts required for the project.
    """
    print("---CREATING ALL IMAGE PROMPTS---") 
    project = FullProjectInput(**state["full_project_json"])
    style = StyleBible(**state["style_bible"])
    prompts = []
    
    base_style_prompt = ", ".join(style.art_style_tags)

    # A. Character Prompts
    for char in project.characters:
        char_desc = f"{char['name']} ({char['age_range']}), {char['silhouette_notes']}. Wardrobe colors: {', '.join(char['wardrobe_palette'])}. {', '.join(char['physical_markers'])}"
        
        # Turnarounds
        for view in ["front view", "three-quarter view", "profile view"]:
            prompts.append({
                "asset_type": "character_turnaround", "char_id": char['id'], "view": view,
                "prompt": f"character sheet, {char_desc}, {view}, plain background, full body, {base_style_prompt}"
            })
        # Expressions
        for expr in char['expression_set']:
            prompts.append({
                "asset_type": "character_expression", "char_id": char['id'], "label": expr,
                "prompt": f"portrait of {char_desc}, expression: {expr}, {base_style_prompt}"
            })
        # Action Poses from Beats
        for scene in project.scenes:
            for beat in scene['beats']:
                for pose in beat['pose_tags']:
                    prompts.append({
                        "asset_type": "character_action_pose", "char_id": char['id'], "label": pose, "beat_id": beat['id'],
                        "prompt": f"{char_desc} in action pose: {pose}, dynamic lighting, {base_style_prompt}"
                    })

    # B. Environment Prompts
    unique_locations = {scene['slugline']['location']: scene for scene in project.scenes}.values()
    for scene in unique_locations:
        loc_id = f"loc_{scene['slugline']['location'].lower().replace(' ', '_')}"
        loc_desc = f"{scene['slugline']['int_ext']} {scene['slugline']['location']} during the {scene['slugline']['time_of_day']}. Ambience: {', '.join(scene['ambience'])}"
        for angle in ["establishing wide shot, left to right", "over-the-shoulder shot", "low angle shot"]:
            prompts.append({
                "asset_type": "environment_angle", "loc_id": loc_id, "name": scene['slugline']['location'], "time_of_day": scene['slugline']['time_of_day'], "label": angle,
                "prompt": f"{loc_desc}, {angle}, {base_style_prompt}"
            })

    # C. Prop Prompts
    all_props = {prop['id']: prop for scene in project.scenes for prop in scene['props']}.values()
    for prop in all_props:
        for view in ["side view", "front view"]:
             prompts.append({
                "asset_type": "prop_ortho", "prop_id": prop['id'], "name": prop['name'], "view": view,
                "prompt": f"isolated prop, {prop['name']} ({prop['state']}), {view}, product shot, plain background, {base_style_prompt}"
            })

    print(f"Generated {len(prompts)} prompts for image generation.")
    return {"image_prompts": prompts}


def generate_images_from_prompts(state: AssetGenerationState) -> Dict[str, Any]:
    """
    Calls an image generation model for each prompt.
    *** THIS IS A SIMULATION that returns placeholders ***
    """
    print("---GENERATING IMAGES (SIMULATION)---")
    prompts = state.get("image_prompts", [])
    generated_images = []

    # In a real implementation, you would initialize your model here:
    # image_model = ImageGenerationModel.from_pretrained("imagegeneration@006")

    for p in prompts:
        print(f"  Simulating generation for: {p['prompt'][:80]}...")
        # *** SIMULATION: Use a placeholder base64 string ***
        placeholder_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/wcAAwAB/epv2AAAAABJRU5ErkJggg=="
        
        # In a real implementation, you would make the API call:
        # response = image_model.generate_images(prompt=p['prompt'])
        # image_b64 = response.images[0]._image_bytes_b64
        
        # Store the result with its original prompt data
        result = p.copy()
        result["image_b64"] = placeholder_b64
        generated_images.append(result)
        
    return {"generated_assets": {"images": generated_images}}


def aggregate_asset_packs(state: AssetGenerationState) -> Dict[str, Any]:
    """
    Aggregates the generated images into the final structured asset packs.
    """
    print("---AGGREGATING ASSET PACKS---")
    project = FullProjectInput(**state["full_project_json"])
    style = StyleBible(**state["style_bible"])
    generated_images = state["generated_assets"]["images"]
    
    character_packs = {char['id']: CharacterAssetPack(id=char['id'], name=char['name'], base_seed=style.base_seed + i, style_tags=style.art_style_tags, palette=char['wardrobe_palette']) for i, char in enumerate(project.characters)}
    environment_packs = {}
    prop_packs = {prop['id']: PropAssetPack(id=prop['id'], name=prop['name']) for scene in project.scenes for prop in scene['props']}

    for image_data in generated_images:
        asset_type = image_data['asset_type']
        if asset_type == "character_turnaround":
            pack = character_packs.get(image_data['char_id'])
            if pack: pack.turnarounds.append(GeneratedImageView(**image_data))
        elif asset_type == "character_expression":
            pack = character_packs.get(image_data['char_id'])
            if pack: pack.expressions.append(GeneratedExpressionView(**image_data))
        elif asset_type == "character_action_pose":
            pack = character_packs.get(image_data['char_id'])
            if pack: pack.action_poses.append(GeneratedActionPoseView(**image_data))
        elif asset_type == "environment_angle":
            loc_id = image_data['loc_id']
            if loc_id not in environment_packs:
                environment_packs[loc_id] = EnvironmentAssetPack(id=loc_id, name=image_data['name'], time_of_day=image_data['time_of_day'], base_seed=style.base_seed + len(environment_packs), suggested_lenses_mm=style.lens_language_mm)
            environment_packs[loc_id].angles.append(EnvironmentAngleView(**image_data))
        elif asset_type == "prop_ortho":
            pack = prop_packs.get(image_data['prop_id'])
            if pack: pack.orthos.append(PropOrthographicView(**image_data))

    final_output = FinalAssetOutput(
        characters=list(character_packs.values()),
        environments=list(environment_packs.values()),
        props=list(prop_packs.values())
    )
    return {"generated_assets": final_output.dict()}

# --- 5. Build and Compile the Graph ---

workflow = StateGraph(AssetGenerationState)
workflow.add_node("create_image_prompts", create_image_prompts)
workflow.add_node("generate_images", generate_images_from_prompts)
workflow.add_node("aggregate_packs", aggregate_asset_packs)

workflow.set_entry_point("create_image_prompts")
workflow.add_edge("create_image_prompts", "generate_images")
workflow.add_edge("generate_images", "aggregate_packs")
workflow.add_edge("aggregate_packs", END)

asset_generator_agent = workflow.compile()
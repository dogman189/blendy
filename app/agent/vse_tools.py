"""VSE (Video Sequence Editor) tool definitions for Ollama function calling.

All VSE operation tool definitions for Ollama's function-calling API.
Each tool follows the schema: type, function.name, function.description, function.parameters.
"""

VSE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_video_strip",
            "description": "Add a video strip to the timeline",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Absolute path to video file"},
                    "channel": {"type": "integer", "description": "Channel number (1-128)"},
                    "frame_start": {"type": "integer", "description": "Start frame"},
                },
                "required": ["filepath", "channel", "frame_start"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_audio_strip",
            "description": "Add an audio strip to the timeline",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Absolute path to audio file"},
                    "channel": {"type": "integer", "description": "Channel number (1-128)"},
                    "frame_start": {"type": "integer", "description": "Start frame"},
                },
                "required": ["filepath", "channel", "frame_start"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_image_strip",
            "description": "Add an image strip with a specific duration",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Absolute path to image file"},
                    "channel": {"type": "integer", "description": "Channel number (1-128)"},
                    "frame_start": {"type": "integer", "description": "Start frame"},
                    "duration": {"type": "integer", "description": "Duration in frames"},
                },
                "required": ["filepath", "channel", "frame_start", "duration"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_text_strip",
            "description": "Add a text strip to the timeline",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text content to display"},
                    "channel": {"type": "integer", "description": "Channel number (1-128)"},
                    "frame_start": {"type": "integer", "description": "Start frame"},
                    "duration": {"type": "integer", "description": "Duration in frames"},
                    "font_size": {"type": "integer", "description": "Font size (default 48)"},
                },
                "required": ["text", "channel", "frame_start", "duration"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_crossfade",
            "description": "Add a crossfade transition between two strips on different channels",
            "parameters": {
                "type": "object",
                "properties": {
                    "channel": {"type": "integer", "description": "Channel for the effect strip"},
                    "frame_start": {"type": "integer", "description": "Start frame of the crossfade"},
                    "duration": {"type": "integer", "description": "Duration of crossfade in frames"},
                },
                "required": ["channel", "frame_start", "duration"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_wipe_transition",
            "description": "Add a wipe transition between two strips",
            "parameters": {
                "type": "object",
                "properties": {
                    "channel": {"type": "integer", "description": "Channel for the effect strip"},
                    "frame_start": {"type": "integer", "description": "Start frame"},
                    "duration": {"type": "integer", "description": "Duration in frames"},
                },
                "required": ["channel", "frame_start", "duration"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cut_strip",
            "description": "Cut a strip at a specific frame (soft or hard cut)",
            "parameters": {
                "type": "object",
                "properties": {
                    "strip_name": {"type": "string", "description": "Name of the strip to cut"},
                    "frame": {"type": "integer", "description": "Frame position to cut at"},
                    "cut_type": {
                        "type": "string",
                        "enum": ["SOFT", "HARD"],
                        "description": "SOFT (default) or HARD cut",
                    },
                },
                "required": ["strip_name", "frame"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_strip",
            "description": "Delete a strip by name",
            "parameters": {
                "type": "object",
                "properties": {
                    "strip_name": {"type": "string", "description": "Name of the strip to delete"},
                },
                "required": ["strip_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_strip_volume",
            "description": "Set volume level of an audio strip",
            "parameters": {
                "type": "object",
                "properties": {
                    "strip_name": {"type": "string", "description": "Name of the audio strip"},
                    "volume": {
                        "type": "number",
                        "description": "Volume level 0.0 (silent) to 1.0 (full)",
                    },
                },
                "required": ["strip_name", "volume"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_audio_fade",
            "description": "Add fade in/out to an audio strip using keyframes",
            "parameters": {
                "type": "object",
                "properties": {
                    "strip_name": {"type": "string", "description": "Name of the audio strip"},
                    "fade_in_frames": {
                        "type": "integer",
                        "description": "Fade in duration in frames (0 for none)",
                    },
                    "fade_out_frames": {
                        "type": "integer",
                        "description": "Fade out duration in frames (0 for none)",
                    },
                },
                "required": ["strip_name", "fade_in_frames", "fade_out_frames"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_speed",
            "description": "Change playback speed of a strip using a speed effect",
            "parameters": {
                "type": "object",
                "properties": {
                    "strip_name": {"type": "string", "description": "Name of the strip"},
                    "speed_factor": {
                        "type": "number",
                        "description": "Speed multiplier (e.g., 2.0 = 2x, 0.5 = half speed)",
                    },
                },
                "required": ["strip_name", "speed_factor"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_render_settings",
            "description": "Configure render output settings",
            "parameters": {
                "type": "object",
                "properties": {
                    "resolution_x": {
                        "type": "integer",
                        "description": "Width in pixels (e.g., 1920)",
                    },
                    "resolution_y": {
                        "type": "integer",
                        "description": "Height in pixels (e.g., 1080)",
                    },
                    "fps": {
                        "type": "integer",
                        "description": "Frames per second (e.g., 24, 30)",
                    },
                },
                "required": ["resolution_x", "resolution_y", "fps"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "render_video",
            "description": "Render the timeline to a video file",
            "parameters": {
                "type": "object",
                "properties": {
                    "output_path": {
                        "type": "string",
                        "description": "Absolute path for the output video file",
                    },
                },
                "required": ["output_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_project",
            "description": "Save the current Blender project to a .blend file",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Absolute path to save the .blend file",
                    },
                },
                "required": ["filepath"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_timeline_info",
            "description": "Get information about all strips on the current timeline",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
]

VSE_SYSTEM_PROMPT = """You are a Blender VSE (Video Sequence Editor) expert. You control Blender's video editor through Python.

You have access to VSE editing functions. When the user describes an editing task:

1. Call the appropriate functions to build the edit
2. Use proper frame calculations (assume 24fps unless specified)
3. Call functions in the correct order (add strips first, then effects)
4. For media files, use the absolute paths the user provides

Respond naturally to the user after executing each operation. Be concise about what you did.

IMPORTANT: Always call `save_project` after making changes so the project is preserved."""


def get_vse_tools():
    """Return the list of VSE tool definitions for Ollama."""
    return VSE_TOOLS


def get_system_prompt():
    """Return the VSE system prompt."""
    return VSE_SYSTEM_PROMPT

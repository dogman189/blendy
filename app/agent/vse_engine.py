"""Blender VSE Execution Engine.

Generates Blender Python scripts from tool calls and executes them
via headless Blender. Parses results from BLENDY_RESULT stdout markers.
"""

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


class VSEEngine:
    """Executes VSE operations by generating and running Blender Python scripts."""

    def __init__(self, blender_path: str, projects_dir: str):
        self.blender_path = blender_path
        self.projects_dir = Path(projects_dir)

    def execute_tool_calls(self, tool_calls: list, project_blend: Optional[str] = None) -> list:
        """Execute a list of Ollama tool calls in Blender headless mode.

        Returns list of dicts with tool_call_id and result for each call.
        """
        if not tool_calls:
            return []

        # Generate a single Blender Python script that executes all tool calls
        script = self._generate_script(tool_calls, project_blend)

        # Write script to temp file and execute (wrapped in try/finally for cleanup)
        script_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".py", delete=False, prefix="blendy_"
            ) as f:
                script_path = f.name
                f.write(script)

            # Build command
            cmd = [self.blender_path, "--background"]
            if project_blend and Path(project_blend).exists():
                cmd.append(project_blend)
            cmd.extend(["--python", script_path])

            # Run Blender
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
            )

            # Parse results from stdout (wrapped in BLENDY_RESULT: markers)
            results = self._parse_results(result.stdout, tool_calls)

            if result.returncode != 0:
                error_msg = result.stderr[:2000] if result.stderr else "Unknown error"
                if not results:
                    results = [{
                        "tool_call_id": tc.get("id", ""),
                        "result": json.dumps({"error": error_msg}),
                    } for tc in tool_calls]

            return results

        finally:
            if script_path and os.path.exists(script_path):
                os.unlink(script_path)

    def _generate_script(self, tool_calls: list, project_blend: Optional[str] = None) -> str:
        """Generate a Blender Python script that executes the tool calls."""
        lines = [
            '"""Blendy VSE execution script - auto-generated."""',
            "import bpy",
            "import json",
            "import os",
            "import sys",
            "",
        ]

        # Function defs MUST come before execution code (Python executes def at runtime)
        lines.extend(self._generate_function_defs())
        lines.extend([
            "",
            "results = []",
            "",
            "# Initialize sequence editor if needed",
            "scene = bpy.context.scene",
            "if not scene.sequence_editor:",
            "    scene.sequence_editor_create()",
            "sequences = scene.sequence_editor.sequences",
            "",
        ])

        for i, tc in enumerate(tool_calls):
            fn_name = tc["function"]["name"]
            args = json.loads(tc["function"]["arguments"])
            args_repr = repr(args)
            tool_id = tc.get("id", f"call_{i}")

            lines.append(f"# Tool call {i}: {fn_name}")
            lines.append(f"try:")
            lines.append(f"    result = _exec_{fn_name}(sequences, scene, {args_repr})")
            lines.append(f'    results.append({{"tool_call_id": "{tool_id}", "result": json.dumps(result)}})')
            lines.append(f"except Exception as e:")
            lines.append(f'    results.append({{"tool_call_id": "{tool_id}", "result": json.dumps({{"error": str(e)}})}})')
            lines.append("")

        # Save project if one was loaded
        if project_blend:
            lines.append(f'save_path = r"{project_blend}"')
            lines.append("bpy.ops.wm.save_as_mainfile(filepath=save_path)")

        # Output results
        lines.append('print("BLENDY_RESULT_START")')
        lines.append("print(json.dumps(results))")
        lines.append('print("BLENDY_RESULT_END")')

        # Generate the execution functions
        lines.extend(self._generate_function_defs())

        return "\n".join(lines)

    def _generate_function_defs(self) -> list:
        """Generate the _exec_* function definitions for each tool."""
        funcs = []

        funcs.append("""def _exec_add_video_strip(sequences, scene, args):
    strip = sequences.new_movie(
        name=args.get("name", os.path.basename(args["filepath"])),
        filepath=args["filepath"],
        channel=args["channel"],
        frame_start=args["frame_start"],
    )
    return {"name": strip.name, "frame_start": strip.frame_start, "frame_final_end": strip.frame_final_end}
""")

        funcs.append("""def _exec_add_audio_strip(sequences, scene, args):
    strip = sequences.new_sound(
        name=args.get("name", os.path.basename(args["filepath"])),
        filepath=args["filepath"],
        channel=args["channel"],
        frame_start=args["frame_start"],
    )
    return {"name": strip.name, "frame_start": strip.frame_start, "frame_final_end": strip.frame_final_end}
""")

        funcs.append("""def _exec_add_image_strip(sequences, scene, args):
    strip = sequences.new_image(
        name=args.get("name", os.path.basename(args["filepath"])),
        filepath=args["filepath"],
        channel=args["channel"],
        frame_start=args["frame_start"],
    )
    strip.frame_final_duration = args.get("duration", 24)
    return {"name": strip.name, "frame_start": strip.frame_start, "duration": strip.frame_final_duration}
""")

        funcs.append("""def _exec_add_text_strip(sequences, scene, args):
    bpy.ops.sequencer.effect_strip_add(
        type='TEXT',
        channel=args["channel"],
        frame_start=args["frame_start"],
        frame_end=args["frame_start"] + args["duration"],
    )
    text_strip = sequences[-1]
    text_strip.text = args["text"]
    if "font_size" in args:
        text_strip.font_size = args["font_size"]
    return {"name": text_strip.name, "text": text_strip.text}
""")

        funcs.append("""def _exec_add_crossfade(sequences, scene, args):
    bpy.ops.sequencer.effect_strip_add(
        type='CROSS',
        channel=args["channel"],
        frame_start=args["frame_start"],
        frame_end=args["frame_start"] + args["duration"],
    )
    return {"name": sequences[-1].name, "type": "CROSS", "duration": args["duration"]}
""")

        funcs.append("""def _exec_add_wipe_transition(sequences, scene, args):
    bpy.ops.sequencer.effect_strip_add(
        type='WIPE',
        channel=args["channel"],
        frame_start=args["frame_start"],
        frame_end=args["frame_start"] + args["duration"],
    )
    return {"name": sequences[-1].name, "type": "WIPE", "duration": args["duration"]}
""")

        funcs.append("""def _exec_cut_strip(sequences, scene, args):
    strip = sequences.get(args["strip_name"])
    if not strip:
        raise ValueError(f"Strip '{args['strip_name']}' not found")
    scene.frame_current = args["frame"]
    bpy.ops.sequencer.select_all(action='DESELECT')
    strip.select = True
    bpy.ops.sequencer.cut(frame=args["frame"], type=args.get("cut_type", "SOFT"), side="BOTH")
    return {"strip": args["strip_name"], "cut_at_frame": args["frame"]}
""")

        funcs.append("""def _exec_delete_strip(sequences, scene, args):
    strip = sequences.get(args["strip_name"])
    if not strip:
        raise ValueError(f"Strip '{args['strip_name']}' not found")
    sequences.remove(strip)
    return {"deleted": args["strip_name"]}
""")

        funcs.append("""def _exec_set_strip_volume(sequences, scene, args):
    strip = sequences.get(args["strip_name"])
    if not strip:
        raise ValueError(f"Strip '{args['strip_name']}' not found")
    strip.volume = args["volume"]
    return {"strip": args["strip_name"], "volume": args["volume"]}
""")

        funcs.append("""def _exec_add_audio_fade(sequences, scene, args):
    strip = sequences.get(args["strip_name"])
    if not strip:
        raise ValueError(f"Strip '{args['strip_name']}' not found")
    if args["fade_in_frames"] > 0:
        strip.volume = 0.0
        strip.keyframe_insert(data_path="volume", frame=strip.frame_final_start)
        strip.volume = 1.0
        strip.keyframe_insert(data_path="volume", frame=strip.frame_final_start + args["fade_in_frames"])
    if args["fade_out_frames"] > 0:
        strip.volume = 1.0
        strip.keyframe_insert(data_path="volume", frame=strip.frame_final_end - args["fade_out_frames"])
        strip.volume = 0.0
        strip.keyframe_insert(data_path="volume", frame=strip.frame_final_end)
    return {"strip": args["strip_name"], "fade_in": args["fade_in_frames"], "fade_out": args["fade_out_frames"]}
""")

        funcs.append("""def _exec_set_speed(sequences, scene, args):
    strip = sequences.get(args["strip_name"])
    if not strip:
        raise ValueError(f"Strip '{args['strip_name']}' not found")
    bpy.ops.sequencer.select_all(action='DESELECT')
    strip.select = True
    bpy.ops.sequencer.effect_strip_add(type='SPEED', channel=strip.channel + 1, frame_start=strip.frame_final_start, frame_end=strip.frame_final_end)
    speed_strip = sequences[-1]
    speed_strip.speed_factor = args["speed_factor"]
    return {"strip": args["strip_name"], "speed_factor": args["speed_factor"]}
""")

        funcs.append("""def _exec_set_render_settings(sequences, scene, args):
    scene.render.resolution_x = args["resolution_x"]
    scene.render.resolution_y = args["resolution_y"]
    scene.render.fps = args["fps"]
    return {"resolution": f"{args['resolution_x']}x{args['resolution_y']}", "fps": args["fps"]}
""")

        funcs.append("""def _exec_render_video(sequences, scene, args):
    scene.render.filepath = args["output_path"]
    bpy.ops.render.render(animation=True)
    return {"rendered_to": args["output_path"]}
""")

        funcs.append("""def _exec_save_project(sequences, scene, args):
    bpy.ops.wm.save_as_mainfile(filepath=args["filepath"])
    return {"saved_to": args["filepath"]}
""")

        funcs.append("""def _exec_get_timeline_info(sequences, scene, args):
    strips_info = []
    for s in sequences:
        strips_info.append({
            "name": s.name,
            "type": s.type,
            "channel": s.channel,
            "frame_start": s.frame_final_start,
            "frame_end": s.frame_final_end,
            "duration": s.frame_final_duration,
        })
    return {"strips": strips_info, "frame_start": scene.frame_start, "frame_end": scene.frame_end, "fps": scene.render.fps}
""")

        return funcs

    def _parse_results(self, stdout: str, tool_calls: list) -> list:
        """Parse BLENDY_RESULT markers from Blender stdout."""
        match = re.search(
            r"BLENDY_RESULT_START\n(.+?)\nBLENDY_RESULT_END", stdout, re.DOTALL
        )
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        # Fallback: return empty results with raw stdout
        return [{
            "tool_call_id": tc.get("id", ""),
            "result": json.dumps({"raw_output": stdout[:2000]}),
        } for tc in tool_calls]

import os
import re

# Directory containing tools
tools_dir = "/Users/omarbadran/Desktop/transcribe_cli/tools"

# Tool configurations to update
# Key: filename, Value: (InputModelName, FunctionName)
tools_to_update = {
    "podcast_rss.py": ("FindPodcastInput", "transcribe_find_podcast_rss"),
    "podcast_parse.py": ("ParseRSSInput", "transcribe_parse_rss_feed"),
    "podcast_transcribe.py": ("TranscribePodcastInput", "transcribe_podcast_episode"),
    "spotify_search.py": ("SpotifySearchInput", "transcribe_search_guest_spotify")
}

for filename, (model_name, func_name) in tools_to_update.items():
    file_path = os.path.join(tools_dir, filename)
    print(f"Processing {file_path}...")
    
    with open(file_path, "r") as f:
        content = f.read()

    # 1. Update function signature
    # Pattern to match: async def func_name(arg1, arg2, ... ctx: Context = None) -> str:
    # We want to replace everything between func_name( and ) -> str: with params: ModelName, ctx: Context = None
    
    # We'll use a regex that matches the function definition start and captures arguments until the closing parenthesis
    pattern_def = rf"async def {func_name}\s*\((.*?)\)\s*->\s*str:"
    
    match = re.search(pattern_def, content, re.DOTALL)
    if not match:
        print(f"  Could not find function definition for {func_name}")
        continue
        
    original_args_block = match.group(1)
    
    # Parse original arguments to extract names so we can unpack them from params
    # Simple parsing: split by comma, ignore types and defaults, get var name
    # Example: podcast_name: str, response_format: ResponseFormat = ...
    
    # We need to reconstruct the unpacking logic.
    # e.g. podcast_name = params.podcast_name
    
    # Cleaning up args to get names
    # Remove newlines and extra spaces
    cleaned_args = original_args_block.replace("\n", "").strip()
    
    # Split by comma, but be careful of commas in defaults (though defaults are usually simple here)
    # Actually, simpler approach: scan for argument names at the start of arg definition
    
    unpacked_vars = []
    
    # Regex to find argument names: start of string or after comma, capture name before colon or equals
    # e.g. "podcast_name: str" -> "podcast_name"
    # "ctx: Context = None" -> "ctx" (we exclude ctx)
    
    arg_matches = re.finditer(r"(?:^|,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*[:=]", cleaned_args)
    
    for m in arg_matches:
        arg_name = m.group(1)
        if arg_name == "ctx":
            continue
        unpacked_vars.append(arg_name)
    
    print(f"  Found args to unpack: {unpacked_vars}")
    
    # Construct new function definition
    new_def = f"async def {func_name}(\n    params: {model_name},\n    ctx: Context = None\n) -> str:"
    
    # Construct unpacking code
    unpacking_code = ""
    for var in unpacked_vars:
        unpacking_code += f"    {var} = params.{var}\n"
    
    # Replace the function definition
    # We replace the match with new_def + newline + unpacking_code
    # Note: we need to handle indentation for unpacking code (already added 4 spaces above)
    
    new_content = content.replace(match.group(0), new_def + "\n" + unpacking_code)
    
    with open(file_path, "w") as f:
        f.write(new_content)
    
    print(f"  Updated {filename}")

print("Done.")

"""
system_ops.py — JANU AI System Control
Handles opening applications, files, and websites.
"""

import os
import subprocess
import webbrowser

APP_MAP = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "paint": "mspaint.exe",
    "cmd": "cmd.exe",
    "command prompt": "cmd.exe",
    "file manager": "explorer.exe",
    "this pc": "explorer.exe",
    "my computer": "explorer.exe",
    "chrome": "chrome.exe",
    "browser": "chrome.exe",
    "vlc": "vlc.exe",
    "video player": "vlc.exe",
    "video": "vlc.exe",
    "word": "winword.exe",
    "excel": "excel.exe",
    "powerpoint": "powerpnt.exe",
    "control panel": "control.exe",
    "task manager": "taskmgr.exe",
    "settings": "ms-settings:",
}

def open_app(app_name: str) -> str:
    """
    Attempts to open an application or file.
    """
    name = app_name.lower().strip()
    
    # 1. Known shortcuts
    if name in APP_MAP:
        target = APP_MAP[name]
        try:
            # ms-settings and others might need os.startfile or shell=True
            if ":" in target and not target[1:2] == ":": # URI scheme like ms-settings:
                os.startfile(target)
            else:
                subprocess.Popen(target, shell=True)
            return f"Opening {name}..."
        except Exception as e:
            print(f"[System] Error opening mapped app {name}: {e}")

    # 2. Websites
    if "google" in name or "youtube" in name or "facebook" in name or "instagram" in name:
        url = name if name.startswith("http") else f"https://www.{name}.com"
        if "google" in name: url = "https://www.google.com"
        if "youtube" in name: url = "https://www.youtube.com"
        webbrowser.open(url)
        return f"Opening {name} in browser..."

    # 3. Generic OS start (files, folders, registered apps)
    try:
        os.startfile(name)
        return f"Opening {name}..."
    except FileNotFoundError:
        return f"Sorry, '{name}' enga iruku nu theriyala (File not found)."
    except OSError:
        # Try running as command
        try:
            subprocess.Popen(name, shell=True)
            return f"Running command {name}..."
        except Exception:
            return f"Sorry, '{name}' open panna mudiyala."
    except Exception as e:
        return f"Error: {e}"


def find_file(name: str) -> str:
    """Search for a file/folder in user directories and open explorer."""
    if not name:
        return "Enna file thedanum nu sollunga!"
    
    # Common user directories to search
    user_profile = os.path.expanduser("~")
    search_dirs = [
        os.path.join(user_profile, "Desktop"),
        os.path.join(user_profile, "Documents"),
        os.path.join(user_profile, "Downloads"),
        os.path.join(user_profile, "Pictures"),
        os.path.join(user_profile, "Videos"),
        os.path.join(user_profile, "Music"),
        "D:\\",  # Also search D drive root/subfolders
    ]

    name_lower = name.lower()
    print(f"[System] Searching for '{name}'...")

    for directory in search_dirs:
        if not os.path.exists(directory):
            continue
            
        # Walk through directories
        for root, dirs, files in os.walk(directory):
            # Check folders and files
            for item in dirs + files:
                if name_lower in item.lower():
                    path = os.path.join(root, item)
                    # Open explorer with the file selected
                    subprocess.Popen(f'explorer /select,"{path}"')
                    return f"Found: {item}"
            
    return f"Sorry, '{name}' file/folder ennoda list-la kidaikala."
import os
import zipfile
import shutil

def create_release_zip(zip_name, is_mac=False):
    print(f"Building {zip_name}...")
    files_to_add = [
        "requirements.txt",
        "api_key.txt",
        "main.py",
        "app_streamlit.py",
        "chat_gpt4o.py",
        "chat_llama.py",
    ]
    
    if is_mac:
        files_to_add.append("Start_Game.command")
    else:
        files_to_add.append("Start_Game.bat")

    folders_to_add = ["data", "db"]

    with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zf:
        # 1. Add flat files
        for file in files_to_add:
            if os.path.exists(file):
                if is_mac and file == "Start_Game.command":
                    # Fix permissions for Mac executable natively without needing a Mac
                    with open(file, 'rb') as f:
                        data = f.read()
                    info = zipfile.ZipInfo(file)
                    # Set permissions to 0o100755 (Regular File + rwxr-xr-x)
                    info.external_attr = 0o100755 << 16
                    zf.writestr(info, data)
                    print(f"  Added {file} (with +x execution permissions)")
                else:
                    zf.write(file)
                    print(f"  Added {file}")
            else:
                print(f"  [WARNING]: {file} not found, skipping.")
        
        # 2. Add folders (data and db)
        for folder in folders_to_add:
            if os.path.exists(folder):
                for root, _, files in os.walk(folder):
                    # Skip hidden/system files or __pycache__ inside folders
                    if "__pycache__" in root or ".DS_Store" in root:
                        continue
                        
                    for file in files:
                        if file == ".DS_Store":
                            continue
                        file_path = os.path.join(root, file)
                        # Add to zip preserving folder structure
                        zf.write(file_path, arcname=file_path)
                print(f"  Added folder: {folder}/")
            else:
                print(f"  [WARNING]: Folder {folder}/ not found, skipping.")

    print(f"Successfully generated {zip_name}\n")

if __name__ == "__main__":
    print("========================================================")
    print("       AI Dungeon Master - Distribution Builder")
    print("========================================================")
    
    # 1. Prepare build directory
    build_dir = "build"
    if not os.path.exists(build_dir):
        os.makedirs(build_dir)
    else:
        print(f"Cleaning old zips in '{build_dir}' directory...")
        for f in os.listdir(build_dir):
            if f.endswith(".zip"):
                try:
                    os.remove(os.path.join(build_dir, f))
                except Exception as e:
                    print(f"  [WARNING] Could not delete {f}: {e}")

    # 2. Check if db folder exists, warn if not
    if not os.path.exists("db"):
        print("[WARNING]: The 'db' folder is missing.")
        print("           It is highly recommended to run main.py once so the vector database")
        print("           is generated and packaged. Otherwise testers will have to wait for it.")
        print("           Continuing build anyway...\n")
        
    # 3. Build the Windows release
    create_release_zip(os.path.join(build_dir, "AI_DM_Release_Windows.zip"), is_mac=False)
    
    # 4. Build the Mac release
    create_release_zip(os.path.join(build_dir, "AI_DM_Release_Mac.zip"), is_mac=True)
    
    print(f"Done! The .zip files have been saved to the '{build_dir}' folder.")

import os
import zipfile
from dotenv import load_dotenv

def main():
    os.makedirs(".zenith_state", exist_ok=True)
    load_dotenv()
    
    if os.path.exists("demo_app"):
        with zipfile.ZipFile("demo_app.zip", "w") as zf:
            for root, dirs, files in os.walk("demo_app"):
                for file in files:
                    full_path = os.path.join(root, file)
                    arcname = os.path.relpath(full_path, start=".")
                    zf.write(full_path, arcname)
                    
    missing = []
    if not os.environ.get("OPENAI_API_KEY"):
        missing.append("OPENAI_API_KEY")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        missing.append("ANTHROPIC_API_KEY")
        
    if missing:
        print(f"MISSING: {', '.join(missing)}")
    else:
        print("GO")

if __name__ == "__main__":
    main()

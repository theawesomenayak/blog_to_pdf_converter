import requests
from pathlib import Path

def download_fonts():
    # Save fonts relative to this file (inside package)
    font_dir = Path(__file__).parent / "fonts"
    font_dir.mkdir(exist_ok=True)
    
    fonts = {
        "NotoSansDevanagari-Regular.ttf": "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Regular.ttf",
        "NotoSans-Regular.ttf": "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSans/NotoSans-Regular.ttf"
    }
    
    for filename, url in fonts.items():
        output_path = font_dir / filename
        if output_path.exists():
            print(f"✓ {filename} already exists")
            continue
            
        print(f"Downloading {filename}...")
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            with open(output_path, 'wb') as f:
                f.write(response.content)
            print(f"✓ {filename} downloaded")
        except Exception as e:
            print(f"✗ Failed to download {filename}: {e}")

if __name__ == "__main__":
    download_fonts()

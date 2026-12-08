import csv
import json
import os
from pathlib import Path
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import ServerError
from PIL import Image

load_dotenv()
client = genai.Client()

MODEL_NAME = "gemini-3.5-flash-lite"
POSTERS_DIR = Path.home() / "Desktop" / "Art" / "Displate" / "Displate_Finish"
OUTPUT_CSV = Path("displate_seo.csv")
OUTPUT_TXT = Path("displate_seo_readable.txt")

SYSTEM_PROMPT = """
You are an SEO specialist for Displate metal posters.
Analyze the actual poster image and use the filename only as a secondary hint.
The collection focuses mainly on dark Japanese art, neo-traditional illustration,
samurai/ronin, oni/skull masks, katanas, koi fish, white tigers, dragons,
ink/ukiyo-e elements, and cyberpunk/neon accents, though individual prints may depict
other themes. Always describe what is actually visible.

Return ONLY valid JSON with keys:
- "title": catchy poster title in English (up to 60 chars, no quotes)
- "description": concise description in English (1-2 sentences, visual details and mood)
- "tags": list of 10-15 relevant lowercase English search tags (no #, no copyrighted brand names)
""".strip()


def format_readable_line(row: dict) -> str:
  name_without_ext = Path(row["file"]).stem
  return (
      f"{name_without_ext}, назва:({row['title']}), "
      f"опис:({row['description']}), теги:({row['tags']}), статус:({row['status']})"
  )


def load_existing_ok_rows(csv_path: Path) -> dict[str, dict]:
  ok_rows = {}
  if not csv_path.exists():
    return ok_rows

  with csv_path.open("r", newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    for r in reader:
      file_name = (r.get("file") or "").strip()
      status = (r.get("status") or "").strip()
      if file_name and status == "OK":
        ok_rows[file_name] = {
            "file": file_name,
            "title": (r.get("title") or "").strip(),
            "description": (r.get("description") or "").strip(),
            "tags": (r.get("tags") or "").strip(),
            "status": "OK",
        }
  return ok_rows


def generate_metadata(image_path: Path, retries: int = 3) -> dict:
  prompt = (
      f"Generate Displate SEO metadata for this poster "
      f"(filename hint: {image_path.stem})."
  )

  for attempt in range(1, retries + 1):
    try:
      with Image.open(image_path) as img:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[img, prompt],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                temperature=0.4,
            ),
        )
      return json.loads(response.text)
    except ServerError as e:
      if attempt == retries:
        raise
      wait_sec = attempt * 3
      print(
          f"[RETRY {attempt}/{retries}] {image_path.name}: {e.code}, пауза"
          f" {wait_sec}с..."
      )
      time.sleep(wait_sec)


def main() -> None:
  if not os.getenv("GEMINI_API_KEY"):
    print("Помилка: не знайдено GEMINI_API_KEY у .env")
    return

  if not POSTERS_DIR.exists():
    print(f"Папку не знайдено: {POSTERS_DIR}")
    return

  images = sorted([
      p
      for p in POSTERS_DIR.iterdir()
      if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
  ])

  if not images:
    print(f"У папці '{POSTERS_DIR}' немає зображень.")
    return

  existing_ok = load_existing_ok_rows(OUTPUT_CSV)
  rows = []
  readable_lines = []

  for img_path in images:
    if img_path.name in existing_ok:
      row = existing_ok[img_path.name]
      rows.append(row)
      line = format_readable_line(row)
      readable_lines.append(line)
      print(line)
      continue

    try:
      data = generate_metadata(img_path)
      raw_tags = data.get("tags", [])
      if isinstance(raw_tags, list):
        tags_str = ", ".join(
            str(t).strip().lstrip("#") for t in raw_tags if str(t).strip()
        )
      else:
        tags_str = str(raw_tags).strip()

      row = {
          "file": img_path.name,
          "title": str(data.get("title", "")).strip(),
          "description": str(data.get("description", "")).strip(),
          "tags": tags_str,
          "status": "OK",
      }
    except Exception as e:
      row = {
          "file": img_path.name,
          "title": "",
          "description": "",
          "tags": "",
          "status": f"ERROR: {e}",
      }

    rows.append(row)
    line = format_readable_line(row)
    readable_lines.append(line)
    print(line)

  with OUTPUT_CSV.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(
        f, fieldnames=["file", "title", "description", "tags", "status"]
    )
    writer.writeheader()
    writer.writerows(rows)

  OUTPUT_TXT.write_text("\n".join(readable_lines) + "\n", encoding="utf-8")
  print(f"\nЗбережено: {OUTPUT_CSV.resolve()} та {OUTPUT_TXT.resolve()}")


if __name__ == "__main__":
  main()
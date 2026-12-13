import argparse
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

DEFAULT_POSTERS_DIR = Path.home() / "Desktop" / "Displate" / "posters"
DEFAULT_OUTPUT_CSV = Path("displate_seo.csv")
DEFAULT_OUTPUT_TXT = Path("displate_seo_readable.txt")
MODEL_NAME = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = """
You are an SEO specialist for metal posters.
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


def resolve_path(
    cli_value: str | None, env_var: str, default_path: Path
) -> Path:
  if cli_value:
    return Path(cli_value).expanduser()
  env_value = os.getenv(env_var)
  if env_value:
    return Path(env_value).expanduser()
  return default_path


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


def generate_metadata(
    client: genai.Client, image_path: Path, retries: int = 3
) -> dict:
  prompt = (
      f"Generate SEO metadata for this poster "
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


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser(
      description="Генерація SEO-метаданих для зображень через Gemini API."
  )
  parser.add_argument(
      "--dir",
      dest="posters_dir",
      default=None,
      help="Шлях до папки з постерами (або змінна середовища POSTERS_DIR)",
  )
  parser.add_argument(
      "--csv",
      dest="output_csv",
      default=None,
      help="Шлях до вихідного CSV-файлу (або змінна середовища SEO_OUTPUT_CSV)",
  )
  parser.add_argument(
      "--txt",
      dest="output_txt",
      default=None,
      help="Шлях до вихідного TXT-файлу (або змінна середовища SEO_OUTPUT_TXT)",
  )
  return parser.parse_args()


def main() -> None:
  if not os.getenv("GEMINI_API_KEY"):
    print("Помилка: не знайдено GEMINI_API_KEY у .env або змінних середовища")
    return

  args = parse_args()
  posters_dir = resolve_path(
      args.posters_dir, "POSTERS_DIR", DEFAULT_POSTERS_DIR
  )
  output_csv = resolve_path(
      args.output_csv, "SEO_OUTPUT_CSV", DEFAULT_OUTPUT_CSV
  )
  output_txt = resolve_path(
      args.output_txt, "SEO_OUTPUT_TXT", DEFAULT_OUTPUT_TXT
  )

  if not posters_dir.exists():
    print(f"Папку не знайдено: {posters_dir}")
    return

  images = sorted([
      p
      for p in posters_dir.iterdir()
      if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
  ])

  if not images:
    print(f"У папці '{posters_dir}' немає зображень.")
    return

  client = genai.Client()
  existing_ok = load_existing_ok_rows(output_csv)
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
      data = generate_metadata(client, img_path)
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

  output_csv.parent.mkdir(parents=True, exist_ok=True)
  output_txt.parent.mkdir(parents=True, exist_ok=True)

  with output_csv.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(
        f, fieldnames=["file", "title", "description", "tags", "status"]
    )
    writer.writeheader()
    writer.writerows(rows)

  output_txt.write_text("\n".join(readable_lines) + "\n", encoding="utf-8")
  print(f"\nЗбережено: {output_csv.resolve()} та {output_txt.resolve()}")


if __name__ == "__main__":
  main()
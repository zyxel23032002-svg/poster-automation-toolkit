import argparse
import os
from pathlib import Path
from PIL import Image

DEFAULT_POSTERS_DIR = Path.home() / "Desktop" / "Displate" / "posters"
MAX_FILE_SIZE_MB = 30.0


def get_posters_dir(cli_path: str | None) -> Path:
  if cli_path:
    return Path(cli_path).expanduser()
  env_path = os.getenv("POSTERS_DIR")
  if env_path:
    return Path(env_path).expanduser()
  return DEFAULT_POSTERS_DIR


def convert_file(file_path: Path, delete_original: bool = False) -> None:
  if file_path.suffix.lower() == ".jpg":
    print(f"[ПРОПУЩЕНО] {file_path.name} — вже у форматі JPG")
    return

  jpg_path = file_path.with_suffix(".jpg")

  try:
    with Image.open(file_path) as img:
      if img.mode != "RGB":
        img = img.convert("RGB")

      quality = 95
      while quality >= 75:
        img.save(
            jpg_path,
            format="JPEG",
            quality=quality,
            subsampling=0,
            optimize=True,
        )
        size_mb = jpg_path.stat().st_size / (1024 * 1024)
        if size_mb <= MAX_FILE_SIZE_MB:
          break
        quality -= 3

    size_mb = jpg_path.stat().st_size / (1024 * 1024)
    print(
        f"[ОК] {file_path.name} -> {jpg_path.name} | {size_mb:.2f} МБ"
        f" (quality={quality})"
    )

    if delete_original and jpg_path.exists():
      file_path.unlink()
      print(f"    -> видалено оригінал {file_path.name}")

  except Exception as e:
    print(f"[ПОМИЛКА] {file_path.name}: {e}")


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser(
      description="Конвертація зображень у JPG з контролем максимального розміру."
  )
  parser.add_argument(
      "--dir",
      dest="posters_dir",
      default=None,
      help="Шлях до папки з файлами (або змінна середовища POSTERS_DIR)",
  )
  parser.add_argument(
      "--delete-originals",
      action="store_true",
      help="Видаляти вихідні файли після успішної конвертації у JPG",
  )
  return parser.parse_args()


def main() -> None:
  args = parse_args()
  posters_dir = get_posters_dir(args.posters_dir)

  if not posters_dir.exists():
    print(f"Папку не знайдено: {posters_dir}")
    return

  extensions = {".png", ".webp", ".jpeg"}
  files = [
      p
      for p in posters_dir.iterdir()
      if p.is_file() and p.suffix.lower() in extensions
  ]

  if not files:
    print(f"У папці '{posters_dir}' немає файлів для конвертації у JPG.")
    return

  for file_path in sorted(files):
    convert_file(file_path, delete_original=args.delete_originals)


if __name__ == "__main__":
  main()
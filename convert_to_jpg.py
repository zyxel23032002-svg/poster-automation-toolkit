from pathlib import Path
from PIL import Image

POSTERS_DIR = (
    Path.home() / "Desktop" / "Art" / "Displate" / "Displate_Finish"
)
MAX_FILE_SIZE_MB = 30.0


def convert_file(file_path: Path, delete_original: bool = True) -> None:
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


def main() -> None:
  if not POSTERS_DIR.exists():
    print(f"Папку не знайдено: {POSTERS_DIR}")
    return

  extensions = {".png", ".webp", ".jpeg"}
  files = [
      p
      for p in POSTERS_DIR.iterdir()
      if p.is_file() and p.suffix.lower() in extensions
  ]

  if not files:
    print(f"У папці '{POSTERS_DIR}' немає файлів для конвертації у JPG.")
    return

  for file_path in sorted(files):
    convert_file(file_path, delete_original=True)


if __name__ == "__main__":
  main()
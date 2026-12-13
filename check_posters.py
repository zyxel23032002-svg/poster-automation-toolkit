import argparse
import os
from pathlib import Path
from PIL import Image

DEFAULT_POSTERS_DIR = Path.home() / "Desktop" / "Displate" / "posters"

MIN_WIDTH = 4060
MIN_HEIGHT = 2900
MAX_FILE_SIZE_MB = 30.0
TARGET_RATIO = 4060 / 2900  # ~1.40
RATIO_TOLERANCE = 0.08  # допустиме відхилення співвідношення сторін


def get_posters_dir(cli_path: str | None) -> Path:
  if cli_path:
    return Path(cli_path).expanduser()
  env_path = os.getenv("POSTERS_DIR")
  if env_path:
    return Path(env_path).expanduser()
  return DEFAULT_POSTERS_DIR


def check_image(file_path: Path) -> None:
  size_mb = file_path.stat().st_size / (1024 * 1024)

  try:
    with Image.open(file_path) as img:
      width, height = img.size
      mode = img.mode
      img_format = img.format
  except Exception as e:
    print(f"[ПОМИЛКА ЧИТАННЯ] {file_path.name}: {e}")
    return

  issues = []

  if mode != "RGB":
    issues.append(f"режим кольору {mode} (потрібен RGB)")

  if size_mb > MAX_FILE_SIZE_MB:
    issues.append(f"вага {size_mb:.2f} МБ перевищує {MAX_FILE_SIZE_MB} МБ")

  is_landscape = width >= height
  if is_landscape:
    if width < MIN_WIDTH or height < MIN_HEIGHT:
      issues.append(
          f"розмір {width}x{height} менший за {MIN_WIDTH}x{MIN_HEIGHT}"
      )
    ratio = width / height
    if abs(ratio - TARGET_RATIO) > RATIO_TOLERANCE:
      issues.append(
          f"співвідношення {ratio:.2f}:1 відрізняється від ~{TARGET_RATIO:.2f}:1"
      )
  else:
    if max(width, height) < MIN_WIDTH:
      issues.append(
          f"вертикальний розмір {width}x{height} може бути замалим для"
          " якісного друку"
      )

  status = "OK" if not issues else "УВАГА"
  print(
      f"[{status}] {file_path.name} | {img_format} | {width}x{height} px |"
      f" {size_mb:.2f} МБ | {mode}"
  )
  for issue in issues:
    print(f"    -> {issue}")


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser(
      description="Перевірка зображень на технічні вимоги для друку."
  )
  parser.add_argument(
      "--dir",
      dest="posters_dir",
      default=None,
      help="Шлях до папки з постерами (або змінна середовища POSTERS_DIR)",
  )
  return parser.parse_args()


def main() -> None:
  args = parse_args()
  posters_dir = get_posters_dir(args.posters_dir)

  if not posters_dir.exists():
    posters_dir.mkdir(parents=True, exist_ok=True)
    print(
        f"Створено папку '{posters_dir}'. Покладіть туди файли (.jpg, .png,"
        " .webp) і запустіть скрипт ще раз."
    )
    return

  extensions = {".jpg", ".jpeg", ".png", ".webp"}
  files = [
      p
      for p in posters_dir.iterdir()
      if p.is_file() and p.suffix.lower() in extensions
  ]

  if not files:
    print(f"У папці '{posters_dir}' поки немає зображень.")
    return

  for file_path in sorted(files):
    check_image(file_path)


if __name__ == "__main__":
  main()
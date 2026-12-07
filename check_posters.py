from pathlib import Path
from PIL import Image

# Вкажи шлях до папки з твоїми роботами
POSTERS_DIR = (
    Path.home() / "Desktop" / "Art" / "Displate" / "Displate_Finish"
)

MIN_WIDTH = 4060
MIN_HEIGHT = 2900
MAX_FILE_SIZE_MB = 30.0
TARGET_RATIO = 4060 / 2900  # ~1.40
RATIO_TOLERANCE = 0.08  # допустиме відхилення співвідношення сторін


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

  # Перевірка для горизонтальних робіт та загальна оцінка розміру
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
    # Для вертикальних робіт перевіряємо хоча б достатню висоту/ширину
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


def main() -> None:
  if not POSTERS_DIR.exists():
    POSTERS_DIR.mkdir(parents=True)
    print(
        f"Створено папку '{POSTERS_DIR}'. Покинь туди файли (.jpg, .png,"
        " .webp) і запусти скрипт ще раз."
    )
    return

  extensions = {".jpg", ".jpeg", ".png", ".webp"}
  files = [
      p for p in POSTERS_DIR.iterdir() if p.is_file() and p.suffix.lower() in extensions
  ]

  if not files:
    print(f"У папці '{POSTERS_DIR}' поки немає зображень.")
    return

  for file_path in sorted(files):
    check_image(file_path)


if __name__ == "__main__":
  main()
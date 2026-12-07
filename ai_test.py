
from dotenv import load_dotenv
from google import genai

load_dotenv()  # Зчитує GEMINI_API_KEY з файлу .env
client = genai.Client()  # Автоматично підхоплює ключ

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Придумай 3 короткі ідеї для принтів на футболки в мінімалістичному стилі."
)

print(response.text)
# chat_ai.py
import os
from openai import OpenAI
from dotenv import load_dotenv

# Cargar variables del archivo .env
load_dotenv()

# Inicializar cliente
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def responder_mensaje(mensaje_usuario: str) -> str:
    """
    Envía el mensaje del usuario a ChatGPT y devuelve la respuesta.
    """
    respuesta = client.chat.completions.create(
        model="gpt-4o-mini",  # puedes usar "gpt-3.5-turbo" si prefieres
        messages=[
            {"role": "system", "content": "Eres un asistente amable que responde en español."},
            {"role": "user", "content": mensaje_usuario}
        ]
    )
    return respuesta.choices[0].message.content

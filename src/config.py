import os

MAX_CARACTERES = 300
MODELOS = tuple(
    modelo.strip()
    for modelo in os.environ.get(
        "GEMINI_MODELOS", "gemini-3.5-flash-lite,gemini-3.8-flash"
    ).split(",")
    if modelo.strip()
)
TEMPO_LIMITE_MS = 12000
POR_MINUTO = int(os.environ.get("LIMITE_POR_MINUTO", 20))
POR_DIA = int(os.environ.get("LIMITE_POR_DIA", 100))
GLOBAL_POR_DIA = int(os.environ.get("LIMITE_GLOBAL_POR_DIA", 800))

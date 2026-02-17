from openai import OpenAI
from django.conf import settings

client = OpenAI(api_key=settings.OPENAI_API_KEY)


def generar_resumen_ia(contexto):
    """
    Genera recomendaciones accionables usando OpenAI
    """

    prompt = f"""
Eres un asistente experto en ventas, inventarios y finanzas para pequeños negocios.

Analiza los siguientes datos y genera recomendaciones CLARAS, CORTAS y ACCIONABLES.
No expliques teoría. Usa emojis moderados.

DATOS:
{contexto}

RESPONDE EN ESPAÑOL.
Formato:
- Recomendaciones
- Alertas
- Oportunidades
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Eres un asesor de negocios."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.4,
        max_tokens=300,
    )

    return response.choices[0].message.content

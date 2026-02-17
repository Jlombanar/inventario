from openai import OpenAI
from django.conf import settings

client = OpenAI(api_key=settings.OPENAI_API_KEY)


def interpretar_insights_ia(data):
    """
    Convierte métricas duras en recomendaciones humanas
    """

    prompt = f"""
Eres un asesor de negocios experto en ventas e inventarios.
Habla de forma clara, breve y accionable.

Datos del negocio:
Recomendaciones: {data['recomendaciones']}
Predicciones: {data['predicciones']}
Alertas: {data['alertas']}

Genera:
1. Un resumen ejecutivo (máx 3 líneas)
2. 3 acciones concretas para hoy
3. 1 advertencia crítica si aplica
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Eres un gerente comercial experto."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.4,
        max_tokens=300,
    )

    return response.choices[0].message.content

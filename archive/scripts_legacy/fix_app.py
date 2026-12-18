import re

with open("app.py", "r", encoding="utf-8") as f:
    content = f.read()

# Eliminar emojis y símbolos específicos que se han usado como emojis
# Rango de emojis comunes y símbolos misceláneos
emoji_pattern = re.compile(
    r'['
    r'\U0001f600-\U0001f64f'  # emoticons
    r'\U0001f300-\U0001f5ff'  # symbols & pictographs
    r'\U0001f680-\U0001f6ff'  # transport & map symbols
    r'\U0001f1e0-\U0001f1ff'  # flags (iOS)
    r'\u2702-\u27b0'          # Dingbats
    r'\u2600-\u26ff'          # Misc symbols
    r'\u24C2-\u25B6'          # Misc symbols
    r'\u23E9-\u23F3'          # Misc symbols
    r'\u25C0-\u25FB'          # Misc symbols
    r'✨🚀🧪⚙️🎬🎛️🎧🌌🎵🏠🌟💾📝🎯⏱️⏳🔬▶️📱]'
)

content = emoji_pattern.sub('', content)

# Por si quedaron algunos símbolos especiales pegados (como Variación Selector-16 \ufe0f)
content = content.replace('\ufe0f', '')

# Reemplazar menciones a la cooperativa y agentes
content = content.replace("de la Cooperativa", "del sistema")
content = content.replace("reporte del agente", "reporte del sistema")
content = content.replace("cooperativa de agentes", "sistema automatizado")
content = content.replace("Cooperativa", "Corporación")
content = content.replace("agentes", "servicios")

# También quitar chistes o frases informales, buscar en el texto de inicio
content = content.replace("¡Adiós errores NaN!", "Se han resuelto los errores numéricos (NaN).")
content = content.replace("¡El color ya no rota caóticamente!", "El color ahora se mantiene estable.")
content = content.replace("¡Video generado con éxito!", "Video generado con éxito.")
content = content.replace("¡Montaje Épico completado!", "Montaje completado.")
content = content.replace("¡Separación completada con éxito!", "Separación completada.")
content = content.replace("¡Completado!", "Completado.")
content = content.replace("st.balloons()", "")

# Ajustar el page_icon a algo formal y quitar el emoji si estaba
content = re.sub(r'page_icon=".*?",', 'page_icon="logo.jpg",', content)

# Inyectar CSS oscuro corporativo y formal
css_injection = """
st.markdown('''
<style>
    /* Corporate Formal Dark Theme */
    .stApp {
        background-color: #0E1117;
        color: #FAFAFA;
        font-family: "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    }
    h1, h2, h3, h4, h5, h6 {
        color: #FFFFFF !important;
        font-family: "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
        font-weight: 500;
        letter-spacing: -0.5px;
    }
    .stButton>button {
        background-color: #1F2937;
        color: #FFFFFF;
        border: 1px solid #374151;
        border-radius: 4px;
        transition: all 0.2s ease;
    }
    .stButton>button:hover {
        background-color: #374151;
        border-color: #4B5563;
    }
    div[data-testid="stSidebar"] {
        background-color: #111827;
        border-right: 1px solid #374151;
    }
</style>
''', unsafe_allow_html=True)
"""

# Inyectarlo después de st.set_page_config
if "st.set_page_config" in content:
    parts = content.split("st.set_page_config(")
    after_config = parts[1].split(")", 1)
    new_content = parts[0] + "st.set_page_config(" + after_config[0] + ")" + css_injection + after_config[1]
    content = new_content

with open("app.py", "w", encoding="utf-8") as f:
    f.write(content)

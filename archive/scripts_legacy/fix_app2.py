with open("app.py", "r", encoding="utf-8") as f:
    content = f.read()

# Fix the navigation menu options (remove leading spaces)
content = content.replace('" Inicio"', '"Inicio"')
content = content.replace('" Generador"', '"Generador"')
content = content.replace('" Director IA"', '"Director IA"')
content = content.replace('" Motores"', '"Motores"')
content = content.replace('" Separador de Stems"', '"Separador de Stems"')
content = content.replace('" Configuración"', '"Configuración"')
content = content.replace('" Academia Matemática"', '"Academia Matemática"')
content = content.replace('" Laboratorio de Física"', '"Laboratorio de Física"')
content = content.replace('" Nihil Morari (Álbum)"', '"Nihil Morari (Álbum)"')

with open("app.py", "w", encoding="utf-8") as f:
    f.write(content)

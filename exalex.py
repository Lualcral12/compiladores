from flask import Flask, request
from markupsafe import escape
import re

app = Flask(__name__)


def analizar_lexico(codigo):
    palabras_reservadas = {'FOR', 'WHILE', 'IF'} 
    
    token_specs = [
        ('NUMERO',      r'\d+'),
        ('SIMBOLO',     r'<=|>=|==|!=|\+\+|--|=|<|>|\+|-|\*|/'),
        ('DELIMITADOR', r'[\(\)\{\};]'),
        ('IDENTIFICADOR', r'[a-zA-Z_]\w*'),
        ('ESPACIO',     r'\s+'),
        ('ERROR',       r'.'),
    ]
    
    token_regex = '|'.join('(?P<%s>%s)' % pair for pair in token_specs)
    tokens = []
    
    for mo in re.finditer(token_regex, codigo):
        tipo = mo.lastgroup
        valor = mo.group()
        
        if tipo == 'ESPACIO' or tipo == 'DELIMITADOR':
            continue
        
        elif tipo == 'IDENTIFICADOR' and valor.upper() in palabras_reservadas:
            tipo = 'PALABRA RESERVADA'
            
        tokens.append((tipo, valor))
        
    return tokens

@app.route('/', methods=['GET', 'POST'])
def index():
    resultado = []
    codigo = ""
    
    if request.method == 'POST':
        codigo = request.form.get('codigo', '')
        if codigo:
            resultado = analizar_lexico(codigo)
    
    filas_tabla = ""
    columnas = ['PR', 'ID', 'Simb', 'Num']
    mapa_tipos = {
        'PALABRA RESERVADA': 'PR',
        'IDENTIFICADOR': 'ID',
        'SIMBOLO': 'Simb',
        'NUMERO': 'Num'
    }

    
    contadores = { 'PR': 0, 'ID': 0, 'Simb': 0, 'Num': 0 }

    for tipo, valor in resultado:
        filas_tabla += f"<tr><td>{escape(valor)}</td>"
        columna_a_marcar = mapa_tipos.get(tipo, '')
        
        
        if columna_a_marcar in contadores:
            contadores[columna_a_marcar] += 1
        
        for col in columnas:
            if col == columna_a_marcar:
                filas_tabla += "<td style='text-align: center;'>X</td>"
            else:
                filas_tabla += "<td></td>"
        
        filas_tabla += "</tr>"

    
    if resultado:
        fila_total = '<tr style="font-weight: bold; background-color: #f2f2f2;"><td>TOTAL</td>'
        fila_total += f"<td style='text-align: center;'>{contadores['PR']}</td>"
        fila_total += f"<td style='text-align: center;'>{contadores['ID']}</td>"
        fila_total += f"<td style='text-align: center;'>{contadores['Simb']}</td>"
        fila_total += f"<td style='text-align: center;'>{contadores['Num']}</td>"
        fila_total += '</tr>'
        filas_tabla += fila_total
    

    html = f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <title>Analizador Léxico</title>
        <style>
            body {{ font-family: sans-serif; }}
            table {{
                border-collapse: collapse;
                width: 100%;
                margin-top: 20px;
            }}
            th, td {{
                border: 1px solid #ddd;
                padding: 8px;
                text-align: left;
            }}
            th {{
                background-color: #f2f2f2;
                font-weight: bold;
            }}
            textarea {{
                width: 500px;
            }}
        </style>
    </head>
    <body>
        <h1>Analizador Léxico</h1>
        <form method="POST">
            <textarea name="codigo" rows="10" placeholder="Escribe tu código aquí...">{escape(codigo)}</textarea><br><br>
            <input type="submit" value="Analizar">
        </form>
        
        <h3>Tokens:</h3>
        <table>
            <tr>
                <th>Token</th>
                <th>PR</th>
                <th>ID</th>
                <th>Simb</th>
                <th>Num</th>
            </tr>
            {filas_tabla}
        </table>
    </body>
    </html>
    """
    
    return html

if __name__ == '__main__':
    app.run(debug=True)
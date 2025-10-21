from flask import Flask, render_template, request, jsonify
import pandas as pd
import unicodedata
from collections import Counter
import traceback

app = Flask(__name__)

class DataManager:
    def __init__(self, file_path):
        self.file_path = file_path
        self.df = None
        self.load_data()
    
    def load_data(self):
        """Carga el archivo Excel y lo prepara para búsquedas"""
        try:
            self.df = pd.read_excel(self.file_path)
            self.df.columns = self.df.columns.str.strip()
            
            # Limpiar espacios en los nombres
            if 'Nombre completo' in self.df.columns:
                self.df['Nombre completo'] = self.df['Nombre completo'].apply(
                    lambda x: ' '.join(str(x).split()) if pd.notna(x) else x
                )
            
            print(f"✅ Datos cargados: {len(self.df)} registros")
            print(f"📋 Columnas: {list(self.df.columns)}")
            
            # Mostrar primeros 3 nombres como ejemplo
            if len(self.df) > 0 and 'Nombre completo' in self.df.columns:
                print("\n📝 Primeros 3 nombres:")
                for i, nombre in enumerate(self.df['Nombre completo'].head(3), 1):
                    print(f"   {i}. {nombre}")
                print()
                
        except FileNotFoundError:
            print(f"❌ Error: No se encontró el archivo '{self.file_path}'")
            print(f"   Asegúrate de que esté en la misma carpeta que app.py")
            self.df = pd.DataFrame()
        except Exception as e:
            print(f"❌ Error al cargar datos: {e}")
            traceback.print_exc()
            self.df = pd.DataFrame()
    
    def normalize_text(self, text):
        """Normaliza texto para búsquedas (minúsculas, sin acentos)"""
        if pd.isna(text):
            return ""
        text = str(text).lower().strip()
        # Eliminar espacios múltiples
        text = ' '.join(text.split())
        # Eliminar acentos
        text = ''.join(
            c for c in unicodedata.normalize('NFD', text)
            if unicodedata.category(c) != 'Mn'
        )
        return text
    
    def search(self, query):
        """Búsqueda inteligente: exacta o parcial"""
        if not query or self.df.empty:
            return []
        
        try:
            query_normalized = self.normalize_text(query)
            query_words = query_normalized.split()
            
            print(f"🔍 Buscando: '{query}' (normalizado: '{query_normalized}')")
            
            self.df['_nombre_norm'] = self.df['Nombre completo'].apply(self.normalize_text)
            
            # Búsqueda exacta primero
            exact_matches = self.df[self.df['_nombre_norm'] == query_normalized]
            
            if not exact_matches.empty:
                print(f"✅ Encontradas {len(exact_matches)} coincidencias exactas")
                results = exact_matches.to_dict('records')
            else:
                # Búsqueda parcial
                mask = pd.Series([True] * len(self.df))
                for word in query_words:
                    mask &= self.df['_nombre_norm'].str.contains(word, na=False)
                
                partial_matches = self.df[mask]
                print(f"✅ Encontradas {len(partial_matches)} coincidencias parciales")
                results = partial_matches.to_dict('records')
            
            self.df.drop('_nombre_norm', axis=1, inplace=True)
            return results
            
        except Exception as e:
            print(f"❌ Error en búsqueda: {e}")
            traceback.print_exc()
            return []
    
    def get_duplicates_info(self, results):
        """Analiza duplicados y retorna información consolidada"""
        if not results:
            return []
        
        names = [r['Nombre completo'] for r in results]
        name_counts = Counter(names)
        
        unique_results = []
        seen = set()
        
        for result in results:
            name = result['Nombre completo']
            if name not in seen:
                # Limpiar valores NaN
                cleaned_result = {}
                for key, value in result.items():
                    if pd.isna(value):
                        cleaned_result[key] = None
                    elif isinstance(value, (int, float)):
                        # Convertir números a tipos JSON válidos
                        if pd.isna(value):
                            cleaned_result[key] = None
                        else:
                            cleaned_result[key] = value
                    else:
                        cleaned_result[key] = value
                
                cleaned_result['_count'] = name_counts[name]
                cleaned_result['_is_duplicate'] = name_counts[name] > 1
                unique_results.append(cleaned_result)
                seen.add(name)
        
        return unique_results

# Inicializar gestor de datos
print("\n🚀 Inicializando aplicación...")
data_manager = DataManager('clave_identificacion_compiladores.xlsx')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search', methods=['POST'])
def search():
    try:
        query = request.json.get('query', '')
        
        if not query:
            return jsonify({'error': 'Query vacío'}), 400
        
        if data_manager.df.empty:
            return jsonify({'error': 'No hay datos cargados'}), 500
        
        results = data_manager.search(query)
        unique_results = data_manager.get_duplicates_info(results)
        
        # Limpiar NaN y convertir a None (null en JSON)
        for result in unique_results:
            for key, value in result.items():
                if pd.isna(value):
                    result[key] = None
                elif isinstance(value, float) and str(value) == 'nan':
                    result[key] = None
        
        return jsonify({
            'total_found': len(results),
            'unique_names': len(unique_results),
            'results': unique_results
        })
    except Exception as e:
        print(f"❌ Error en búsqueda: {e}")
        traceback.print_exc()
        return jsonify({'error': f'Error en el servidor: {str(e)}'}), 500

@app.route('/stats')
def stats():
    """Estadísticas generales de la base de datos"""
    try:
        if data_manager.df.empty:
            return jsonify({'error': 'No hay datos cargados'}), 500
            
        total_records = len(data_manager.df)
        name_counts = data_manager.df['Nombre completo'].value_counts()
        duplicates = name_counts[name_counts > 1].to_dict()
        
        return jsonify({
            'total_records': total_records,
            'unique_names': len(name_counts),
            'duplicates': duplicates,
            'columns': list(data_manager.df.columns)
        })
    except Exception as e:
        print(f"❌ Error en stats: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/test')
def test():
    """Endpoint de prueba para verificar datos"""
    if data_manager.df.empty:
        return jsonify({'error': 'No hay datos cargados'})
    
    sample_names = data_manager.df['Nombre completo'].head(10).tolist()
    
    return jsonify({
        'total_registros': len(data_manager.df),
        'columnas': list(data_manager.df.columns),
        'nombres_ejemplo': sample_names,
        'archivo': data_manager.file_path
    })

if __name__ == '__main__':
    print("\n✨ Aplicación iniciada")
    print("📍 Abre tu navegador en: http://localhost:5000")
    print("🧪 Prueba los datos en: http://localhost:5000/test\n")
    app.run(debug=True, port=5000)
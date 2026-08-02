"""
Módulo para crear y entrenar el modelo de Machine Learning
"""
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import joblib
import matplotlib.pyplot as plt
import seaborn as sns

class ModeloPrediccion:
    """
    Clase para crear y entrenar el modelo de predicción
    """
    
    def __init__(self):
        """Inicializa el modelo"""
        self.data_dir = Path("data/processed")
        self.models_dir = Path("models")
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.modelo = None
        self.scaler = None
        self.features = None
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        print("✅ Modelo inicializado")
    
    def cargar_datos_procesados(self, nombre='BTC_USD_procesado'):
        """
        Carga los datos procesados
        
        Args:
            nombre (str): Nombre del archivo
        
        Returns:
            pd.DataFrame: Datos cargados
        """
        archivo = self.data_dir / f"{nombre}.csv"
        
        if not archivo.exists():
            print(f"❌ Archivo no encontrado: {archivo}")
            return None
        
        df = pd.read_csv(archivo)
        print(f"✅ Datos cargados: {df.shape}")
        return df
    
    def preparar_features(self, df):
        """
        Prepara las features para el modelo
        
        Args:
            df (pd.DataFrame): DataFrame con datos
        
        Returns:
            tuple: (X, y, columnas_features)
        """
        # Columnas que NO queremos incluir
        columnas_excluir = ['fecha', 'precio_futuro', 'objetivo']
        
        # Seleccionar columnas para features
        features = [col for col in df.columns if col not in columnas_excluir]
        
        X = df[features]
        y = df['objetivo']
        
        print(f"📊 Features: {len(features)} columnas")
        print(f"📊 Target: {y.value_counts().to_dict()}")
        
        return X, y, features
    
    def dividir_datos(self, X, y, test_size=0.2, random_state=42):
        """
        Divide los datos en entrenamiento y prueba
        
        Args:
            X (pd.DataFrame): Features
            y (pd.Series): Target
            test_size (float): Proporción para prueba
            random_state (int): Semilla para reproducibilidad
        """
        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state, stratify=y
        )
        
        print(f"📊 Entrenamiento: {len(self.X_train)} filas")
        print(f"📊 Prueba: {len(self.X_test)} filas")
        print(f"📊 Distribución entrenamiento: {self.y_train.value_counts().to_dict()}")
        print(f"📊 Distribución prueba: {self.y_test.value_counts().to_dict()}")
    
    def escalar_datos(self):
        """
        Escala las features para el modelo
        """
        self.scaler = StandardScaler()
        self.X_train_scaled = self.scaler.fit_transform(self.X_train)
        self.X_test_scaled = self.scaler.transform(self.X_test)
        
        print("✅ Datos escalados")
    
    def entrenar_modelo(self):
        """
        Entrena el modelo Random Forest
        """
        print("🔄 Entrenando modelo Random Forest...")
        
        self.modelo = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )
        
        self.modelo.fit(self.X_train_scaled, self.y_train)
        
        print("✅ Modelo entrenado")
    
    def evaluar_modelo(self):
        """
        Evalúa el modelo con los datos de prueba
        """
        # Predicciones
        y_pred = self.modelo.predict(self.X_test_scaled)
        
        # Precisión
        accuracy = accuracy_score(self.y_test, y_pred)
        
        # Reporte de clasificación
        report = classification_report(self.y_test, y_pred)
        
        # Matriz de confusión
        cm = confusion_matrix(self.y_test, y_pred)
        
        print("\n" + "="*50)
        print("EVALUACIÓN DEL MODELO")
        print("="*50)
        print(f"\n🎯 Precisión: {accuracy:.2%}")
        print(f"\n📊 Reporte de Clasificación:\n{report}")
        
        print("📊 Matriz de Confusión:")
        print(cm)
        
        return {
            'accuracy': accuracy,
            'report': report,
            'confusion_matrix': cm
        }
    
    def guardar_modelo(self, nombre='modelo_prediccion'):
        """
        Guarda el modelo y el scaler
        
        Args:
            nombre (str): Nombre del archivo
        """
        # Guardar modelo
        archivo_modelo = self.models_dir / f"{nombre}.pkl"
        joblib.dump(self.modelo, archivo_modelo)
        
        # Guardar scaler
        archivo_scaler = self.models_dir / f"{nombre}_scaler.pkl"
        joblib.dump(self.scaler, archivo_scaler)
        
        # Guardar features usadas
        archivo_features = self.models_dir / f"{nombre}_features.txt"
        with open(archivo_features, 'w') as f:
            for feature in self.features:
                f.write(f"{feature}\n")
        
        print(f"✅ Modelo guardado en: {archivo_modelo}")
        print(f"✅ Scaler guardado en: {archivo_scaler}")
        print(f"✅ Features guardadas en: {archivo_features}")
    
    def predecir(self, df_nuevo):
        """
        Hace una predicción con nuevos datos
        
        Args:
            df_nuevo (pd.DataFrame): DataFrame con las mismas features
        
        Returns:
            float: Probabilidad de subida
        """
        if self.modelo is None:
            print("❌ Modelo no entrenado")
            return None
        
        # Seleccionar solo las features que usó el modelo
        X_nuevo = df_nuevo[self.features]
        
        # Escalar
        X_nuevo_scaled = self.scaler.transform(X_nuevo)
        
        # Predecir probabilidad
        prob = self.modelo.predict_proba(X_nuevo_scaled)[0][1]
        
        return prob
    
    def pipeline(self, nombre_data='BTC_USD_procesado'):
        """
        Ejecuta todo el pipeline de entrenamiento
        
        Args:
            nombre_data (str): Nombre del archivo de datos
        """
        print("\n" + "="*50)
        print("ENTRENAMIENTO DEL MODELO")
        print("="*50 + "\n")
        
        # 1. Cargar datos
        df = self.cargar_datos_procesados(nombre_data)
        if df is None:
            return None
        
        # 2. Preparar features
        X, y, self.features = self.preparar_features(df)
        
        # 3. Dividir datos
        self.dividir_datos(X, y)
        
        # 4. Escalar datos
        self.escalar_datos()
        
        # 5. Entrenar modelo
        self.entrenar_modelo()
        
        # 6. Evaluar modelo
        resultados = self.evaluar_modelo()
        
        # 7. Guardar modelo
        self.guardar_modelo()
        
        return resultados

if __name__ == "__main__":
    print("🔄 Probando modelo de predicción...")
    
    modelo = ModeloPrediccion()
    resultados = modelo.pipeline()
    
    if resultados:
        print("\n✅ Modelo creado y entrenado correctamente!")
        print(f"🎯 Precisión: {resultados['accuracy']:.2%}")
        
        # Verificar si tenemos datos actuales para predecir
        print("\n📊 Cargando datos actuales para predicción...")
        # Esto lo haremos en el siguiente paso
"""
Módulo para preprocesamiento de datos
"""
import pandas as pd
import numpy as np
from pathlib import Path
import sys

# Agregar src al path
sys.path.append(str(Path(__file__).parent))

from indicadores import IndicadoresTecnicos

class Preprocesamiento:
    """
    Clase para preparar datos para el modelo
    """
    
    def __init__(self):
        """Inicializa el preprocesamiento"""
        self.data_dir = Path("data")
        self.data_raw = self.data_dir / "raw"
        self.data_processed = self.data_dir / "processed"
        self.data_processed.mkdir(parents=True, exist_ok=True)
        print("✅ Preprocesamiento inicializado")
    
    def cargar_datos(self, simbolo='BTC_USD'):
        """
        Carga los datos históricos
        
        Args:
            simbolo (str): Nombre del archivo sin extensión
        
        Returns:
            pd.DataFrame: Datos cargados
        """
        archivo = self.data_raw / f"{simbolo}_historico.csv"
        
        if not archivo.exists():
            print(f"❌ Archivo no encontrado: {archivo}")
            return None
        
        df = pd.read_csv(archivo)
        df['fecha'] = pd.to_datetime(df['fecha'])
        df = df.sort_values('fecha')
        
        print(f"✅ Datos cargados: {df.shape}")
        return df
    
    def crear_variable_objetivo(self, df, horas_futuro=24):
        """
        Crea la variable objetivo (si sube o baja en X horas)
        
        Args:
            df (pd.DataFrame): DataFrame con columna 'close'
            horas_futuro (int): Horas a futuro para la predicción
        
        Returns:
            pd.DataFrame: DataFrame con variable objetivo
        """
        # Precio futuro
        df['precio_futuro'] = df['close'].shift(-horas_futuro)
        
        # Si sube: 1, si baja: 0
        df['objetivo'] = (df['precio_futuro'] > df['close']).astype(int)
        
        # Eliminar filas sin objetivo
        df = df.dropna(subset=['objetivo'])
        
        print(f"✅ Variable objetivo creada")
        print(f"   📈 Subidas: {df['objetivo'].sum()}")
        print(f"   📉 Bajadas: {len(df) - df['objetivo'].sum()}")
        
        return df
    
    def calcular_indicadores(self, df):
        """
        Calcula todos los indicadores técnicos
        
        Args:
            df (pd.DataFrame): DataFrame con precios
        
        Returns:
            pd.DataFrame: DataFrame con indicadores
        """
        calc = IndicadoresTecnicos(df)
        df_con_indicadores = calc.calcular_todos()
        
        print("✅ Indicadores técnicos calculados")
        return df_con_indicadores
    
    def preparar_features(self, df):
        """
        Prepara las features para el modelo
        
        Args:
            df (pd.DataFrame): DataFrame con indicadores
        
        Returns:
            pd.DataFrame: Features preparadas
        """
        # Crear features adicionales
        df['rango'] = df['high'] - df['low']
        df['rango_porcentaje'] = (df['rango'] / df['close']) * 100
        df['volumen_cambio'] = df['volume'].pct_change()
        df['precio_cambio'] = df['close'].pct_change()
        
        # Crear lags (valores anteriores)
        for lag in [1, 3, 6, 12, 24]:
            df[f'close_lag_{lag}'] = df['close'].shift(lag)
            df[f'volumen_lag_{lag}'] = df['volume'].shift(lag)
            df[f'precio_cambio_lag_{lag}'] = df['precio_cambio'].shift(lag)
        
        return df
    
    def guardar_datos_procesados(self, df, nombre='BTC_USD_procesado'):
        """
        Guarda los datos procesados
        
        Args:
            df (pd.DataFrame): DataFrame a guardar
            nombre (str): Nombre del archivo
        """
        archivo = self.data_processed / f"{nombre}.csv"
        df.to_csv(archivo, index=False)
        print(f"✅ Datos guardados en: {archivo}")
        return archivo
    
    def procesar(self, simbolo='BTC_USD'):
        """
        Ejecuta todo el proceso de preprocesamiento
        
        Args:
            simbolo (str): Símbolo de la cripto
        
        Returns:
            pd.DataFrame: Datos procesados
        """
        print("\n" + "="*50)
        print("PREPROCESAMIENTO DE DATOS")
        print("="*50 + "\n")
        
        # 1. Cargar datos
        df = self.cargar_datos(simbolo)
        if df is None:
            return None
        
        print(f"📊 Datos iniciales: {len(df)} filas")
        
        # 2. Calcular indicadores
        df = self.calcular_indicadores(df)
        
        # 3. Crear variable objetivo (24 horas)
        df = self.crear_variable_objetivo(df, horas_futuro=24)
        
        # 4. Preparar features
        df = self.preparar_features(df)
        
        # 5. Eliminar filas con valores nulos
        df = df.dropna()
        
        print(f"📊 Datos finales: {len(df)} filas")
        
        # 6. Guardar datos procesados
        self.guardar_datos_procesados(df, f'{simbolo}_procesado')
        
        return df
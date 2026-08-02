"""
Módulo para calcular indicadores técnicos
"""
import pandas as pd
import numpy as np

class IndicadoresTecnicos:
    """
    Clase para calcular indicadores técnicos
    """
    
    def __init__(self, df):
        """
        Inicializa con un DataFrame de precios
        
        Args:
            df (pd.DataFrame): DataFrame con columna 'close'
        """
        self.df = df.copy()
        self.df = self.df.sort_values('fecha')
    
    def calcular_medias_moviles(self, periodos=[20, 50, 200]):
        """
        Calcula medias móviles simples
        
        Args:
            periodos (list): Lista de periodos para las medias
        """
        for periodo in periodos:
            self.df[f'sma_{periodo}'] = self.df['close'].rolling(window=periodo).mean()
        
        return self.df
    
    def calcular_rsi(self, periodo=14):
        """
        Calcula el Índice de Fuerza Relativa (RSI)
        
        Args:
            periodo (int): Periodo para el cálculo
        """
        delta = self.df['close'].diff()
        
        ganancia = delta.where(delta > 0, 0)
        perdida = -delta.where(delta < 0, 0)
        
        ganancia_promedio = ganancia.rolling(window=periodo).mean()
        perdida_promedio = perdida.rolling(window=periodo).mean()
        
        rs = ganancia_promedio / perdida_promedio
        self.df['rsi'] = 100 - (100 / (1 + rs))
        
        return self.df
    
    def calcular_macd(self, fast=12, slow=26, signal=9):
        """
        Calcula el MACD (Moving Average Convergence Divergence)
        
        Args:
            fast (int): Periodo rápido
            slow (int): Periodo lento
            signal (int): Periodo de la señal
        """
        # EMA rápido y lento
        ema_fast = self.df['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = self.df['close'].ewm(span=slow, adjust=False).mean()
        
        # MACD
        self.df['macd'] = ema_fast - ema_slow
        self.df['macd_signal'] = self.df['macd'].ewm(span=signal, adjust=False).mean()
        self.df['macd_histograma'] = self.df['macd'] - self.df['macd_signal']
        
        return self.df
    
    def calcular_bandas_bollinger(self, periodo=20, desviaciones=2):
        """
        Calcula las Bandas de Bollinger
        
        Args:
            periodo (int): Periodo para la media
            desviaciones (int): Número de desviaciones estándar
        """
        self.df['bb_media'] = self.df['close'].rolling(window=periodo).mean()
        self.df['bb_std'] = self.df['close'].rolling(window=periodo).std()
        self.df['bb_superior'] = self.df['bb_media'] + (self.df['bb_std'] * desviaciones)
        self.df['bb_inferior'] = self.df['bb_media'] - (self.df['bb_std'] * desviaciones)
        
        return self.df
    
    def calcular_volatilidad(self, periodo=30):
        """
        Calcula la volatilidad histórica
        
        Args:
            periodo (int): Periodo para el cálculo
        """
        self.df['retorno'] = self.df['close'].pct_change()
        self.df['volatilidad'] = self.df['retorno'].rolling(window=periodo).std() * np.sqrt(252)
        
        return self.df
    
    def calcular_todos(self):
        """
        Calcula todos los indicadores técnicos
        """
        self.calcular_medias_moviles()
        self.calcular_rsi()
        self.calcular_macd()
        self.calcular_bandas_bollinger()
        self.calcular_volatilidad()
        return self.df

if __name__ == "__main__":
    print("📊 Módulo de indicadores técnicos cargado correctamente")
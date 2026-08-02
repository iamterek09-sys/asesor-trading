"""
Módulo para descargar datos de criptomonedas
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
from pathlib import Path
import yfinance as yf

class CryptoDataFetcher:
    """
    Clase para obtener datos de criptomonedas desde múltiples fuentes
    """
    
    def __init__(self):
        """Inicializa el fetcher"""
        self.data_dir = Path("data/raw")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        print("✅ CryptoDataFetcher inicializado")
    
    def descargar_historico_yfinance(self, simbolo, periodo="1y", intervalo="1d"):
        """
        Descarga datos históricos usando Yahoo Finance
        """
        print(f"📥 Descargando datos de {simbolo}...")
        
        try:
            # Usar ticker directamente
            ticker = yf.Ticker(simbolo)
            
            # Descargar historico
            df = ticker.history(period=periodo, interval=intervalo)
            
            if df.empty:
                print(f"❌ No se encontraron datos para {simbolo}")
                return None
            
            # Resetear índice para tener fecha como columna
            df = df.reset_index()
            
            # Renombrar columnas
            columnas = ['fecha'] + [col.replace(' ', '_').lower() for col in df.columns[1:]]
            df.columns = columnas
            
            # Guardar archivo
            nombre_archivo = simbolo.replace('-', '_')
            archivo_salida = self.data_dir / f"{nombre_archivo}_historico.csv"
            df.to_csv(archivo_salida, index=False)
            
            print(f"✅ Datos guardados en: {archivo_salida}")
            print(f"📊 Shape: {df.shape}")
            print(f"📅 Desde: {df['fecha'].min()} hasta {df['fecha'].max()}")
            
            return df
            
        except Exception as e:
            print(f"❌ Error: {e}")
            return None
    
    def descargar_fear_greed_index(self, dias=365):
        """
        Descarga el índice de Miedo y Codicia
        """
        print("📥 Descargando Fear & Greed Index...")
        
        try:
            url = f"https://api.alternative.me/fng/?limit={dias}&format=json"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            fng_data = []
            for item in data['data']:
                fng_data.append({
                    'fecha': datetime.fromtimestamp(int(item['timestamp'])).strftime('%Y-%m-%d'),
                    'fng_valor': int(item['value']),
                    'fng_clasificacion': item['value_classification']
                })
            
            df = pd.DataFrame(fng_data)
            df['fecha'] = pd.to_datetime(df['fecha'])
            
            archivo_salida = self.data_dir / "fear_greed_index.csv"
            df.to_csv(archivo_salida, index=False)
            
            print(f"✅ Fear & Greed guardado en: {archivo_salida}")
            print(f"📊 Shape: {df.shape}")
            
            return df
            
        except Exception as e:
            print(f"❌ Error: {e}")
            return None

if __name__ == "__main__":
    print("\n" + "="*50)
    print("PREDICCION TRADING - PRUEBA DE DESCARGA")
    print("="*50 + "\n")
    
    fetcher = CryptoDataFetcher()
    
    # Descargar Bitcoin
    btc_data = fetcher.descargar_historico_yfinance('BTC-USD', periodo='1y', intervalo='1d')
    
    # Descargar Fear & Greed
    fng_data = fetcher.descargar_fear_greed_index(dias=365)
    
    print("\n✅ Prueba completada!")
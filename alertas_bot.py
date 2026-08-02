"""
Script para alertas automáticas de Telegram - Ejecutar 24/7
"""
import time
import requests
import json
import yfinance as yf
from datetime import datetime
import os

CONFIG_FILE = "config.json"

def cargar_config():
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)

def enviar_telegram(mensaje, token, chat_id):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = {"chat_id": chat_id, "text": mensaje, "parse_mode": "HTML"}
    try:
        response = requests.post(url, data=data, timeout=10)
        return response.status_code == 200
    except:
        return False

print("🤖 Bot de Alertas Iniciado")
print("🔄 Monitoreando favoritos cada 5 minutos...")

while True:
    try:
        config = cargar_config()
        favoritos = config.get('favoritos', [])
        token = config.get('telegram_token', '')
        chat_id = config.get('telegram_chat_id', '')
        
        if not token or not chat_id:
            print("❌ Telegram no configurado")
            time.sleep(60)
            continue
        
        for simbolo in favoritos:
            try:
                # Obtener datos
                ticker = yf.Ticker(simbolo)
                df = ticker.history(period="1d", interval="1h")
                
                if len(df) < 30:
                    continue
                
                # Calcular indicadores básicos
                precio_actual = df['Close'].iloc[-1]
                sma_20 = df['Close'].tail(20).mean()
                
                # Señal simple
                if precio_actual > sma_20 * 1.02:
                    mensaje = f"""
🚀 SEÑAL DE COMPRA

📊 {simbolo}
💰 Precio: ${precio_actual:,.2f}
📈 Precio sobre SMA 20 (+2%)
🕐 {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""
                    enviar_telegram(mensaje, token, chat_id)
                    print(f"✅ Alerta enviada para {simbolo}")
                
                elif precio_actual < sma_20 * 0.98:
                    mensaje = f"""
⚠️ SEÑAL DE VENTA

📊 {simbolo}
💰 Precio: ${precio_actual:,.2f}
📉 Precio bajo SMA 20 (-2%)
🕐 {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""
                    enviar_telegram(mensaje, token, chat_id)
                    print(f"✅ Alerta enviada para {simbolo}")
                
            except Exception as e:
                print(f"❌ Error con {simbolo}: {e}")
        
        print(f"⏰ Verificación completada - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Esperar 5 minutos
    time.sleep(300)
"""
App de Asesor Experto de Trading - CON BÚSQUEDA EN COINMARKETCAP
"""
import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime, timedelta
import requests
import json
import os
import warnings
warnings.filterwarnings('ignore')

from indicadores import IndicadoresTecnicos
from preprocesamiento import Preprocesamiento

# ============================================
# CONFIGURACIÓN
# ============================================

CONFIG_FILE = "config.json"

def cargar_configuracion():
    config_por_defecto = {
        "temporalidad": "1h",
        "periodo": "30d"
    }
    
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
                for key, value in config_por_defecto.items():
                    if key not in config:
                        config[key] = value
                return config
        except:
            return config_por_defecto
    else:
        guardar_configuracion(config_por_defecto)
        return config_por_defecto

def guardar_configuracion(config):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=4, ensure_ascii=False)

if 'config' not in st.session_state:
    st.session_state.config = cargar_configuracion()

def actualizar_config(clave, valor):
    st.session_state.config[clave] = valor
    guardar_configuracion(st.session_state.config)

# ============================================
# OBTENER MONEDAS DESDE COINMARKETCAP
# ============================================

@st.cache_data(ttl=600)
def obtener_monedas_coinmarketcap():
    """Obtiene todas las monedas desde CoinMarketCap"""
    try:
        url = "https://api.coinmarketcap.com/data-api/v3/cryptocurrency/listing"
        params = {"start": 1, "limit": 5000, "sortBy": "market_cap", "sortType": "desc", "convert": "USD"}
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        
        response = requests.get(url, params=params, headers=headers, timeout=15)
        
        if response.status_code == 200:
            data = response.json()
            monedas = []
            
            if 'data' in data and 'cryptoCurrencyList' in data['data']:
                for item in data['data']['cryptoCurrencyList']:
                    simbolo = item.get('symbol', '')
                    nombre = item.get('name', '')
                    precio = item.get('quote', {}).get('USD', {}).get('price', 0)
                    cambio_24h = item.get('quote', {}).get('USD', {}).get('percentChange24h', 0)
                    market_cap = item.get('quote', {}).get('USD', {}).get('marketCap', 0)
                    
                    if simbolo and nombre:
                        monedas.append({
                            'simbolo': simbolo,
                            'nombre': nombre,
                            'yahoo': f"{simbolo}-USD",
                            'precio': precio,
                            'cambio_24h': cambio_24h,
                            'market_cap': market_cap
                        })
            
            if monedas:
                return pd.DataFrame(monedas)
        
        return obtener_monedas_predefinidas()
        
    except Exception as e:
        return obtener_monedas_predefinidas()

def obtener_monedas_predefinidas():
    monedas = [
        {'simbolo': 'BTC', 'nombre': 'Bitcoin', 'yahoo': 'BTC-USD'},
        {'simbolo': 'ETH', 'nombre': 'Ethereum', 'yahoo': 'ETH-USD'},
        {'simbolo': 'SOL', 'nombre': 'Solana', 'yahoo': 'SOL-USD'},
        {'simbolo': 'XRP', 'nombre': 'XRP', 'yahoo': 'XRP-USD'},
        {'simbolo': 'ADA', 'nombre': 'Cardano', 'yahoo': 'ADA-USD'},
        {'simbolo': 'DOGE', 'nombre': 'Dogecoin', 'yahoo': 'DOGE-USD'},
        {'simbolo': 'SHIB', 'nombre': 'Shiba Inu', 'yahoo': 'SHIB-USD'},
        {'simbolo': 'PEPE', 'nombre': 'Pepe', 'yahoo': 'PEPE-USD'},
        {'simbolo': 'BONK', 'nombre': 'Bonk', 'yahoo': 'BONK-USD'},
        {'simbolo': 'FLOKI', 'nombre': 'Floki', 'yahoo': 'FLOKI-USD'},
    ]
    return pd.DataFrame(monedas)

# ============================================
# FUNCIONES DE ANÁLISIS
# ============================================

def fibonacci_retracement(df):
    if len(df) < 30:
        return None
    max_precio = df['high'].tail(30).max()
    min_precio = df['low'].tail(30).min()
    rango = max_precio - min_precio
    return {
        '0.0': max_precio,
        '0.236': max_precio - rango * 0.236,
        '0.382': max_precio - rango * 0.382,
        '0.5': max_precio - rango * 0.5,
        '0.618': max_precio - rango * 0.618,
        '0.786': max_precio - rango * 0.786,
        '1.0': min_precio
    }

def analizar_velas(df):
    if len(df) < 5:
        return []
    patrones = []
    ultima = df.iloc[-1]
    penultima = df.iloc[-2]
    cuerpo_ultima = abs(ultima['close'] - ultima['open'])
    sombra_superior_ultima = ultima['high'] - max(ultima['close'], ultima['open'])
    sombra_inferior_ultima = min(ultima['close'], ultima['open']) - ultima['low']
    es_alcista = ultima['close'] > ultima['open']
    es_bajista = ultima['close'] < ultima['open']
    
    if es_alcista and sombra_inferior_ultima > cuerpo_ultima * 2 and sombra_superior_ultima < cuerpo_ultima * 0.5:
        patrones.append(("🔨 MARTILLO", "Posible reversión alcista", "🟢 COMPRA"))
    if es_bajista and sombra_superior_ultima > cuerpo_ultima * 2 and sombra_inferior_ultima < cuerpo_ultima * 0.5:
        patrones.append(("⭐ ESTRELLA FUGAZ", "Posible reversión bajista", "🔴 VENTA"))
    if es_alcista and ultima['open'] < penultima['close'] and ultima['close'] > penultima['open']:
        patrones.append(("🟢 ENVOLVENTE ALCISTA", "Fuerte señal de compra", "🟢 COMPRA"))
    if es_bajista and ultima['open'] > penultima['close'] and ultima['close'] < penultima['open']:
        patrones.append(("🔴 ENVOLVENTE BAJISTA", "Fuerte señal de venta", "🔴 VENTA"))
    if cuerpo_ultima < (ultima['high'] - ultima['low']) * 0.1:
        patrones.append(("⚪ DOJI", "Indecisión en el mercado", "⚪ ESPERAR"))
    return patrones

def analizar_tendencia(df):
    if len(df) < 50:
        return "Datos insuficientes", "⚪"
    precio_actual = df['close'].iloc[-1]
    sma_20 = df['close'].tail(20).mean()
    sma_50 = df['close'].tail(50).mean()
    sma_200 = df['close'].tail(200).mean() if len(df) >= 200 else None
    if sma_200:
        if precio_actual > sma_20 > sma_50 > sma_200:
            return "📈 FUERTEMENTE ALCISTA", "🟢"
        elif precio_actual < sma_20 < sma_50 < sma_200:
            return "📉 FUERTEMENTE BAJISTA", "🔴"
        elif precio_actual > sma_20 and precio_actual > sma_50:
            return "📈 ALCISTA", "🟢"
        elif precio_actual < sma_20 and precio_actual < sma_50:
            return "📉 BAJISTA", "🔴"
        else:
            return "➡️ LATERAL", "⚪"
    else:
        return "📈 ALCISTA (corto plazo)" if precio_actual > sma_20 else "📉 BAJISTA (corto plazo)", "🟢" if precio_actual > sma_20 else "🔴"

def analizar_estado_rsi(rsi):
    if rsi > 80:
        return "🔴 FUERTEMENTE SOBRECOMPRADO"
    elif rsi > 70:
        return "🟡 SOBRECOMPRADO"
    elif rsi < 20:
        return "🟢 FUERTEMENTE SOBREVENTA"
    elif rsi < 30:
        return "🟢 SOBREVENTA"
    elif 40 <= rsi <= 60:
        return "⚪ NEUTRAL"
    elif rsi > 60:
        return "🟡 LIGERAMENTE SOBRECOMPRADO"
    else:
        return "🟢 LIGERAMENTE SOBREVENTA"

def calcular_niveles_soporte_resistencia(df):
    if len(df) < 30:
        return None
    precio_actual = df['close'].iloc[-1]
    max_30d = df['high'].tail(30).max()
    min_30d = df['low'].tail(30).min()
    sma_20 = df['close'].tail(20).mean()
    sma_50 = df['close'].tail(50).mean() if len(df) >= 50 else None
    niveles = {'resistencias': [], 'soportes': []}
    if max_30d > precio_actual:
        niveles['resistencias'].append(('Máximo 30d', max_30d))
    if sma_20 and sma_20 > precio_actual:
        niveles['resistencias'].append(('SMA 20', sma_20))
    if sma_50 and sma_50 > precio_actual:
        niveles['resistencias'].append(('SMA 50', sma_50))
    if min_30d < precio_actual:
        niveles['soportes'].append(('Mínimo 30d', min_30d))
    if sma_20 and sma_20 < precio_actual:
        niveles['soportes'].append(('SMA 20', sma_20))
    if sma_50 and sma_50 < precio_actual:
        niveles['soportes'].append(('SMA 50', sma_50))
    niveles['resistencias'] = sorted(niveles['resistencias'], key=lambda x: x[1])[:3]
    niveles['soportes'] = sorted(niveles['soportes'], key=lambda x: x[1], reverse=True)[:3]
    return niveles

def generar_analisis_completo(df):
    if len(df) < 30:
        return {"error": "Datos insuficientes (mínimo 30 velas)"}
    
    ultimo = df.iloc[-1]
    precio_actual = ultimo['close']
    apertura = ultimo['open']
    max_dia = df['high'].tail(1).max()
    min_dia = df['low'].tail(1).min()
    cambio_dia = ((precio_actual - apertura) / apertura) * 100
    cambio_24h = ((precio_actual - df['close'].iloc[-min(24, len(df))]) / df['close'].iloc[-min(24, len(df))] * 100) if len(df) > 24 else 0
    
    rsi = ultimo.get('rsi', 50)
    macd = ultimo.get('macd', 0)
    macd_signal = ultimo.get('macd_signal', 0)
    volatilidad = ultimo.get('volatilidad', 0)
    sma_20 = ultimo.get('sma_20', 0)
    sma_50 = ultimo.get('sma_50', 0)
    
    patrones = analizar_velas(df)
    tendencia, tendencia_color = analizar_tendencia(df)
    estado_rsi = analizar_estado_rsi(rsi)
    niveles = calcular_niveles_soporte_resistencia(df)
    fibonacci = fibonacci_retracement(df)
    
    senales = []
    puntuacion = 0
    
    if rsi < 30:
        senales.append(("🟢 RSI en sobreventa", "Posible rebote al alza", 2))
        puntuacion += 2
    elif rsi > 70:
        senales.append(("🔴 RSI en sobrecompra", "Posible corrección a la baja", -2))
        puntuacion -= 2
    
    if macd > macd_signal and macd > 0:
        senales.append(("🟢 MACD alcista", "Señal de compra", 2))
        puntuacion += 2
    elif macd < macd_signal and macd < 0:
        senales.append(("🔴 MACD bajista", "Señal de venta", -2))
        puntuacion -= 2
    
    if precio_actual > sma_20 and precio_actual > sma_50:
        senales.append(("🟢 Precio sobre SMAs", "Tendencia alcista confirmada", 1))
        puntuacion += 1
    elif precio_actual < sma_20 and precio_actual < sma_50:
        senales.append(("🔴 Precio bajo SMAs", "Tendencia bajista confirmada", -1))
        puntuacion -= 1
    
    for patron, desc, accion in patrones:
        if 'COMPRA' in accion:
            senales.append((patron, desc, 2))
            puntuacion += 2
        elif 'VENTA' in accion:
            senales.append((patron, desc, -2))
            puntuacion -= 2
    
    return {
        "precio_actual": precio_actual,
        "apertura": apertura,
        "max_dia": max_dia,
        "min_dia": min_dia,
        "cambio_dia": cambio_dia,
        "cambio_24h": cambio_24h,
        "rsi": rsi,
        "estado_rsi": estado_rsi,
        "macd": macd,
        "macd_signal": macd_signal,
        "volatilidad": volatilidad,
        "sma_20": sma_20,
        "sma_50": sma_50,
        "tendencia": tendencia,
        "tendencia_color": tendencia_color,
        "patrones_velas": patrones,
        "senales": senales,
        "niveles": niveles,
        "fibonacci": fibonacci,
        "puntuacion": puntuacion
    }

def generar_plan_trading(analisis, df, precio_actual):
    plan = {
        'accion': 'ESPERAR',
        'entry': None,
        'stop_loss': None,
        'take_profit': None,
        'ratio': 0,
        'confianza': 'BAJA',
        'explicacion': '',
        'riesgo': 'MEDIO'
    }
    
    niveles = analisis.get('niveles', {})
    senales = analisis.get('senales', [])
    puntuacion = analisis.get('puntuacion', 0)
    fibonacci = analisis.get('fibonacci', {})
    
    if puntuacion >= 2 or any('COMPRA' in s[0] for s in senales):
        plan['accion'] = 'COMPRAR'
        
        if niveles and niveles['soportes']:
            soporte_cercano = niveles['soportes'][0]
            plan['entry'] = soporte_cercano[1]
        elif fibonacci and '0.382' in fibonacci:
            plan['entry'] = fibonacci['0.382']
        else:
            plan['entry'] = precio_actual * 0.98
        
        if niveles and niveles['soportes']:
            plan['stop_loss'] = plan['entry'] * 0.97
        else:
            plan['stop_loss'] = plan['entry'] * 0.95
        
        if niveles and niveles['resistencias']:
            resistencia_cercana = niveles['resistencias'][0]
            plan['take_profit'] = resistencia_cercana[1]
        else:
            plan['take_profit'] = plan['entry'] * 1.05
        
        riesgo = plan['entry'] - plan['stop_loss']
        beneficio = plan['take_profit'] - plan['entry']
        plan['ratio'] = beneficio / riesgo if riesgo > 0 else 0
        
        plan['confianza'] = 'ALTA' if puntuacion >= 4 else 'MEDIA'
        plan['riesgo'] = 'BAJO' if plan['ratio'] > 2 else 'MEDIO'
        plan['explicacion'] = f"""
✅ SEÑAL DE COMPRA

📊 Razones técnicas:
• RSI: {analisis['rsi']:.1f} ({analisis['estado_rsi']})
• Tendencia: {analisis['tendencia']}
• Puntuación: {analisis['puntuacion']}

🎯 Estrategia:
• Espera el precio en ${plan['entry']:,.2f} (soporte)
• Entra en ese nivel
• Stop Loss: ${plan['stop_loss']:,.2f}
• Take Profit: ${plan['take_profit']:,.2f}
• Ratio R/B: {plan['ratio']:.2f}
"""
    
    elif puntuacion <= -2 or any('VENTA' in s[0] for s in senales):
        plan['accion'] = 'VENDER'
        
        if niveles and niveles['resistencias']:
            resistencia_cercana = niveles['resistencias'][0]
            plan['entry'] = resistencia_cercana[1]
        elif fibonacci and '0.618' in fibonacci:
            plan['entry'] = fibonacci['0.618']
        else:
            plan['entry'] = precio_actual * 1.02
        
        if niveles and niveles['resistencias']:
            plan['stop_loss'] = plan['entry'] * 1.03
        else:
            plan['stop_loss'] = plan['entry'] * 1.05
        
        if niveles and niveles['soportes']:
            soporte_cercano = niveles['soportes'][0]
            plan['take_profit'] = soporte_cercano[1]
        else:
            plan['take_profit'] = plan['entry'] * 0.95
        
        riesgo = plan['stop_loss'] - plan['entry']
        beneficio = plan['entry'] - plan['take_profit']
        plan['ratio'] = beneficio / riesgo if riesgo > 0 else 0
        
        plan['confianza'] = 'ALTA' if puntuacion <= -4 else 'MEDIA'
        plan['riesgo'] = 'BAJO' if plan['ratio'] > 2 else 'MEDIO'
        plan['explicacion'] = f"""
⚠️ SEÑAL DE VENTA

📊 Razones técnicas:
• RSI: {analisis['rsi']:.1f} ({analisis['estado_rsi']})
• Tendencia: {analisis['tendencia']}
• Puntuación: {analisis['puntuacion']}

🎯 Estrategia:
• Espera el precio en ${plan['entry']:,.2f} (resistencia)
• Entra en ese nivel
• Stop Loss: ${plan['stop_loss']:,.2f}
• Take Profit: ${plan['take_profit']:,.2f}
• Ratio R/B: {plan['ratio']:.2f}
"""
    
    else:
        plan['accion'] = 'ESPERAR'
        plan['confianza'] = 'BAJA'
        plan['explicacion'] = f"""
⏳ ESPERAR

📊 Condiciones actuales:
• RSI: {analisis['rsi']:.1f} ({analisis['estado_rsi']})
• Tendencia: {analisis['tendencia']}
• Puntuación: {analisis['puntuacion']}

💡 Recomendación:
Espera a que se formen señales más claras.
"""
    
    return plan

def mostrar_grafico_simple(df, simbolo, titulo=""):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df['fecha'], y=df['close'], mode='lines', name='Precio', line=dict(color='white', width=2)))
    
    colores = {'sma_20': 'orange', 'sma_50': 'blue', 'sma_200': 'red'}
    for col, color in colores.items():
        if col in df.columns:
            fig.add_trace(go.Scatter(x=df['fecha'], y=df[col], name=col.upper(), line=dict(color=color, width=1)))
    
    fig.update_layout(title=titulo or f'{simbolo} - Precio', xaxis_title='Fecha', yaxis_title='Precio (USD)', height=400, template='plotly_dark', hovermode='x')
    st.plotly_chart(fig, use_container_width=True)

def obtener_datos(simbolo, temporalidad, periodo):
    mapping_intervalo = {"15m": "15m", "1h": "1h", "4h": "1h", "1d": "1d"}
    try:
        ticker = yf.Ticker(simbolo)
        df = ticker.history(period=periodo, interval=mapping_intervalo.get(temporalidad, "1h"))
        if df.empty:
            return None
        df = df.reset_index()
        df.columns = ['fecha', 'open', 'high', 'low', 'close', 'volume', 'dividends', 'stock_splits']
        calc = IndicadoresTecnicos(df)
        df = calc.calcular_todos()
        return df
    except Exception as e:
        return None

# ============================================
# CONFIGURACIÓN DE LA PÁGINA
# ============================================

st.set_page_config(
    page_title="Asesor Experto Trading",
    page_icon="🎯",
    layout="wide"
)

st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #fafafa; }
    .stSidebar { background-color: #1e1e2e; }
    .stMetric { background-color: #1e1e2e; padding: 10px; border-radius: 10px; }
    .stButton button { background-color: #4a4a6a; color: white; border-radius: 10px; }
    .stButton button:hover { background-color: #6a6a8a; }
    .stSelectbox { background-color: #1e1e2e; }
    .stTextInput input { background-color: #1e1e2e; color: white; }
</style>
""", unsafe_allow_html=True)

# ============================================
# INTERFAZ
# ============================================

st.title("🎯 Asesor Experto de Trading")
st.markdown("---")

# ============================================
# SIDEBAR
# ============================================

with st.sidebar:
    st.header("⚙️ Configuración")
    
    # BUSCADOR DE MONEDAS - CONECTADO A COINMARKETCAP
    st.subheader("🔍 Buscar moneda")
    
    with st.spinner("🔄 Cargando monedas..."):
        df_monedas = obtener_monedas_coinmarketcap()
    
    busqueda = st.text_input("", placeholder="Ej: Bitcoin, BTC, Shiba...")
    
    if busqueda:
        df_filtrado = df_monedas[
            df_monedas['nombre'].str.contains(busqueda, case=False) |
            df_monedas['simbolo'].str.contains(busqueda.upper(), case=False)
        ]
        
        if not df_filtrado.empty:
            opciones = df_filtrado['yahoo'].tolist()
            nombres = df_filtrado['nombre'].tolist()
            simbolos = df_filtrado['simbolo'].tolist()
            
            opciones_display = [f"{n} ({s})" for n, s in zip(nombres, simbolos)]
            
            if len(opciones_display) > 0:
                seleccion = st.selectbox("Selecciona:", opciones_display, key="buscador_select")
                idx = opciones_display.index(seleccion)
                cripto = opciones[idx]
                
                if idx < len(df_filtrado):
                    precio = df_filtrado.iloc[idx].get('precio', 0)
                    cambio = df_filtrado.iloc[idx].get('cambio_24h', 0)
                    if precio > 0:
                        st.metric("💰 Precio", f"${precio:,.2f}", f"{cambio:.2f}%")
        else:
            st.warning("No se encontró la moneda")
            cripto = "BTC-USD"
    else:
        st.caption("Top 10 por capitalización")
        top_monedas = df_monedas.head(10)['yahoo'].tolist()
        cripto = st.selectbox("Selecciona:", top_monedas, key="top_select")
    
    st.markdown("---")
    
    # Temporalidad
    temporalidades = {"15m": "15 minutos", "1h": "1 hora", "4h": "4 horas", "1d": "1 día"}
    temp_seleccionada = st.selectbox(
        "⏱️ Temporalidad:",
        list(temporalidades.keys()),
        format_func=lambda x: temporalidades[x],
        index=list(temporalidades.keys()).index(st.session_state.config.get('temporalidad', '1h')),
        key="temp_select"
    )
    
    # Período
    periodos = {"7d": "7 días", "30d": "30 días", "60d": "60 días", "90d": "90 días"}
    periodo_seleccionado = st.selectbox(
        "📅 Período:",
        list(periodos.keys()),
        format_func=lambda x: periodos[x],
        index=list(periodos.keys()).index(st.session_state.config.get('periodo', '30d')),
        key="periodo_select"
    )
    
    st.markdown("---")
    
    # Botón analizar
    analizar_btn = st.button("🎯 ANALIZAR", type="primary", use_container_width=True)

# ============================================
# ÁREA PRINCIPAL
# ============================================

if analizar_btn:
    with st.spinner("🔄 Analizando datos..."):
        df = obtener_datos(cripto, temp_seleccionada, periodo_seleccionado)
        
        if df is None:
            st.error(f"❌ No se pudieron obtener datos para {cripto}")
        else:
            # Obtener precio actual
            try:
                info = yf.Ticker(cripto).history(period="1d", interval="1m")
                precio_real = float(info.iloc[-1]['Close']) if len(info) > 0 else df['close'].iloc[-1]
            except:
                precio_real = df['close'].iloc[-1]
            
            # Mostrar gráfico
            st.subheader(f"📊 {cripto}")
            mostrar_grafico_simple(df, cripto)
            
            # Análisis
            analisis = generar_analisis_completo(df)
            
            if "error" in analisis:
                st.error(analisis["error"])
            else:
                plan = generar_plan_trading(analisis, df, precio_real)
                
                # ALERTA VISUAL
                if plan['accion'] == 'COMPRAR':
                    st.balloons()
                    st.success("🚀 ¡SEÑAL DE COMPRA DETECTADA!")
                elif plan['accion'] == 'VENDER':
                    st.snow()
                    st.warning("⚠️ ¡SEÑAL DE VENTA DETECTADA!")
                
                # Mostrar plan
                st.markdown("---")
                st.header("🎯 PLAN DE TRADING")
                
                col1, col2, col3 = st.columns([1, 2, 1])
                with col2:
                    if plan['accion'] == 'COMPRAR':
                        st.success(f"### 📈 {plan['accion']}")
                        st.info(f"Confianza: {plan['confianza']} | Riesgo: {plan['riesgo']}")
                    elif plan['accion'] == 'VENDER':
                        st.error(f"### 📉 {plan['accion']}")
                        st.info(f"Confianza: {plan['confianza']} | Riesgo: {plan['riesgo']}")
                    else:
                        st.warning(f"### ⏳ {plan['accion']}")
                        st.info(f"Confianza: {plan['confianza']} | Riesgo: {plan['riesgo']}")
                
                if plan['accion'] != 'ESPERAR' and plan['entry']:
                    st.markdown("---")
                    st.subheader("📊 NIVELES DE OPERACIÓN")
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("🎯 ENTRADA", f"${plan['entry']:,.2f}")
                    with col2:
                        st.metric("🛑 STOP LOSS", f"${plan['stop_loss']:,.2f}", 
                                 f"{(plan['stop_loss']/plan['entry'] - 1) * 100:.2f}%")
                    with col3:
                        st.metric("🎯 TAKE PROFIT", f"${plan['take_profit']:,.2f}", 
                                 f"{(plan['take_profit']/plan['entry'] - 1) * 100:.2f}%")
                    with col4:
                        st.metric("📊 RATIO R/B", f"{plan['ratio']:.2f}")
                    
                    st.info(f"💡 El precio actual está en ${precio_real:,.2f}. Espera que llegue a ${plan['entry']:,.2f} para entrar.")
                
                st.markdown("---")
                st.subheader("📝 EXPLICACIÓN")
                st.markdown(plan['explicacion'])
                
                # Datos de mercado
                st.markdown("---")
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("📊 Datos de Mercado")
                    st.metric("Precio Actual", f"${analisis['precio_actual']:,.2f}")
                    st.metric("Cambio 24h", f"{analisis['cambio_24h']:.2f}%")
                    st.metric("Rango del día", f"${analisis['min_dia']:,.2f} - ${analisis['max_dia']:,.2f}")
                    st.metric("Volatilidad", f"{analisis['volatilidad']:.2f}%")
                
                with col2:
                    st.subheader("📈 Indicadores Técnicos")
                    st.metric("RSI (14)", f"{analisis['rsi']:.1f}", analisis['estado_rsi'])
                    st.metric("Tendencia", analisis['tendencia'])
                    st.metric("Puntuación", analisis['puntuacion'])
                    st.metric("SMA 20 / 50", f"${analisis['sma_20']:,.2f} / ${analisis['sma_50']:,.2f}")
                
                # Fibonacci
                if analisis['fibonacci']:
                    st.markdown("---")
                    st.subheader("📊 Niveles de Fibonacci")
                    fib_cols = st.columns(4)
                    for i, (nivel, precio) in enumerate(analisis['fibonacci'].items()):
                        col = fib_cols[i % 4]
                        with col:
                            st.metric(f"Fib {nivel}", f"${precio:,.2f}")

else:
    st.info("👈 Busca una moneda, selecciona y presiona 'ANALIZAR'")
    
    st.markdown("""
    ### 📋 Cómo funciona:
    
    1. **Busca** cualquier criptomoneda en el buscador
    2. **Selecciona** de la lista que aparece
    3. **Elige** temporalidad y período
    4. **Presiona** ANALIZAR
    
    ### 📊 Señales:
    - 🟢 **COMPRA**: Señales positivas fuertes
    - 🔴 **VENTA**: Señales negativas fuertes  
    - ⏳ **ESPERAR**: Sin señales claras
    
    ### 🎯 Niveles:
    - **Entry**: Precio donde esperar para entrar
    - **Stop Loss**: Protección
    - **Take Profit**: Objetivo de ganancia
    - **Ratio R/B**: Riesgo/Beneficio
    """)

# ============================================
# FOOTER
# ============================================

st.markdown("---")
st.caption("⚠️ **Disclaimer:** Esta es una herramienta de análisis. No es consejo financiero.")
st.caption(f"🔄 Última actualización: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
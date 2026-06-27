"""
Sistema de Trazabilidad y Control de Insumos – Centros de Acopio
MVP de Respuesta a Crisis · Venezuela 2026

Requisitos de configuración (.streamlit/secrets.toml):
    SUPABASE_URL = "https://xxxxx.supabase.co"
    SUPABASE_KEY = "eyJhbGci..."
    APP_PASSWORD  = "clave-coordinadores"
"""

import streamlit as st
import requests
from datetime import datetime

# ──────────────────────────────────────────────
# Configuración de página (mobile-first)
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="🏠 Centros de Acopio – Control de Insumos",
    page_icon="🏠",
    layout="centered",  # mejor para móvil
)

st.markdown(
    """
    <style>
    @media (max-width: 768px) {
        .block-container { padding: 1rem 0.5rem !important; }
        h1 { font-size: 1.4rem !important; }
        h2 { font-size: 1.1rem !important; }
        h3 { font-size: 1rem !important; }
    }
    .tarjeta {
        border-radius: 12px;
        padding: 0.8rem 1rem;
        margin-bottom: 0.5rem;
        color: #fff;
        font-weight: 600;
    }
    .tarjeta-rojo    { background: #c0392b; }
    .tarjeta-amarillo { background: #f39c12; color: #333; }
    .tarjeta-verde   { background: #27ae60; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ──────────────────────────────────────────────
# Configuración REST Supabase
# ──────────────────────────────────────────────
base_url = st.secrets["SUPABASE_URL"].rstrip("/")
if base_url.endswith("/rest/v1"):
    SUPABASE_REST_URL = base_url
else:
    SUPABASE_REST_URL = f"{base_url}/rest/v1"

HEADERS = {
    "apikey": st.secrets["SUPABASE_KEY"],
    "Authorization": f"Bearer {st.secrets['SUPABASE_KEY']}",
    "Content-Type": "application/json",
}

SEMAFORO = {
    "rojo":     {"emoji": "🔴", "label": "Urgente",    "css": "tarjeta-rojo"},
    "amarillo": {"emoji": "🟡", "label": "Suficiente", "css": "tarjeta-amarillo"},
    "verde":    {"emoji": "🟢", "label": "Saturado",   "css": "tarjeta-verde"},
}

# ──────────────────────────────────────────────
# Funciones de datos (Usando REST puro)
# ──────────────────────────────────────────────
def cargar_centros() -> list[dict]:
    res = requests.get(f"{SUPABASE_REST_URL}/centros_acopio?select=*&order=nombre", headers=HEADERS)
    res.raise_for_status()
    return res.json()

def cargar_insumos(centro_id: int | None = None) -> list[dict]:
    # Hacemos join con centros_acopio para traer el nombre
    query = f"{SUPABASE_REST_URL}/insumos_necesidades?select=*,centros_acopio(nombre)&order=nivel_urgencia_semaforo"
    if centro_id:
        query += f"&centro_id=eq.{centro_id}"
    res = requests.get(query, headers=HEADERS)
    res.raise_for_status()
    return res.json()

def upsert_insumo(centro_id: int, categoria: str, nivel: str):
    payload = {
        "centro_id": centro_id,
        "categoria_insumo": categoria.strip().title(),
        "nivel_urgencia_semaforo": nivel,
        "ultima_actualizacion": datetime.utcnow().isoformat(),
    }
    # "Prefer: resolution=merge-duplicates" indica a Supabase que haga UPSERT usando la constraint UNIQUE
    upsert_headers = {**HEADERS, "Prefer": "resolution=merge-duplicates"}
    res = requests.post(f"{SUPABASE_REST_URL}/insumos_necesidades", headers=upsert_headers, json=payload)
    res.raise_for_status()

def insertar_centro(nombre: str, ubicacion: str, lat: float, lon: float, encargado: str = None, contacto: str = None):
    payload = {
        "nombre": nombre.strip(),
        "ubicacion": ubicacion.strip(),
        "lat": lat,
        "lon": lon,
        "encargado": encargado.strip() if encargado else None,
        "contacto": contacto.strip() if contacto else None,
    }
    res = requests.post(f"{SUPABASE_REST_URL}/centros_acopio", headers=HEADERS, json=payload)
    res.raise_for_status()

# ──────────────────────────────────────────────
# Encabezado
# ──────────────────────────────────────────────
st.title("🏠 Centros de Acopio")
st.caption("Sistema de trazabilidad de insumos · Respuesta a crisis Venezuela 2026")

# ──────────────────────────────────────────────
# Sección 1 – Mapa de Centros
# ──────────────────────────────────────────────
st.header("🗺️ Mapa de Centros")

centros = cargar_centros()

if centros:
    import pandas as pd
    import pydeck as pdk

    df_centros = pd.DataFrame(centros)
    if not df_centros.empty and "lat" in df_centros.columns:
        # Cargar insumos para los tooltips del mapa
        insumos_todos = cargar_insumos()
        insumos_por_centro = {}
        for ins in insumos_todos:
            cid = ins.get("centro_id")
            if cid:
                emoji = SEMAFORO.get(ins["nivel_urgencia_semaforo"], {}).get("emoji", "")
                cat = ins["categoria_insumo"]
                if cid not in insumos_por_centro:
                    insumos_por_centro[cid] = []
                insumos_por_centro[cid].append(f"{emoji} {cat}")
        
        # Añadir texto descriptivo al DataFrame
        def generar_tooltip(row):
            cid = row["id"]
            lista = insumos_por_centro.get(cid, [])
            if lista:
                return "Requerimientos:\\n" + "\\n".join(lista)
            return "Sin requerimientos registrados"
            
        df_centros["tooltip_text"] = df_centros.apply(generar_tooltip, axis=1)

        # Crear capa de puntos interactivos
        layer = pdk.Layer(
            "ScatterplotLayer",
            data=df_centros,
            get_position='[lon, lat]',
            get_color='[200, 30, 0, 160]',
            get_radius=1000,
            pickable=True,
        )
        
        view_state = pdk.ViewState(
            latitude=df_centros["lat"].mean(),
            longitude=df_centros["lon"].mean(),
            zoom=10,
            pitch=0,
        )
        
        r = pdk.Deck(
            layers=[layer],
            initial_view_state=view_state,
            tooltip={"text": "{nombre}\\n{tooltip_text}"},
        )
        st.pydeck_chart(r)
    else:
        st.info("No hay coordenadas disponibles para mostrar en el mapa.")
else:
    st.info("Aún no se han registrado centros de acopio.")

# ──────────────────────────────────────────────
# Sección 2 – Oportunidades de Intercambio (Matchmaking)
# ──────────────────────────────────────────────
st.header("🤝 Oportunidades de Intercambio")

if centros:
    insumos_todos = cargar_insumos()
    excesos = [ins for ins in insumos_todos if ins["nivel_urgencia_semaforo"] == "verde"]
    urgencias = [ins for ins in insumos_todos if ins["nivel_urgencia_semaforo"] == "rojo"]
    
    matches = []
    for exc in excesos:
        for urg in urgencias:
            if exc["categoria_insumo"].lower() == urg["categoria_insumo"].lower() and exc["centro_id"] != urg["centro_id"]:
                centro_exc = next((c for c in centros if c["id"] == exc["centro_id"]), None)
                centro_urg = next((c for c in centros if c["id"] == urg["centro_id"]), None)
                if centro_exc and centro_urg:
                    matches.append({
                        "item": exc["categoria_insumo"],
                        "origen": centro_exc,
                        "destino": centro_urg
                    })
    
    if matches:
        for match in matches:
            st.info(f"**{match['origen']['nombre']}** tiene exceso de **{match['item']}** que **{match['destino']['nombre']}** necesita urgentemente.")
            col1, col2 = st.columns(2)
            with col1:
                contacto_orig = match['origen'].get('contacto')
                if contacto_orig:
                    st.markdown(f"[📲 Contactar a {match['origen']['nombre']}](https://wa.me/{contacto_orig})")
            with col2:
                contacto_dest = match['destino'].get('contacto')
                if contacto_dest:
                    st.markdown(f"[📲 Contactar a {match['destino']['nombre']}](https://wa.me/{contacto_dest})")
    else:
        st.success("No hay oportunidades de intercambio registradas por ahora.")
else:
    st.info("Aún no se han registrado centros de acopio.")

# ──────────────────────────────────────────────
# Sección 3 – Dashboard de Necesidades
# ──────────────────────────────────────────────
st.header("📋 Necesidades por Centro")

if centros:
    opciones_centro = {c["id"]: c["nombre"] for c in centros}
    opciones_centro_inv = {v: k for k, v in opciones_centro.items()}

    nombres = ["— Todos los centros —"] + list(opciones_centro.values())
    seleccion = st.selectbox("Filtrar por centro:", nombres, key="filtro_centro")

    centro_filtro = opciones_centro_inv.get(seleccion)
    insumos = cargar_insumos(centro_filtro)

    if insumos:
        agrupado: dict[str, list[dict]] = {}
        for ins in insumos:
            nombre_centro = ins.get("centros_acopio", {}).get("nombre", "Desconocido")
            agrupado.setdefault(nombre_centro, []).append(ins)

        for nombre_centro, items in agrupado.items():
            st.subheader(nombre_centro)
            
            # WhatsApp and Encargado
            centro_data = next((c for c in centros if c["nombre"] == nombre_centro), None)
            if centro_data:
                enc = centro_data.get('encargado')
                cont = centro_data.get('contacto')
                texto_cont = f"👤 **Encargado:** {enc}" if enc else ""
                if cont:
                    if texto_cont:
                        texto_cont += " | "
                    texto_cont += f"[📲 Contactar por WhatsApp](https://wa.me/{cont})"
                if texto_cont:
                    st.markdown(texto_cont)

            for item in items:
                nivel = item["nivel_urgencia_semaforo"]
                info = SEMAFORO.get(nivel, SEMAFORO["rojo"])
                cat = item["categoria_insumo"]
                ts = item.get("ultima_actualizacion", "")
                if ts:
                    try:
                        ts_dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                        ts = ts_dt.strftime("%d/%m %H:%M")
                    except Exception:
                        pass

                st.markdown(
                    f'<div class="tarjeta {info["css"]}">'
                    f'{info["emoji"]} <strong>{cat}</strong> — {info["label"]}'
                    f'<br><small>Actualizado: {ts}</small>'
                    f"</div>",
                    unsafe_allow_html=True,
                )
    else:
        st.info("No hay necesidades registradas para este centro.")
else:
    st.warning("Registra al menos un centro de acopio para comenzar.")

# ──────────────────────────────────────────────
# Sección 4 – Panel de Coordinador
# ──────────────────────────────────────────────
st.divider()
st.header("🔐 Panel de Coordinador")

if "autenticado" not in st.session_state:
    st.session_state.autenticado = False

if not st.session_state.autenticado:
    with st.form("login_form"):
        clave = st.text_input("Contraseña de coordinador:", type="password")
        enviar = st.form_submit_button("Ingresar", use_container_width=True)
        if enviar:
            if clave == st.secrets.get("APP_PASSWORD", ""):
                st.session_state.autenticado = True
                st.rerun()
            else:
                st.error("Contraseña incorrecta.")
else:
    st.success("✅ Sesión de coordinador activa")
    tab_insumo, tab_centro = st.tabs(["📦 Actualizar Insumo", "➕ Registrar Centro"])

    with tab_insumo:
        if not centros:
            st.warning("Primero registra un centro de acopio.")
        else:
            with st.form("form_insumo", clear_on_submit=True):
                st.subheader("Actualizar estado de un insumo")
                centro_sel = st.selectbox(
                    "Centro de acopio:",
                    options=[c["id"] for c in centros],
                    format_func=lambda x: opciones_centro.get(x, str(x)),
                )
                categoria = st.text_input("Categoría del insumo:", placeholder="Ej: Agua, Medicinas…")
                nivel = st.radio(
                    "Nivel de urgencia:",
                    options=["rojo", "amarillo", "verde"],
                    format_func=lambda x: f'{SEMAFORO[x]["emoji"]} {SEMAFORO[x]["label"]}',
                    horizontal=True,
                )
                guardar = st.form_submit_button("💾 Guardar", use_container_width=True)
                if guardar:
                    if not categoria.strip():
                        st.error("Escribe la categoría del insumo.")
                    else:
                        try:
                            upsert_insumo(centro_sel, categoria, nivel)
                            st.success("Insumo actualizado correctamente.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error al guardar: {e}")

    with tab_centro:
        with st.form("form_centro", clear_on_submit=True):
            st.subheader("Registrar un nuevo centro de acopio")
            nombre_nuevo = st.text_input("Nombre del centro:")
            ubicacion_nueva = st.text_input("Dirección / referencia:")
            col_lat, col_lon = st.columns(2)
            with col_lat:
                lat_nueva = st.number_input("Latitud:", value=10.48, format="%.6f")
            with col_lon:
                lon_nueva = st.number_input("Longitud:", value=-66.90, format="%.6f")
                
            col_enc, col_cont = st.columns(2)
            with col_enc:
                encargado_nuevo = st.text_input("Nombre del encargado:")
            with col_cont:
                contacto_nuevo = st.text_input("WhatsApp (ej. 584141234567):")

            registrar = st.form_submit_button("📍 Registrar Centro", use_container_width=True)
            if registrar:
                if not nombre_nuevo.strip():
                    st.error("El nombre del centro es obligatorio.")
                else:
                    try:
                        insertar_centro(nombre_nuevo, ubicacion_nueva, lat_nueva, lon_nueva, encargado_nuevo, contacto_nuevo)
                        st.success(f"Centro «{nombre_nuevo}» registrado.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error al registrar: {e}")

    if st.button("🚪 Cerrar sesión", use_container_width=True):
        st.session_state.autenticado = False
        st.rerun()

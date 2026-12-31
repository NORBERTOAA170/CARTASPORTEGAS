from datetime import datetime, time, date
import time as time_module
from zoneinfo import ZoneInfo
import io
import os
import zipfile
import requests
import tempfile
import pandas as pd
import streamlit as st

try:
    from pypdf import PdfReader, PdfWriter
    PYPDF_DISPONIBLE = True
except ImportError:
    PYPDF_DISPONIBLE = False

try:
    from supabase import create_client
    SUPABASE_DISPONIBLE = True
except ImportError:
    SUPABASE_DISPONIBLE = False

try:
    from fpdf import FPDF
    FPDF_DISPONIBLE = True
except ImportError:
    FPDF_DISPONIBLE = False

try:
    import qrcode
    QRCODE_DISPONIBLE = True
except ImportError:
    QRCODE_DISPONIBLE = False

st.set_page_config(
    page_title="Sistema Unificado - Carta Porte",
    layout="wide"
)

PASSWORDS = {
    "NAUPAGAS": "NAUPAGAS2026",
    "ECONOGAS": "ECONOGAS2026"
}

PIPAS_GRANDES_TRASLADO = {
    "PIPA GRANDE 1",
    "PIPA GRANDE 2",
    "PIPA GRANDE 3",
    "PIPA GRANDE 4",
    "001",
    "004",
    "005",
    "AT20",
}

PLACAS_PIPAS_GRANDES_TRASLADO = {
    "XF4354B",
    "XV0965A",
    "XX2879A",
    "18AF4Y",
}

PLACAS_DESTINO_VER_PUE = {"XN1018B", "XP3908B"}

def es_pipa_grande_naupa(empresa: str, eco: str = "", placas: str = "") -> bool:
    if empresa != "NAUPAGAS":
        return False
    eco_norm = str(eco or "").strip().upper()
    pla_norm = str(placas or "").strip().upper()
    return (eco_norm in PIPAS_GRANDES_TRASLADO) or (pla_norm in PLACAS_PIPAS_GRANDES_TRASLADO)

def requiere_vin_y_color(empresa: str, tipo_unidad_sat: str, eco: str, placas: str = "") -> bool:
    return (
        empresa == "NAUPAGAS"
        and tipo_unidad_sat == "Autotanque (Pipa)"
        and es_pipa_grande_naupa(empresa, eco, placas)
    )

def resolver_estado_destino(empresa: str, placas: str = "", fallback: str = "Veracruz") -> str:
    pla_norm = str(placas or "").strip().upper()
    if empresa == "NAUPAGAS" and pla_norm in PLACAS_DESTINO_VER_PUE:
        return "Veracruz y Puebla"
    return fallback

def resolver_destino_masivo(empresa: str, ch: dict) -> str:
    ruta_propia = (ch.get("ruta") or "").strip()
    estado_dest = resolver_estado_destino(empresa, ch.get("placas", ""), "Veracruz")
    return f"{ruta_propia}, {estado_dest}" if ruta_propia else estado_dest

def generar_excel_bytes(registros: list, nombre_hoja: str = "Datos") -> bytes:
    df = pd.DataFrame(registros)
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=nombre_hoja[:31])
    return buffer.getvalue()

SUPABASE_URL = "https://qikmlgbnwbdmuqziemia.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InFpa21sZ2Jud2JkbXVxemllbWlhIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTI1MTg0NzUsImV4cCI6MjEwODA5NDQ3NX0.s7J6uZxohN49BocGUwBqc02S7jZFbMOoeF9Om-DYTfQ"

@st.cache_resource
def init_supabase():
    if SUPABASE_DISPONIBLE and SUPABASE_KEY:
        try:
            return create_client(SUPABASE_URL, SUPABASE_KEY)
        except Exception:
            return None
    return None

supabase = init_supabase()

DEFAULT_CATALOGO_ECONO = [
    {
        "id": 1,
        "nombre": "DANIEL FLORES HERNANDEZ",
        "tipo": "Estatal",
        "rfc": "FOHD8803071N2",
        "licencia": "UBOCKQCYR",
        "tipo_unidad_sat": "Autotanque (Pipa)",
        "marca": "CHEVROLET 3500",
        "eco": "13",
        "capacidad_txt": "4,000 Lts",
        "capacidad_num": 4000.0,
        "cant_20": 0,
        "cant_30": 0,
        "placas": "XU08753",
        "aseguradora": "Qualitas",
        "poliza": "7150013983",
        "ruta": "",
        "serie": "S/N",
        "color": "BLANCO"
    },
    {
        "id": 2,
        "nombre": "PABLO SANCHEZ CASTILLO",
        "tipo": "Estatal",
        "rfc": "SACP860517V41",
        "licencia": "UBON3HHFH",
        "tipo_unidad_sat": "Autotanque (Pipa)",
        "marca": "CHEVROLET 3500",
        "eco": "16",
        "capacidad_txt": "4,000 Lts",
        "capacidad_num": 4000.0,
        "cant_20": 0,
        "cant_30": 0,
        "placas": "LG53265",
        "aseguradora": "Qualitas",
        "poliza": "7150013990",
        "ruta": "",
        "serie": "S/N",
        "color": "BLANCO"
    },
    {
        "id": 3,
        "nombre": "MARTIN HERNANDEZ VIDAL",
        "tipo": "Estatal",
        "rfc": "HEVM921213TR3",
        "licencia": "XL271703",
        "tipo_unidad_sat": "Autotanque (Pipa)",
        "marca": "CHEVROLET 3500",
        "eco": "17",
        "capacidad_txt": "3,700 Lts",
        "capacidad_num": 3700.0,
        "cant_20": 0,
        "cant_30": 0,
        "placas": "XU94347",
        "aseguradora": "Qualitas",
        "poliza": "7150015649",
        "ruta": "",
        "serie": "S/N",
        "color": "BLANCO"
    }
]

CHOFERES_MANTENIDOS_NAUPA = [
    {"id": 1, "nombre": "ALFONSO GONZALEZ ORTIZ", "tipo": "Federal", "rfc": "GOOA900609TC5", "licencia": "LFD00008878", "ruta": ""},
    {"id": 2, "nombre": "MARTIN GONZALEZ LEON", "tipo": "Estatal", "rfc": "GOLM751110157", "licencia": "UB003RH9Z", "ruta": ""},
    {"id": 3, "nombre": "MARCO ANTONIO ALVARADO DURAN", "tipo": "Estatal", "rfc": "AADM6906159J4", "licencia": "MT123507", "ruta": ""},
    {"id": 4, "nombre": "ALFONSO GONZALEZ ORTIZ (24,000 LTS)", "tipo": "Federal", "rfc": "GOOA900609TC5", "licencia": "LFD00008878", "ruta": ""},
    {"id": 5, "nombre": "RODRIGO LOPEZ ALCANTARA (NUEVA)", "tipo": "Estatal", "rfc": "LOAR9112225J2", "licencia": "UB0CKN1S4", "ruta": ""},
    {"id": 6, "nombre": "RODRIGO LOPEZ ALCANTARA", "tipo": "Estatal", "rfc": "LOAR9112225J2", "licencia": "UB0CKN1S4", "ruta": "Perote, Jalacingo, Orilla del Monte y San Juan"},
    {"id": 7, "nombre": "HERACLIO ARMANDO MACHUCA SILVA", "tipo": "Estatal", "rfc": "MASH580804", "licencia": "UB003R85C", "ruta": "Perote, Alchichica, Sierra de Agua, Molinos, Tenextepec, Magueyitos, Los Antos"},
    {"id": 8, "nombre": "CARLOS GONZALEZ ORTIZ", "tipo": "Estatal", "rfc": "GOOC820603QN0", "licencia": "UB0N3KX2K", "ruta": "Perote, Libertad, Madero, Villa Aldama y Tenextepec"},
    {"id": 9, "nombre": "PORFIRIO HERNANDEZ CAMPUZANO", "tipo": "Estatal", "rfc": "HECP8606053H1", "licencia": "UBOCKQOY4", "ruta": "Perote, Sierra de agua, Madero, Tenextepec y alrededores"},
    {"id": 10, "nombre": "DAVID EUGENIO ROMERO", "tipo": "Estatal", "rfc": "EURD970221PQ0", "licencia": "UB0N3KQAQ", "ruta": "Perote, Las Vigas, La Joya, Banderilla, San Miguel, El Fresno, Xalapa, Alchichica"},
    {"id": 11, "nombre": "JOSE EUGENIO ROMERO", "tipo": "Estatal", "rfc": "EURJ040215KN5", "licencia": "UBOCKUCUH", "ruta": "Totalco, Alchichica, Sarabia, Tepeyahualco, Perote"},
    {"id": 12, "nombre": "JUAN ADRIAN MOTA MARTINEZ", "tipo": "Estatal", "rfc": "MOMJ961029UJ0", "licencia": "UB0N3KZ7D", "ruta": "Perote, Madero, Molinos"},
    {"id": 13, "nombre": "JOSÉ CALIXTO ISAEL MACHUCA ORTEGA", "tipo": "Estatal", "rfc": "MAOC681114US7", "licencia": "UB0N3LEMC", "ruta": "La joya, Las vigas, Cruz blanca, El cajete"},
    {"id": 14, "nombre": "SAUL UBIRACI GALLARDO", "tipo": "Estatal", "rfc": "GAHS570419GB2", "licencia": "UB0N3L5GY", "ruta": "Guadalupe Victoria y alrededores"},
    {"id": 15, "nombre": "ROSENDO SESENA HERNANDEZ", "tipo": "Estatal", "rfc": "SEHR690624115", "licencia": "UBOCKMSYG", "ruta": "Totalco y Alchichica"},
    {"id": 16, "nombre": "JOSE ARMANDO HERNANDEZ MIRANDA", "tipo": "Estatal", "rfc": "HEMA970620NI4", "licencia": "UB0N3BE6L", "ruta": "Altotonga y alrededores"},
    {"id": 17, "nombre": "JORGE ALFONSO SERRANO CORTINA (SAN MIGUEL)", "tipo": "Estatal", "rfc": "SECJ9201067D4", "licencia": "UA033PVAN", "ruta": "San Miguel, Tlacolula, El fresno"},
    {"id": 18, "nombre": "JUAN MANUEL GOMEZ ROMANO", "tipo": "Estatal", "rfc": "GORJ770118QN3", "licencia": "UB0CKLQFG", "ruta": "Altotonga y sus alrededores, Veracruz"},
]

UNIDADES_INICIALES_NAUPA = [
    {"id": 101, "categoria": "Pipa grande", "tipo_unidad_sat": "Autotanque (Pipa)", "eco": "005", "placas": "XV0965A", "marca": "CHRYSLER", "capacidad_txt": "12,900 Lts", "capacidad_num": 12900.0, "cant_20": 0, "cant_30": 0, "aseguradora": "Qualitas", "poliza": "7150014122", "serie": "3ALACYCS7ABAS4691", "color": "GRIS", "chofer_asignado": "MARTIN GONZALEZ LEON"},
    {"id": 102, "categoria": "Pipa grande", "tipo_unidad_sat": "Autotanque (Pipa)", "eco": "AT20", "placas": "XX2879A", "marca": "FREIGHTLINER M2 106 35K", "capacidad_txt": "13,900 Lts", "capacidad_num": 13900.0, "cant_20": 0, "cant_30": 0, "aseguradora": "Qualitas", "poliza": "7150014122", "serie": "3ALACYCS6CDBS9001", "color": "GRIS", "chofer_asignado": "MARCO ANTONIO ALVARADO DURAN"},
    {"id": 103, "categoria": "Pipa grande", "tipo_unidad_sat": "Autotanque (Pipa)", "eco": "004", "placas": "18AF4Y", "marca": "FREIGHTLINER M2 106 35K", "capacidad_txt": "24,000 Lts", "capacidad_num": 24000.0, "cant_20": 0, "cant_30": 0, "aseguradora": "Qualitas", "poliza": "7150014491", "serie": "3ALFCYCS6CDBF8855", "color": "GRIS", "chofer_asignado": "ALFONSO GONZALEZ ORTIZ (24,000 LTS)"},
    {"id": 104, "categoria": "Pipa grande", "tipo_unidad_sat": "Autotanque (Pipa)", "eco": "001", "placas": "XF4354B", "marca": "STERLING", "capacidad_txt": "12,900 Lts", "capacidad_num": 12900.0, "cant_20": 0, "cant_30": 0, "aseguradora": "Qualitas", "poliza": "7150015853", "serie": "2FZACHCS46AV28597", "color": "GRIS", "chofer_asignado": "ALFONSO GONZALEZ ORTIZ"},
    {"id": 105, "categoria": "Pipa", "tipo_unidad_sat": "Autotanque (Pipa)", "eco": "23", "placas": "YB8730B", "marca": "CHRYSLER RAM 4000", "capacidad_txt": "4,000 Lts", "capacidad_num": 4000.0, "cant_20": 0, "cant_30": 0, "aseguradora": "Qualitas", "poliza": "7150013987", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "Sin asignar"},
    {"id": 106, "categoria": "Pipa", "tipo_unidad_sat": "Autotanque (Pipa)", "eco": "8", "placas": "XT4418B", "marca": "CHEVROLET SILVERADO", "capacidad_txt": "4,500 Lts", "capacidad_num": 4500.0, "cant_20": 0, "cant_30": 0, "aseguradora": "Qualitas", "poliza": "7150015633", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "Sin asignar"},
    {"id": 107, "categoria": "Pipa", "tipo_unidad_sat": "Autotanque (Pipa)", "eco": "5", "placas": "XF4338B", "marca": "CHRYSLER RAM 4000", "capacidad_txt": "4,000 Lts", "capacidad_num": 4000.0, "cant_20": 0, "cant_30": 0, "aseguradora": "Qualitas", "poliza": "7150013784", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "Sin asignar"},
    {"id": 108, "categoria": "Pipa", "tipo_unidad_sat": "Autotanque (Pipa)", "eco": "10", "placas": "XX9342A", "marca": "CS FORD F-350 CHASIS CABINA", "capacidad_txt": "4,000 Lts", "capacidad_num": 4000.0, "cant_20": 0, "cant_30": 0, "aseguradora": "Qualitas", "poliza": "7150014152", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "Sin asignar"},
    {"id": 109, "categoria": "Pipa", "tipo_unidad_sat": "Autotanque (Pipa)", "eco": "3", "placas": "XP3908B", "marca": "CHRYSLER RAM 4000", "capacidad_txt": "4,000 Lts", "capacidad_num": 4000.0, "cant_20": 0, "cant_30": 0, "aseguradora": "Qualitas", "poliza": "7150015604", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "Sin asignar"},
    {"id": 110, "categoria": "Pipa", "tipo_unidad_sat": "Autotanque (Pipa)", "eco": "S/N", "placas": "XU91794", "marca": "CS FORD F-500 CHASIS CABINA", "capacidad_txt": "4,000 Lts", "capacidad_num": 4000.0, "cant_20": 0, "cant_30": 0, "aseguradora": "Qualitas", "poliza": "7150015083", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "Sin asignar"},
    {"id": 111, "categoria": "Pipa", "tipo_unidad_sat": "Autotanque (Pipa)", "eco": "7", "placas": "YB8729B", "marca": "CHRYSLER RAM 4000", "capacidad_txt": "4,000 Lts", "capacidad_num": 4000.0, "cant_20": 0, "cant_30": 0, "aseguradora": "Qualitas", "poliza": "7150015855", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "Sin asignar"},
    {"id": 112, "categoria": "Pipa", "tipo_unidad_sat": "Autotanque (Pipa)", "eco": "PIPA 30", "placas": "HF7916B", "marca": "CHEVROLET", "capacidad_txt": "4,000 Lts", "capacidad_num": 4000.0, "cant_20": 0, "cant_30": 0, "aseguradora": "Qualitas", "poliza": "7150015000", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "JUAN MANUEL GOMEZ ROMANO"},
    {"id": 113, "categoria": "Cilindrera", "tipo_unidad_sat": "Vehículo Repartidor (Cilindrera)", "eco": "CILINDRERA 7", "placas": "XP4212B", "marca": "TOYOTA HILUX", "capacidad_txt": "19 de 20 kg y 9 de 30 kg", "capacidad_num": 0.0, "cant_20": 19, "cant_30": 9, "aseguradora": "GNP SEGUROS", "poliza": "TFSM0003070351", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "JUAN ADRIAN MOTA MARTINEZ"},
    {"id": 114, "categoria": "Cilindrera", "tipo_unidad_sat": "Vehículo Repartidor (Cilindrera)", "eco": "CILINDRERA 17", "placas": "XP4211B", "marca": "TOYOTA HILUX", "capacidad_txt": "13 de 20 kg y 9 de 30 kg", "capacidad_num": 0.0, "cant_20": 13, "cant_30": 9, "aseguradora": "GNP SEGUROS", "poliza": "TFSM000307346", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "JOSÉ CALIXTO ISAEL MACHUCA ORTEGA"},
    {"id": 115, "categoria": "Cilindrera", "tipo_unidad_sat": "Vehículo Repartidor (Cilindrera)", "eco": "CILINDRERA 3", "placas": "XX2756A", "marca": "TOYOTA HILUX", "capacidad_txt": "17 de 20 kg y 4 de 30 kg", "capacidad_num": 0.0, "cant_20": 17, "cant_30": 4, "aseguradora": "AXA", "poliza": "YBJ006730000", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "SAUL UBIRACI GALLARDO"},
    {"id": 116, "categoria": "Cilindrera", "tipo_unidad_sat": "Vehículo Repartidor (Cilindrera)", "eco": "CILINDRERA 6", "placas": "XX2755A", "marca": "TOYOTA HILUX", "capacidad_txt": "19 de 20 kg y 5 de 30 kg", "capacidad_num": 0.0, "cant_20": 19, "cant_30": 5, "aseguradora": "QUALITAS", "poliza": "7150013591", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "ROSENDO SESENA HERNANDEZ"},
    {"id": 117, "categoria": "Cilindrera", "tipo_unidad_sat": "Vehículo Repartidor (Cilindrera)", "eco": "CILINDRERA 16", "placas": "XH8078B", "marca": "TOYOTA HILUX 2 PUERTAS", "capacidad_txt": "19 de 20 kg y 12 de 30 kg", "capacidad_num": 0.0, "cant_20": 19, "cant_30": 12, "aseguradora": "QUALITAS", "poliza": "7150013816", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "JOSE ARMANDO HERNANDEZ MIRANDA"},
    {"id": 118, "categoria": "Cilindrera", "tipo_unidad_sat": "Vehículo Repartidor (Cilindrera)", "eco": "CILINDRERA 8", "placas": "XH8079B", "marca": "TOYOTA HILUX", "capacidad_txt": "10 de 20 kg y 10 de 30 kg", "capacidad_num": 0.0, "cant_20": 10, "cant_30": 10, "aseguradora": "QUALITAS", "poliza": "7150015084", "serie": "S/N", "color": "BLANCO", "chofer_asignado": "JORGE ALFONSO SERRANO CORTINA (SAN MIGUEL)"},
]

def cargar_naupa_desde_supabase():
    choferes_db = []
    unidades_db = []
    if supabase is not None:
        try:
            res_ch = supabase.table("choferes_naupagas").select("*").order("id", desc=False).execute()
            if res_ch.data and len(res_ch.data) > 0:
                choferes_db = res_ch.data
            else:
                seed_ch = [
                    {
                        "nombre": c["nombre"],
                        "tipo": c.get("tipo", "Estatal"),
                        "rfc": c.get("rfc", ""),
                        "licencia": c.get("licencia", ""),
                        "ruta": c.get("ruta", ""),
                    }
                    for c in CHOFERES_MANTENIDOS_NAUPA
                ]
                ins_ch = supabase.table("choferes_naupagas").insert(seed_ch).execute()
                choferes_db = ins_ch.data if ins_ch.data else [dict(c) for c in CHOFERES_MANTENIDOS_NAUPA]
        except Exception:
            choferes_db = [dict(c) for c in CHOFERES_MANTENIDOS_NAUPA]

        try:
            res_u = supabase.table("unidades_naupagas").select("*").order("id", desc=False).execute()
            if res_u.data and len(res_u.data) > 0:
                unidades_db = res_u.data
            else:
                seed_u = [
                    {
                        "categoria": u.get("categoria", "Pipa"),
                        "tipo_unidad_sat": u.get("tipo_unidad_sat", "Autotanque (Pipa)"),
                        "eco": u.get("eco", "S/N"),
                        "placas": u.get("placas", ""),
                        "marca": u.get("marca", ""),
                        "capacidad_txt": u.get("capacidad_txt", "4,000 Lts"),
                        "capacidad_num": float(u.get("capacidad_num") or 0.0),
                        "cant_20": int(u.get("cant_20") or 0),
                        "cant_30": int(u.get("cant_30") or 0),
                        "aseguradora": u.get("aseguradora", "Qualitas"),
                        "poliza": u.get("poliza", ""),
                        "serie": u.get("serie", "S/N"),
                        "color": u.get("color", "BLANCO"),
                        "chofer_asignado": u.get("chofer_asignado", "Sin asignar"),
                    }
                    for u in UNIDADES_INICIALES_NAUPA
                ]
                ins_u = supabase.table("unidades_naupagas").insert(seed_u).execute()
                unidades_db = ins_u.data if ins_u.data else [dict(u) for u in UNIDADES_INICIALES_NAUPA]
        except Exception:
            unidades_db = [dict(u) for u in UNIDADES_INICIALES_NAUPA]
    else:
        choferes_db = [dict(c) for c in CHOFERES_MANTENIDOS_NAUPA]
        unidades_db = [dict(u) for u in UNIDADES_INICIALES_NAUPA]

    return choferes_db, unidades_db

if "empresa_activa" not in st.session_state:
    st.session_state.empresa_activa = "NAUPAGAS"

empresa_activa = st.session_state.empresa_activa

if f"historial_local_{empresa_activa.lower()}" not in st.session_state:
    st.session_state[f"historial_local_{empresa_activa.lower()}"] = []

if f"folio_local_{empresa_activa.lower()}" not in st.session_state:
    st.session_state[f"folio_local_{empresa_activa.lower()}"] = 109

if "naupa_choferes_p1" not in st.session_state or "naupa_unidades_p1" not in st.session_state:
    ch_init, u_init = cargar_naupa_desde_supabase()
    st.session_state.naupa_choferes_p1 = ch_init
    st.session_state.naupa_unidades_p1 = u_init

def obtener_siguiente_folio_nube():
    tabla_folio = "folios_naupagas" if empresa_activa == "NAUPAGAS" else "folios_econogas"
    if supabase is not None:
        try:
            res = supabase.table(tabla_folio).select("ultimo_folio").eq("id", 1).execute()
            if res.data and len(res.data) > 0:
                ultimo_folio_actual = int(res.data[0]["ultimo_folio"])
                nuevo_folio = ultimo_folio_actual + 1
                supabase.table(tabla_folio).update({"ultimo_folio": nuevo_folio}).eq("id", 1).execute()
                return f"{nuevo_folio:07d}"
        except Exception:
            pass
    st.session_state[f"folio_local_{empresa_activa.lower()}"] += 1
    return f"{st.session_state[f'folio_local_{empresa_activa.lower()}']:07d}"

def guardar_carta_en_nube(datos):
    tabla_cartas = "cartas_naupagas" if empresa_activa == "NAUPAGAS" else "cartas_econogas"
    datos_supabase = {
        "folio": datos.get("folio"),
        "nombre_emisor": datos.get("nombre_emisor"),
        "rfc_emisor": datos.get("rfc_emisor"),
        "num_permiso_sct": datos.get("num_permiso_sct"),
        "nombre_chofer": datos.get("nombre_chofer"),
        "rfc_chofer": datos.get("rfc_chofer"),
        "tipo_licencia": datos.get("tipo_licencia"),
        "num_licencia": datos.get("num_licencia"),
        "tipo_unidad": datos.get("tipo_unidad"),
        "eco_unidad": datos.get("eco_unidad"),
        "placas": datos.get("placas"),
        "marca_modelo": datos.get("marca_modelo"),
        "capacidad": datos.get("capacidad"),
        "aseguradora": datos.get("aseguradora"),
        "num_poliza": datos.get("num_poliza"),
        "rfc_origen": datos.get("rfc_origen"),
        "nombre_origen": datos.get("nombre_origen"),
        "fecha_salida": datos.get("fecha_salida"),
        "dir_origen": datos.get("dir_origen"),
        "rfc_destino": datos.get("rfc_destino"),
        "nombre_destino": datos.get("nombre_destino"),
        "fecha_llegada": datos.get("fecha_llegada"),
        "dir_destino": datos.get("dir_destino"),
        "cantidad_mercancia": datos.get("cantidad_mercancia"),
        "clave_unidad_sat": datos.get("clave_unidad_sat"),
        "desc_mercancia": datos.get("desc_mercancia"),
        "clave_prod_sat": datos.get("clave_prod_sat"),
        "peso_mercancia": datos.get("peso_mercancia"),
        "fecha_registro": datos.get("fecha_registro")
    }
    if supabase is not None:
        try:
            supabase.table(tabla_cartas).insert(datos_supabase).execute()
        except Exception as e:
            st.error(f"Error al guardar en Supabase: {e}")
            return False
    st.session_state[f"historial_local_{empresa_activa.lower()}"].insert(0, datos)
    return True

def cargar_historial_nube():
    tabla_cartas = "cartas_naupagas" if empresa_activa == "NAUPAGAS" else "cartas_econogas"
    cartas_nube = []
    series_mapeo_fijo = {
        "ALFONSO GONZALEZ ORTIZ": "2FZACHCS46AV28597",
        "MARTIN GONZALEZ LEON": "3ALACYCS7ABAS4691",
        "MARCO ANTONIO ALVARADO DURAN": "3ALACYCS6CDBS9001",
        "ALFONSO GONZALEZ ORTIZ (24,000 LTS)": "3ALFCYCS6CDBF8855"
    }
    if supabase is not None:
        try:
            response = supabase.table(tabla_cartas).select("*").order("id", desc=True).execute()
            if response.data:
                for row in response.data:
                    nom_ch = row.get("nombre_chofer", "")
                    if nom_ch in series_mapeo_fijo:
                        row["serie"] = series_mapeo_fijo[nom_ch]
                    elif not row.get("serie") or row.get("serie") == "S/N":
                        row["serie"] = "S/N"
                    row["color"] = "GRIS"
                    cartas_nube.append(row)
        except Exception:
            pass
    existente_folios = {c.get("folio") for c in cartas_nube}
    combinado = cartas_nube.copy()
    for local_item in st.session_state[f"historial_local_{empresa_activa.lower()}"]:
        if local_item.get("folio") not in existente_folios:
            combinado.insert(0, local_item)
    return combinado

def eliminar_carta_nube(carta_id):
    tabla_cartas = "cartas_naupagas" if empresa_activa == "NAUPAGAS" else "cartas_econogas"
    if supabase is not None and carta_id is not None:
        try:
            supabase.table(tabla_cartas).delete().eq("id", carta_id).execute()
        except Exception:
            pass
    st.session_state[f"historial_local_{empresa_activa.lower()}"] = [
        c for c in st.session_state[f"historial_local_{empresa_activa.lower()}"]
        if c.get("id") != carta_id and c.get("folio") != carta_id
    ]
    return True

def eliminar_cartas_lote_nube(cartas_a_borrar):
    tabla_cartas = "cartas_naupagas" if empresa_activa == "NAUPAGAS" else "cartas_econogas"
    ids_validos = [c.get("id") for c in cartas_a_borrar if c.get("id") is not None]
    folios_locales = {c.get("folio") for c in cartas_a_borrar if c.get("folio")}

    if supabase is not None and ids_validos:
        try:
            supabase.table(tabla_cartas).delete().in_("id", ids_validos).execute()
        except Exception as e:
            st.error(f"Error al eliminar en lote en Supabase: {e}")
            return False

    st.session_state[f"historial_local_{empresa_activa.lower()}"] = [
        c for c in st.session_state[f"historial_local_{empresa_activa.lower()}"]
        if c.get("id") not in ids_validos and c.get("folio") not in folios_locales
    ]
    return True

def cargar_catalogo_nube():
    if empresa_activa == "NAUPAGAS":
        choferes = st.session_state.naupa_choferes_p1
        unidades = st.session_state.naupa_unidades_p1
        mapa_ch = {c["nombre"]: c for c in choferes}
        registros = []
        for u in unidades:
            ch_nom = u.get("chofer_asignado") or "Sin asignar"
            ch = mapa_ch.get(ch_nom, {})
            registros.append({
                "id": u.get("id"),
                "unidad_id": u.get("id"),
                "categoria": u.get("categoria", "Pipa"),
                "chofer_asignado": ch_nom,
                "nombre": ch_nom if ch_nom != "Sin asignar" else f"SIN ASIGNAR ({u.get('eco', 'S/N')} - {u.get('placas', 'S/P')})",
                "tipo": ch.get("tipo", "Estatal"),
                "rfc": ch.get("rfc", ""),
                "licencia": ch.get("licencia", ""),
                "ruta": ch.get("ruta", ""),
                "tipo_unidad_sat": u.get("tipo_unidad_sat", "Autotanque (Pipa)"),
                "marca": u.get("marca", ""),
                "eco": u.get("eco", ""),
                "capacidad_txt": u.get("capacidad_txt", "4,000 Lts"),
                "capacidad_num": float(u.get("capacidad_num") or 0.0),
                "cant_20": int(u.get("cant_20") or 0),
                "cant_30": int(u.get("cant_30") or 0),
                "placas": u.get("placas", ""),
                "aseguradora": u.get("aseguradora", "Qualitas"),
                "poliza": u.get("poliza", ""),
                "serie": u.get("serie", "S/N"),
                "color": u.get("color", "BLANCO"),
            })
        return registros

    tabla_cat = "catalogo_choferes_econogas"
    if supabase is not None:
        try:
            response = supabase.table(tabla_cat).select("*").order("id", desc=False).execute()
            if response.data is not None and len(response.data) > 0:
                return response.data
        except Exception:
            pass
    return DEFAULT_CATALOGO_ECONO

def guardar_chofer_nube(datos):
    if empresa_activa == "NAUPAGAS":
        payload = {
            "nombre": datos.get("nombre", "").strip().upper(),
            "tipo": datos.get("tipo", "Estatal"),
            "rfc": datos.get("rfc", "").strip().upper(),
            "licencia": datos.get("licencia", "").strip().upper(),
            "ruta": datos.get("ruta", "").strip(),
        }
        if supabase is not None:
            try:
                res = supabase.table("choferes_naupagas").insert(payload).execute()
                if res.data:
                    st.session_state.naupa_choferes_p1.append(res.data[0])
                    return True
            except Exception:
                pass
        nuevo_id = max([int(c.get("id") or 0) for c in st.session_state.naupa_choferes_p1] + [0]) + 1
        payload["id"] = nuevo_id
        st.session_state.naupa_choferes_p1.append(payload)
        return True

    tabla_cat = "catalogo_choferes_econogas"
    if supabase is not None:
        try:
            supabase.table(tabla_cat).insert(datos).execute()
            return True
        except Exception as e:
            st.error(f"Error al guardar en Supabase: {e}")
            return False
    return False

def actualizar_chofer_nube(chofer_id, datos):
    if empresa_activa == "NAUPAGAS":
        payload = {
            "nombre": datos.get("nombre", "").strip().upper(),
            "tipo": datos.get("tipo", "Estatal"),
            "rfc": datos.get("rfc", "").strip().upper(),
            "licencia": datos.get("licencia", "").strip().upper(),
            "ruta": datos.get("ruta", "").strip(),
        }
        if supabase is not None:
            try:
                supabase.table("choferes_naupagas").update(payload).eq("id", chofer_id).execute()
            except Exception:
                pass
        for c in st.session_state.naupa_choferes_p1:
            if c.get("id") == chofer_id:
                nombre_anterior = c.get("nombre")
                c.update(payload)
                if nombre_anterior and nombre_anterior != payload["nombre"]:
                    for u in st.session_state.naupa_unidades_p1:
                        if u.get("chofer_asignado") == nombre_anterior:
                            u["chofer_asignado"] = payload["nombre"]
                            if supabase is not None:
                                try:
                                    supabase.table("unidades_naupagas").update(
                                        {"chofer_asignado": payload["nombre"]}
                                    ).eq("id", u["id"]).execute()
                                except Exception:
                                    pass
                return True
        return False

    tabla_cat = "catalogo_choferes_econogas"
    if supabase is not None:
        try:
            if chofer_id is not None:
                res = supabase.table(tabla_cat).update(datos).eq("id", chofer_id).execute()
            else:
                res = supabase.table(tabla_cat).update(datos).eq("nombre", datos.get("nombre")).execute()
            if res.data and len(res.data) > 0:
                return True
        except Exception as e:
            st.error(f"Error al actualizar en Supabase: {e}")
            return False
    return False

def eliminar_chofer_nube(chofer_id):
    if empresa_activa == "NAUPAGAS":
        if supabase is not None:
            try:
                supabase.table("choferes_naupagas").delete().eq("id", chofer_id).execute()
            except Exception:
                pass
        eliminado = None
        restantes = []
        for c in st.session_state.naupa_choferes_p1:
            if c.get("id") == chofer_id or c.get("nombre") == chofer_id:
                eliminado = c.get("nombre")
            else:
                restantes.append(c)
        st.session_state.naupa_choferes_p1 = restantes
        if eliminado:
            for u in st.session_state.naupa_unidades_p1:
                if u.get("chofer_asignado") == eliminado:
                    u["chofer_asignado"] = "Sin asignar"
                    if supabase is not None:
                        try:
                            supabase.table("unidades_naupagas").update(
                                {"chofer_asignado": "Sin asignar"}
                            ).eq("id", u["id"]).execute()
                        except Exception:
                            pass
        return True

    tabla_cat = "catalogo_choferes_econogas"
    if supabase is not None:
        try:
            if isinstance(chofer_id, int):
                supabase.table(tabla_cat).delete().eq("id", chofer_id).execute()
            else:
                supabase.table(tabla_cat).delete().eq("nombre", chofer_id).execute()
            return True
        except Exception as e:
            st.error(f"Error al eliminar en Supabase: {e}")
            return False
    return False

def guardar_unidad_naupa(datos):
    registro = dict(datos)
    registro.setdefault("chofer_asignado", "Sin asignar")
    if supabase is not None:
        try:
            res = supabase.table("unidades_naupagas").insert(registro).execute()
            if res.data:
                st.session_state.naupa_unidades_p1.append(res.data[0])
                return True
        except Exception:
            pass
    nuevo_id = max([int(u.get("id") or 100) for u in st.session_state.naupa_unidades_p1] + [100]) + 1
    registro["id"] = nuevo_id
    st.session_state.naupa_unidades_p1.append(registro)
    return True

def actualizar_unidad_naupa(unidad_id, datos):
    if supabase is not None:
        try:
            supabase.table("unidades_naupagas").update(datos).eq("id", unidad_id).execute()
        except Exception:
            pass
    for u in st.session_state.naupa_unidades_p1:
        if u.get("id") == unidad_id:
            u.update(datos)
            return True
    return False

def eliminar_unidad_naupa(unidad_id):
    if supabase is not None:
        try:
            supabase.table("unidades_naupagas").delete().eq("id", unidad_id).execute()
        except Exception:
            pass
    st.session_state.naupa_unidades_p1 = [
        u for u in st.session_state.naupa_unidades_p1 if u.get("id") != unidad_id
    ]
    return True

auth_key = f"auth_{empresa_activa.lower()}"
if auth_key not in st.session_state:
    st.session_state[auth_key] = False

CATALOGO_LOCAL_CP = {
    "91400": {"colonia": "Perote Centro", "municipio": "Perote", "estado": "Veracruz", "pais": "México"},
    "91282": {"colonia": "El Limon", "municipio": "Perote", "estado": "Veracruz Llave", "pais": "México"},
    "91000": {"colonia": "Xalapa Enríquez Centro", "municipio": "Xalapa", "estado": "Veracruz", "pais": "México"},
    "72000": {"colonia": "Puebla Centro", "municipio": "Puebla", "estado": "Puebla", "pais": "México"}
}

@st.cache_data(show_spinner=False)
def consultar_cp_mexico(cp):
    cp = str(cp).strip()
    if not cp or len(cp) != 5 or not cp.isdigit():
        return {"colonia": "", "municipio": "", "estado": "", "pais": "México"}
    if cp in CATALOGO_LOCAL_CP:
        return CATALOGO_LOCAL_CP[cp]
    try:
        url = f"https://api.zippopotam.us/MX/{cp}"
        resp = requests.get(url, timeout=3.0)
        if resp.status_code == 200:
            data = resp.json()
            places = data.get("places", [])
            if places:
                colonia = places[0].get("place name", "")
                estado = places[0].get("state", "")
                return {"colonia": colonia, "municipio": estado, "estado": estado, "pais": "México"}
    except Exception:
        pass
    return {"colonia": "", "municipio": "", "estado": "", "pais": "México"}

def safe_str(val):
    if val is None:
        return ""
    texto = str(val).replace("–", "-").replace("—", "-")
    return texto.encode("latin-1", "replace").decode("latin-1")

def limpiar_segmento_archivo(valor, fallback="S_N"):
    texto = " ".join(str(valor or "").strip().split())
    for ch_bad in ["/", "\\", ":", "*", "?", '"', "<", ">", "|"]:
        texto = texto.replace(ch_bad, "")
    texto = texto.replace(" ", "_")
    return texto or fallback

def generar_qr_tempfile(contenido):
    if not QRCODE_DISPONIBLE:
        return None
    try:
        qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=3, border=1)
        qr.add_data(contenido)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        img.save(tmp.name, format="PNG")
        tmp.close()
        return tmp.name
    except Exception:
        return None

def generar_pdf(d):
    qr_path = None
    try:
        pdf = FPDF(orientation="P", unit="mm", format="A4")
        pdf.add_page()

        if empresa_activa == "ECONOGAS":
            if os.path.exists("logo.jpg"):
                try: pdf.image("logo.jpg", 12, 8, 30)
                except: pass
            if os.path.exists("logo_econogas.jpg"):
                try: pdf.image("logo_econogas.jpg", 168, 8, 30)
                except: pass
            razon_social = "ECONOGAS S.A. DE C.V."
        else:
            if os.path.exists("logo.jpg"):
                try: pdf.image("logo.jpg", 10, 8, 38)
                except: pass
            razon_social = "NAUPAGAS S.A. DE C.V."

        pdf.set_font("helvetica", "B", 14)
        pdf.cell(0, 8, safe_str(razon_social), align="C", ln=True)
        pdf.set_font("helvetica", "B", 11)
        pdf.cell(0, 6, safe_str("CARTA PORTE"), align="C", ln=True)
        pdf.set_font("helvetica", "", 8)
        folio_val = d.get("folio", "0000001")
        pdf.cell(0, 5, safe_str(f"FOLIO: {folio_val}"), align="C", ln=True)
        pdf.ln(4)

        def seccion_pdf(titulo):
            pdf.set_fill_color(220, 225, 230)
            pdf.set_font("helvetica", "B", 9)
            pdf.cell(0, 6, safe_str(f"  {titulo}"), fill=True, ln=True)
            pdf.ln(2)

        seccion_pdf("1. DATOS DEL EMISOR Y PERMISO DE DISTRIBUCIÓN")
        pdf.set_font("helvetica", "", 8)
        pdf.cell(95, 5, safe_str(f"Empresa / Razón Social: {d.get('nombre_emisor', '')}"), ln=0)
        pdf.cell(95, 5, safe_str(f"RFC Emisor: {d.get('rfc_emisor', '')}"), ln=1)
        pdf.cell(0, 5, safe_str(f"Permiso Distribución Gas LP: {d.get('num_permiso_sct', '')}"), ln=1)
        pdf.ln(3)

        seccion_pdf("2. DATOS DEL OPERADOR / CHOFER (FIGURA TRANSPORTE)")
        pdf.set_font("helvetica", "", 8)
        pdf.cell(95, 5, safe_str(f"Chofer: {d.get('nombre_chofer', '')}"), ln=0)
        pdf.cell(95, 5, safe_str(f"RFC Chofer: {d.get('rfc_chofer', '')}"), ln=1)
        pdf.cell(95, 5, safe_str(f"Tipo de Licencia: {d.get('tipo_licencia', '')}"), ln=0)
        pdf.cell(95, 5, safe_str(f"Número de Licencia: {d.get('num_licencia', '')}"), ln=1)
        pdf.ln(3)

        seccion_pdf("3. DATOS DE LA UNIDAD Y SEGURO DE RESPONSABILIDAD")
        pdf.set_font("helvetica", "", 8)
        pdf.cell(95, 5, safe_str(f"Unidad: {d.get('tipo_unidad', '')} - Eco: {d.get('eco_unidad', '')}"), ln=0)
        pdf.cell(95, 5, safe_str(f"Placas: {d.get('placas', '')}"), ln=1)

        cap_pdf = str(d.get("capacidad", "") or "").strip()
        es_cilindrera_pdf = "cilindrera" in str(d.get("tipo_unidad", "")).lower() or "kg" in cap_pdf.lower()
        if cap_pdf and not es_cilindrera_pdf:
            marca_line = f"Marca/Modelo: {d.get('marca_modelo', '')} (Cap: {cap_pdf})"
        else:
            marca_line = f"Marca/Modelo: {d.get('marca_modelo', '')}"
        pdf.cell(95, 5, safe_str(marca_line), ln=0)
        pdf.cell(95, 5, safe_str(f"Aseguradora: {d.get('aseguradora', '')} | Póliza: {d.get('num_poliza', '')}"), ln=1)
        pdf.ln(3)

        seccion_pdf("4. RUTA DE TRÁNSITO (ORIGEN Y DESTINO)")
        pdf.set_font("helvetica", "B", 8)
        pdf.cell(18, 5, safe_str("ORIGEN:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.cell(100, 5, safe_str(f"{d.get('nombre_origen', '')}"), ln=0)
        pdf.set_font("helvetica", "B", 8)
        pdf.cell(12, 5, safe_str("RFC:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.cell(0, 5, safe_str(f"{d.get('rfc_origen', '')}"), ln=1)

        pdf.set_font("helvetica", "B", 8)
        pdf.cell(28, 5, safe_str("Fecha de Salida:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.cell(0, 5, safe_str(f"{d.get('fecha_salida', '')}"), ln=1)

        pdf.set_font("helvetica", "B", 8)
        pdf.cell(18, 5, safe_str("Dirección:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.multi_cell(0, 5, safe_str(f"{d.get('dir_origen', '')}"))
        pdf.ln(2)

        seccion_pdf("5. DESTINO")
        pdf.set_font("helvetica", "B", 8)
        pdf.cell(18, 5, safe_str("DESTINO:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.cell(100, 5, safe_str(f"{d.get('nombre_destino', '')}"), ln=0)
        pdf.set_font("helvetica", "B", 8)
        pdf.cell(12, 5, safe_str("RFC:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        rfc_dest_val = d.get("rfc_destino", "") if str(d.get("rfc_destino", "")).strip() else "XAXX010101000"
        pdf.cell(0, 5, safe_str(f"{rfc_dest_val}"), ln=1)

        pdf.set_font("helvetica", "B", 8)
        pdf.cell(28, 5, safe_str("Llegada Estimada:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.cell(0, 5, safe_str(f"{d.get('fecha_llegada', '')}"), ln=1)

        pdf.set_font("helvetica", "B", 8)
        pdf.cell(18, 5, safe_str("Dirección:"), ln=0)
        pdf.set_font("helvetica", "", 8)
        pdf.multi_cell(0, 5, safe_str(f"{d.get('dir_destino', '')}"))
        pdf.ln(3)

        seccion_pdf("6. DESCRIPCIÓN Y CLAVES DE LA MERCANCÍA")
        pdf.set_font("helvetica", "", 8)
        pdf.cell(0, 5, safe_str(f"Producto: {d.get('desc_mercancia', '')} | Clave SAT: {d.get('clave_prod_sat', '')}"), ln=1)
        peso_val = d.get("peso_mercancia", "")
        if peso_val and peso_val != "N/A":
            pdf.cell(95, 5, safe_str(f"Cantidad: {d.get('cantidad_mercancia', '')} ({d.get('clave_unidad_sat', '')})"), ln=0)
            pdf.cell(95, 5, safe_str(f"Peso Total: {peso_val}"), ln=1)
        else:
            pdf.cell(0, 5, safe_str(f"Cantidad: {d.get('cantidad_mercancia', '')} ({d.get('clave_unidad_sat', '')})"), ln=1)
        pdf.ln(4)

        seccion_pdf("7. VALIDACIÓN Y VERIFICACIÓN OPERATIVA")
        enlace_qr = "https://l1nq.com/3aqpov5"
        qr_path = generar_qr_tempfile(enlace_qr)
        y_inicial = pdf.get_y()
        if qr_path and os.path.exists(qr_path):
            try: pdf.image(qr_path, x=15, y=y_inicial, w=38)
            except: pass
            pdf.set_x(56)
            pdf.set_font("helvetica", "B", 8)
            pdf.cell(0, 4, safe_str(f"Folio: {folio_val}"), ln=1)
            pdf.set_x(56)
            pdf.set_font("helvetica", "", 7)
            pdf.cell(0, 4, safe_str("Estatus de Verificación: ACCESO AL PORTAL DE CONSULTA"), ln=1)
            pdf.set_x(56)
            pdf.cell(0, 4, safe_str(f"Permiso Distribución Gas LP: {d.get('num_permiso_sct', '')}"), ln=1)
            pdf.set_x(56)
            pdf.multi_cell(0, 4, safe_str("Este documento ampara el traslado operado con las especificaciones técnicas requeridas."))

        y_actual = pdf.get_y()
        y_limite_qr = y_inicial + 40
        if y_actual < y_limite_qr:
            pdf.set_y(y_limite_qr)

        pdf.ln(4)
        pdf.set_font("helvetica", "B", 8)
        pdf.multi_cell(0, 4, safe_str("SI USTED TIENE UNA DUDA O PREGUNTA SOBRE ESTA CARTA PORTE, FAVOR DE CONTACTARNOS AL NÚMERO 282 - 103 - 3534"), align="C")

        out = pdf.output(dest="S")
        return out.encode("latin-1") if isinstance(out, str) else bytes(out)
    except Exception as e:
        pdf_err = FPDF()
        pdf_err.add_page()
        pdf_err.set_font("helvetica", "B", 12)
        pdf_err.cell(0, 10, safe_str(f"Error tecnico PDF: {str(e)[:45]}"), ln=True)
        out_err = pdf_err.output(dest="S")
        return out_err.encode("latin-1") if isinstance(out_err, str) else bytes(out_err)
    finally:
        if qr_path and os.path.exists(qr_path):
            try: os.remove(qr_path)
            except: pass

def generar_hoja_traslado_pdf(d):
    try:
        pdf = FPDF(orientation="P", unit="mm", format="A4")
        pdf.add_page()
        if os.path.exists("logo.jpg"):
            try: pdf.image("logo.jpg", x=135, y=8, w=65)
            except: pass

        pdf.set_y(38)
        pdf.set_font("helvetica", "B", 9)
        meses_es = {
            "01": "enero", "02": "febrero", "03": "marzo", "04": "abril",
            "05": "mayo", "06": "junio", "07": "julio", "08": "agosto",
            "09": "septiembre", "10": "octubre", "11": "noviembre", "12": "diciembre"
        }
        f_salida_str = d.get("fecha_salida", "") or d.get("fecha_registro", "")
        try:
            fecha_parte = f_salida_str.split()[0]
            dia, mes, anio = fecha_parte.split("/")
            fecha_formal = f"{int(dia)} de {meses_es.get(mes, 'noviembre')} de {anio}"
        except Exception:
            fecha_formal = "4 de noviembre de 2026"

        pdf.cell(0, 6, safe_str(f"TOTALCO, VER., A {fecha_formal.upper()}"), align="R", ln=True)
        pdf.ln(12)

        pdf.set_font("helvetica", "", 10)
        litros_txt = d.get("cantidad_mercancia", "6,950 LITROS")
        marca_unidad = d.get("marca_modelo", "FREIGHTLINER")
        capacidad_unidad = d.get("capacidad", "13,900 LTS.")
        placas_unidad = d.get("placas", "XX-2879-A")
        mapa_series_fijas = {
            "ALFONSO GONZALEZ ORTIZ": "2FZACHCS46AV28597",
            "MARTIN GONZALEZ LEON": "3ALACYCS7ABAS4691",
            "MARCO ANTONIO ALVARADO DURAN": "3ALACYCS6CDBS9001",
            "ALFONSO GONZALEZ ORTIZ (24,000 LTS)": "3ALFCYCS6CDBF8855"
        }
        chofer_unidad = d.get("nombre_chofer", "")
        serie_unidad = mapa_series_fijas.get(chofer_unidad, d.get("serie") or d.get("serie_unidad") or "S/N")
        color_unidad = d.get("color") or "GRIS"
        destino_unidad = d.get("dir_destino", "") or d.get("nombre_destino", "GUADALUPE VICTORIA, PUEBLA")

        texto_traslado = (
            f"TRASLADO DE {litros_txt} DE GAS L.P., SALIENDO DE LA PLANTA DENOMINADA NAUPA "
            f"GAS S.A DE C.V., UBICADA EN LA CARRETERA FEDERAL MEXICO - VERACRUZ KM. 92.8 DE LA "
            f"COMUNIDAD DE TOTALCO, PERTENECIENTE AL MUNICIPIO DE PEROTE, VER. TRANSPORTADO POR "
            f"EL AUTOTANQUE MARCA {marca_unidad}, CON CAPACIDAD DE {capacidad_unidad} CON NUMERO DE PLACAS "
            f"{placas_unidad} COLOR {color_unidad}, SERIE {serie_unidad}, OPERADOR DE LA UNIDAD {chofer_unidad} "
            f"CON DESTINO A {destino_unidad}."
        )
        pdf.multi_cell(0, 7, safe_str(texto_traslado), align="J")
        pdf.ln(45)

        pdf.set_font("helvetica", "B", 10)
        pdf.cell(0, 6, safe_str("ATENTAMENTE"), align="C", ln=True)
        pdf.ln(18)
        pdf.cell(0, 6, safe_str("__________________________________________________"), align="C", ln=True)
        pdf.cell(0, 6, safe_str("GERENTE GENERAL"), align="C", ln=True)
        pdf.set_font("helvetica", "B", 11)
        pdf.cell(0, 6, safe_str("JOSE GUADALUPE MARTINEZ ORTIZ"), align="C", ln=True)

        out = pdf.output(dest="S")
        return out.encode("latin-1") if isinstance(out, str) else bytes(out)
    except Exception as e:
        pdf_err = FPDF()
        pdf_err.add_page()
        pdf_err.set_font("helvetica", "B", 12)
        pdf_err.cell(0, 10, safe_str(f"Error tecnico Hoja Traslado: {str(e)[:45]}"), ln=True)
        out_err = pdf_err.output(dest="S")
        return out_err.encode("latin-1") if isinstance(out_err, str) else bytes(out_err)

def unir_pdfs_lote(lista_pdfs):
    writer = PdfWriter()
    for pdf_bytes in lista_pdfs:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages:
            writer.add_page(page)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()

logo_naupa_path = "logo.jpg" if os.path.exists("logo.jpg") else "logo.png"
logo_econo_path = "logo_econogas.jpg" if os.path.exists("logo_econogas.jpg") else "logo_econogas.png"

with st.sidebar:
    st.markdown("### Seleccion de Empresa")
    st.caption("Cambie de entorno operativo:")

    col_n1, col_n2 = st.columns([1.2, 3])
    with col_n1:
        if os.path.exists(logo_naupa_path):
            st.image(logo_naupa_path, width=65)
    with col_n2:
        if st.button("NAUPAGAS", key="btn_naupagas", use_container_width=True, type="primary" if empresa_activa == "NAUPAGAS" else "secondary"):
            if empresa_activa != "NAUPAGAS":
                st.session_state.empresa_activa = "NAUPAGAS"
                st.session_state["auth_naupagas"] = False
                st.rerun()

    st.markdown("---")

    col_e1, col_e2 = st.columns([1.2, 3])
    with col_e1:
        if os.path.exists(logo_econo_path):
            st.image(logo_econo_path, width=65)
    with col_e2:
        if st.button("ECONOGAS", key="btn_econogas", use_container_width=True, type="primary" if empresa_activa == "ECONOGAS" else "secondary"):
            if empresa_activa != "ECONOGAS":
                st.session_state.empresa_activa = "ECONOGAS"
                st.session_state["auth_econogas"] = False
                st.rerun()

    st.markdown("---")

    if st.session_state[auth_key]:
        st.markdown(f"### Menu {empresa_activa}")
        menu_opciones = (
            ["Nueva Carta Porte", "Historial de Documentos", "Catalogo"]
            if empresa_activa == "NAUPAGAS"
            else ["Nueva Carta Porte", "Historial de Documentos", "Administrar Catalogo"]
        )
        accion = st.radio("Selecciona una opcion:", menu_opciones)
        st.markdown("---")
        if st.button("Cerrar Sesion", key="btn_cerrar_sesion", use_container_width=True):
            st.session_state[auth_key] = False
            st.rerun()
    else:
        accion = None

if not st.session_state[auth_key]:
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        logo_activo = logo_naupa_path if empresa_activa == "NAUPAGAS" else logo_econo_path
        if os.path.exists(logo_activo):
            st.image(logo_activo, use_container_width=True)
    st.markdown(f"<h2 style='text-align: center; color: #004080;'>{empresa_activa} S.A. DE C.V.</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: gray;'>Modulo de Generacion de Carta Porte</p>", unsafe_allow_html=True)
    col_a1, col_a2, col_a3 = st.columns([1, 1.2, 1])
    with col_a2:
        pass_input = st.text_input("Contrasena de Acceso", type="password")
        if st.button("Ingresar al Modulo", key="btn_ingresar_modulo", type="primary", use_container_width=True):
            if pass_input == PASSWORDS.get(empresa_activa):
                st.session_state[auth_key] = True
                st.rerun()
            else:
                st.error("Contrasena incorrecta.")
    st.stop()

ahora_mx = datetime.now(ZoneInfo("America/Mexico_City"))
CATALOGO_CHOFERES_ACTIVO = cargar_catalogo_nube()

if accion == "Nueva Carta Porte":
    st.title(f"{empresa_activa} - Generador de Carta Porte")
    st.write("Complete los campos oficiales requeridos para el transito seguro de la unidad.")

    with st.expander("Generar Cartas Porte Masivas", expanded=False):
        opciones_masivas = {}
        for c in CATALOGO_CHOFERES_ACTIVO:
            etiqueta = f"{str(c.get('placas', 'S/P')).strip().upper()} - {c.get('nombre', '').strip()}"
            opciones_masivas[etiqueta] = c

        seleccion_masiva = st.multiselect(
            "Selecciona los registros (PLACA - chofer / estado):",
            options=list(opciones_masivas.keys()),
            key=f"ms_choferes_{empresa_activa}",
        )
        col_mf1, col_mf2, col_mf3, col_mf4 = st.columns(4)
        with col_mf1:
            m_fecha_salida = st.date_input("Fecha de Salida", value=ahora_mx.date(), key="m_f_sal")
        with col_mf2:
            m_hora_salida = st.text_input("Hora Salida (HH:MM)", value="07:00", key="m_h_sal")
        with col_mf3:
            m_fecha_llegada = st.date_input("Fecha Llegada", value=ahora_mx.date(), key="m_f_lleg")
        with col_mf4:
            m_hora_llegada = st.text_input("Hora Llegada (HH:MM)", value="18:00", key="m_h_lleg")

        modo_prueba_lote = st.checkbox(
            "Modo prueba (no guarda en Supabase ni avanza folios)",
            value=True,
            key=f"chk_prueba_{empresa_activa}",
        )

        if st.button("Generar varios", key="btn_generar_varios", type="primary", use_container_width=True):
            if not PYPDF_DISPONIBLE:
                st.error("Falta instalar pypdf en el entorno o requirements.txt.")
            elif not seleccion_masiva:
                st.warning("Selecciona al menos un registro.")
            else:
                pdfs_lote = []
                archivos_lote = []
                folios_ok = []
                rfc_emisor_m = "NGA1608221S4" if empresa_activa == "NAUPAGAS" else "ECO1608221S4"
                dir_origen_m = "CARRETERA FEDERAL MÉXICO - VERACRUZ KM. 92.8, Col. El Limon, C.P. 91282, Perote, Veracruz Llave"

                for idx_p, etiqueta in enumerate(seleccion_masiva, start=1):
                    ch = opciones_masivas[etiqueta]
                    folio_m = f"PRUEBA-{idx_p:03d}" if modo_prueba_lote else obtener_siguiente_folio_nube()
                    nombre_ch = ch.get("nombre", "")
                    tipo_u = ch.get("tipo_unidad_sat", "Autotanque (Pipa)")
                    eco_u = str(ch.get("eco") or "S/N").strip().upper()
                    placas_u = str(ch.get("placas") or "S/P").strip().upper()
                    es_pipa_grande = es_pipa_grande_naupa(empresa_activa, eco_u, placas_u)
                    dir_destino_m = resolver_destino_masivo(empresa_activa, ch)

                    if tipo_u == "Autotanque (Pipa)":
                        cap_num = float(ch.get("capacidad_num") or 0.0)
                        if es_pipa_grande:
                            pct_u = 70.0
                            volumen_lote = cap_num * (pct_u / 100.0)
                        elif cap_num == 4500.0:
                            pct_u = 60.0
                            volumen_lote = cap_num * (pct_u / 100.0)
                        else:
                            volumen_lote = 2800.0
                            pct_u = (volumen_lote / cap_num * 100.0) if cap_num > 0 else 0.0
                        cant_txt = f"{volumen_lote:,.2f} Litros (Porcentaje: {pct_u:.2f}%)"
                        unidad_sat, peso_txt, desc_m = "LTR - Litros", "N/A", "Gas Licuado de Petróleo (Gas LP)"
                    else:
                        c20, c30 = int(ch.get("cant_20") or 0), int(ch.get("cant_30") or 0)
                        cant_txt = f"{c20 + c30} Piezas ({c20} de 20kg, {c30} de 30kg)"
                        unidad_sat, peso_txt, desc_m = "H87 - Pieza", f"{(c20 * 20.0) + (c30 * 30.0):,.2f} KG", "Gas Licuado de Petróleo (Gas LP en Cilindros)"

                    carta_m = {
                        "folio": folio_m,
                        "nombre_emisor": f"{empresa_activa} S.A. de C.V.",
                        "rfc_emisor": rfc_emisor_m,
                        "num_permiso_sct": "LP/20474/DIST/PLA/2017",
                        "nombre_chofer": nombre_ch,
                        "rfc_chofer": ch.get("rfc", ""),
                        "tipo_licencia": ch.get("tipo", ""),
                        "num_licencia": ch.get("licencia", ""),
                        "tipo_unidad": tipo_u,
                        "eco_unidad": eco_u,
                        "placas": placas_u,
                        "marca_modelo": ch.get("marca", ""),
                        "capacidad": ch.get("capacidad_txt", ""),
                        "aseguradora": ch.get("aseguradora", ""),
                        "num_poliza": ch.get("poliza", ""),
                        "rfc_origen": rfc_emisor_m,
                        "nombre_origen": empresa_activa,
                        "fecha_salida": f"{m_fecha_salida.strftime('%d/%m/%Y')} {m_hora_salida}",
                        "dir_origen": dir_origen_m,
                        "rfc_destino": "",
                        "nombre_destino": "Varios clientes",
                        "fecha_llegada": f"{m_fecha_llegada.strftime('%d/%m/%Y')} {m_hora_llegada}",
                        "dir_destino": dir_destino_m,
                        "cantidad_mercancia": cant_txt,
                        "clave_unidad_sat": unidad_sat,
                        "desc_mercancia": desc_m,
                        "clave_prod_sat": "15111510 (Gas LP)",
                        "peso_mercancia": peso_txt,
                        "fecha_registro": ahora_mx.strftime("%d/%m/%Y %H:%M"),
                        "serie": ch.get("serie") or "S/N",
                        "color": ch.get("color") or "GRIS",
                    }

                    guardado_ok = True if modo_prueba_lote else guardar_carta_en_nube(carta_m)
                    if guardado_ok:
                        folio_limpio = limpiar_segmento_archivo(folio_m, "0000001")
                        placa_limpia = limpiar_segmento_archivo(placas_u, "S_P")
                        nombre_limpio = limpiar_segmento_archivo(nombre_ch, "OPERADOR")
                        pdf_cp = generar_pdf(carta_m)
                        pdfs_lote.append(pdf_cp)
                        archivos_lote.append((f"Folio_{folio_limpio}_{placa_limpia}_{nombre_limpio}.pdf", pdf_cp))
                        if es_pipa_grande:
                            pdf_tr = generar_hoja_traslado_pdf(carta_m)
                            pdfs_lote.append(pdf_tr)
                            archivos_lote.append((f"Hoja_Traslado_Folio_{folio_limpio}_{placa_limpia}_{nombre_limpio}.pdf", pdf_tr))
                        folios_ok.append(folio_m)

                if pdfs_lote:
                    pdf_unido_bytes = unir_pdfs_lote(pdfs_lote)
                    zip_buffer = io.BytesIO()
                    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                        for nombre_arch, pdf_bytes in archivos_lote:
                            zf.writestr(nombre_arch, pdf_bytes)

                    ts = ahora_mx.strftime("%Y%m%d_%H%M")
                    tag = "PRUEBA_" if modo_prueba_lote else ""
                    st.session_state[f"pdf_unido_{empresa_activa}"] = pdf_unido_bytes
                    st.session_state[f"pdf_unido_nombre_{empresa_activa}"] = f"Cartas_Porte_{tag}{empresa_activa}_{ts}.pdf"
                    st.session_state[f"zip_lote_{empresa_activa}"] = zip_buffer.getvalue()
                    st.session_state[f"zip_lote_nombre_{empresa_activa}"] = f"Cartas_Porte_1x1_{tag}{empresa_activa}_{ts}.zip"

                    prefijo = "Modo prueba (sin guardar): " if modo_prueba_lote else "Guardado en nube: "
                    st.success(f"{prefijo}{len(folios_ok)} cartas porte listas ({', '.join(folios_ok)}).")

        pdf_key = f"pdf_unido_{empresa_activa}"
        zip_key = f"zip_lote_{empresa_activa}"
        if st.session_state.get(pdf_key) and st.session_state.get(zip_key):
            col_d1, col_d2 = st.columns(2)
            with col_d1:
                st.download_button(
                    label="Descargar PDF unido (todas juntas)",
                    data=st.session_state[pdf_key],
                    file_name=st.session_state.get(f"pdf_unido_nombre_{empresa_activa}", "Cartas_Porte_Juntas.pdf"),
                    mime="application/pdf",
                    key=f"dl_todos_pdf_juntos_{empresa_activa}",
                    use_container_width=True,
                )
            with col_d2:
                st.download_button(
                    label="Descargar ZIP (1x1 separadas)",
                    data=st.session_state[zip_key],
                    file_name=st.session_state.get(f"zip_lote_nombre_{empresa_activa}", "Cartas_Porte_1x1.zip"),
                    mime="application/zip",
                    key=f"dl_zip_1x1_{empresa_activa}",
                    use_container_width=True,
                )

    st.markdown("---")

    with st.container(border=True):
        st.subheader("1. Datos del Emisor y Permiso de Distribucion")
        col_e1, col_e2 = st.columns(2)
        with col_e1:
            nombre_emisor = st.text_input("Razon Social / Empresa Emisora", value=f"{empresa_activa} S.A. de C.V.")
        with col_e2:
            rfc_emisor = st.text_input("RFC del Emisor", value="NGA1608221S4" if empresa_activa == "NAUPAGAS" else "ECO1608221S4")
        num_permiso_sct = st.text_input("Permiso de Distribucion de Gas LP", value="LP/20474/DIST/PLA/2017")

    def_tipo_unidad_sat = "Autotanque (Pipa)"
    def_eco = ""
    def_placas = ""
    def_marca = ""
    def_capacidad_txt = "4,000 Lts"
    def_capacidad_num = 4000.0
    def_cant_20 = 19
    def_cant_30 = 9
    def_aseguradora = ""
    def_poliza = ""
    def_ruta = ""
    def_serie = "S/N"
    def_color = "GRIS"

    with st.container(border=True):
        st.subheader("2. Datos del Operador / Chofer (Figura Transporte)")
        modo_chofer = st.radio("Modo de Seleccion de Chofer:", ["Catalogo de Operadores", "Personalizado (Manual)"], horizontal=True)

        if modo_chofer == "Catalogo de Operadores" and CATALOGO_CHOFERES_ACTIVO:
            etiquetas_sel = [
                f"{c.get('eco', 'S/N')} | {c.get('placas', 'S/P')} - {c.get('nombre', '')}"
                for c in CATALOGO_CHOFERES_ACTIVO
            ]
            sel_idx_cp = st.selectbox("Seleccione Unidad / Operador del Catalogo", options=range(len(CATALOGO_CHOFERES_ACTIVO)), format_func=lambda i: etiquetas_sel[i])
            datos_chofer_actual = CATALOGO_CHOFERES_ACTIVO[sel_idx_cp]
            chofer_seleccionado = datos_chofer_actual.get("nombre", "")

            def_tipo_unidad_sat = datos_chofer_actual.get("tipo_unidad_sat", "Autotanque (Pipa)")
            def_eco = datos_chofer_actual.get("eco", "")
            def_placas = datos_chofer_actual.get("placas", "")
            def_marca = datos_chofer_actual.get("marca", "")
            def_capacidad_txt = datos_chofer_actual.get("capacidad_txt", "4,000 Lts")
            def_capacidad_num = float(datos_chofer_actual.get("capacidad_num", 4000.0))
            def_cant_20 = int(datos_chofer_actual.get("cant_20", 0))
            def_cant_30 = int(datos_chofer_actual.get("cant_30", 0))
            def_aseguradora = datos_chofer_actual.get("aseguradora", "")
            def_poliza = datos_chofer_actual.get("poliza", "")
            def_ruta = datos_chofer_actual.get("ruta", "")
            def_serie = datos_chofer_actual.get("serie", "S/N")
            def_color = datos_chofer_actual.get("color", "GRIS")

            col_c1, col_c2 = st.columns(2)
            with col_c1:
                nombre_chofer = st.text_input("Nombre Seleccionado / Registrado", value=chofer_seleccionado, disabled=True)
                rfc_chofer = st.text_input("RFC del Chofer (Oficial)", value=datos_chofer_actual.get("rfc", ""), disabled=True)
            with col_c2:
                tipo_licencia = st.text_input("Tipo de Licencia (Oficial)", value=datos_chofer_actual.get("tipo", ""), disabled=True)
                num_licencia = st.text_input("Numero de Licencia (Oficial)", value=datos_chofer_actual.get("licencia", ""), disabled=True)
        else:
            col_c1, col_c2 = st.columns(2)
            with col_c1:
                nombre_chofer = st.text_input("Nombre Completo del Chofer", placeholder="Nombre completo del chofer")
                rfc_chofer = st.text_input("RFC del Chofer", placeholder="XAXX010101000")
            with col_c2:
                tipo_licencia = st.selectbox("Tipo de Licencia", ["Federal", "Estatal", "Chofer / Vendedor"])
                num_licencia = st.text_input("Numero de Licencia", placeholder="Numero oficial de licencia")

    with st.container(border=True):
        st.subheader("3. Datos de la Unidad")
        col_u1, col_u2 = st.columns(2)
        with col_u1:
            if modo_chofer == "Catalogo de Operadores":
                tipo_unidad = st.text_input("Tipo de Unidad (Oficial por Catalogo)", value=def_tipo_unidad_sat, disabled=True)
            else:
                tipo_unidad = st.selectbox("Tipo de Unidad", ["Autotanque (Pipa)", "Vehículo Repartidor (Cilindrera)"])
            eco_unidad = st.text_input("Numero Economico", value=def_eco, placeholder="Ej. 13")
            placas = st.text_input("Placas", value=def_placas, placeholder="Ej. XU08753")
        with col_u2:
            marca_modelo = st.text_input("Marca / Modelo", value=def_marca, placeholder="Ej. CHEVROLET 3500")
            capacidad = st.text_input("Capacidad descriptiva de la unidad", value=def_capacidad_txt, placeholder="Ej. 4,000 Lts")

    with st.container(border=True):
        st.subheader("4. Poliza de Seguro")
        col_s1, col_s2 = st.columns(2)
        with col_s1:
            aseguradora = st.text_input("Compania Aseguradora", value=def_aseguradora, placeholder="Ej. Qualitas")
        with col_s2:
            num_poliza = st.text_input("Numero de Poliza", value=def_poliza, placeholder="Ej. 7150013983")

    with st.container(border=True):
        st.subheader("5. Ruta de Transito (Origen y Destino)")
        col_origen, col_destino = st.columns(2)

        with col_origen:
            st.markdown("#### ORIGEN")
            tipo_modo_origen = st.radio("Modalidad de Origen:", [f"Planta {empresa_activa} (Oficial)", "Otro Origen (Manual)"], horizontal=False, key="radio_origen")
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                f_salida_date = st.date_input("Fecha de Salida", value=ahora_mx.date())
            with col_f2:
                if "hora_salida_input" not in st.session_state:
                    st.session_state.hora_salida_input = "07:00"
                hora_salida_str = st.text_input("Hora de Salida (HH:MM)", key="hora_salida_input")

            if tipo_modo_origen.startswith("Planta"):
                rfc_origen = rfc_emisor
                nombre_origen = empresa_activa
                cp_origen = "91282"
                colonia_origen = "El Limon"
                municipio_origen = "Perote"
                estado_origen = "Veracruz Llave"
                pais_origen = "México"
                calle_origen = "CARRETERA FEDERAL MÉXICO - VERACRUZ KM. 92.8"
                st.text_input("RFC Salida / Planta", value=rfc_origen, disabled=True)
                st.text_input("Nombre / Empresa de Salida", value=nombre_origen, disabled=True)
                st.text_input("CP Origen", value=cp_origen, disabled=True)
                col_o1, col_o2 = st.columns(2)
                with col_o1:
                    st.text_input("Colonia Origen", value=colonia_origen, disabled=True)
                    st.text_input("Municipio Origen", value=municipio_origen, disabled=True)
                with col_o2:
                    st.text_input("Estado Origen", value=estado_origen, disabled=True)
                    st.text_input("Pais Origen", value=pais_origen, disabled=True)
                st.text_input("Calle y Numero de Salida", value=calle_origen, disabled=True)
            else:
                rfc_origen = st.text_input("RFC Salida / Planta", placeholder="RFC de origen")
                nombre_origen = st.text_input("Nombre / Empresa de Salida", placeholder="Ej. Proveedor o Bodega Alterna")
                cp_origen = st.text_input("CP Origen", max_chars=5, placeholder="Ej. 91400")
                info_o = consultar_cp_mexico(cp_origen)
                col_o1, col_o2 = st.columns(2)
                with col_o1:
                    colonia_origen = st.text_input("Colonia Origen", value=info_o["colonia"], placeholder="Colonia")
                    municipio_origen = st.text_input("Municipio Origen", value=info_o["municipio"], placeholder="Municipio")
                with col_o2:
                    estado_origen = st.text_input("Estado Origen", value=info_o["estado"], placeholder="Estado")
                    pais_origen = st.text_input("Pais Origen", value=info_o["pais"])
                calle_origen = st.text_input("Calle y Numero de Salida", placeholder="Ej. Carretera Principal Km 2")

            dir_origen_final = f"{calle_origen}, Col. {colonia_origen}, C.P. {cp_origen}, {municipio_origen}, {estado_origen}"

        with col_destino:
            st.markdown("#### DESTINO")
            tipo_modo_destino = st.radio(
                "Modalidad de Destino:",
                ["Cliente Especifico (C.P. / Domicilio)", "Varios Clientes (Ruta General / Zona Libre)"],
                index=1,
                horizontal=False,
                key="radio_destino"
            )
            col_f3, col_f4 = st.columns(2)
            with col_f3:
                f_llegada_date = st.date_input("Fecha Estimada Llegada", value=ahora_mx.date())
            with col_f4:
                if "hora_llegada_input" not in st.session_state:
                    st.session_state.hora_llegada_input = "18:00"
                hora_llegada_str = st.text_input("Hora Estimada Llegada (HH:MM)", key="hora_llegada_input")

            if tipo_modo_destino == "Cliente Especifico (C.P. / Domicilio)":
                rfc_destino = st.text_input("RFC Llegada / Cliente (Opcional)", placeholder="RFC de destino")
                nombre_destino = st.text_input("Nombre / Empresa de Llegada", placeholder="Ej. Cliente Destino")
                cp_destino = st.text_input("CP Destino", max_chars=5, placeholder="Ej. 54680")
                info_d = consultar_cp_mexico(cp_destino)
                col_d1, col_d2 = st.columns(2)
                with col_d1:
                    colonia_destino = st.text_input("Colonia Destino", value=info_d["colonia"], placeholder="Colonia")
                    municipio_destino = st.text_input("Municipio Destino", value=info_d["municipio"], placeholder="Municipio")
                with col_d2:
                    estado_destino = st.text_input("Estado Destino", value=info_d["estado"], placeholder="Estado")
                    pais_destino = st.text_input("Pais Destino", value=info_d["pais"])
                calle_destino = st.text_input("Calle y Numero de Llegada", placeholder="Ej. Av. Principal #10")
                dir_destino_final = f"{calle_destino}, Col. {colonia_destino}, C.P. {cp_destino}, {municipio_destino}, {estado_destino}"
            else:
                rfc_destino = ""
                nombre_destino = "Varios clientes"
                estado_default_dest = resolver_estado_destino(empresa_activa, placas, "Veracruz")
                col_m_lib1, col_m_lib2 = st.columns(2)
                with col_m_lib1:
                    zona_libre_destino = st.text_input("Destinos / Zona de Reparto", value=def_ruta, key=f"ruta_zona_{def_eco}_{def_placas}", placeholder="Ej. Banderilla, Xalapa, Las Vigas")
                with col_m_lib2:
                    estado_libre_destino = st.text_input("Estado / Region", value=estado_default_dest, key=f"estado_zona_{def_eco}_{def_placas}", placeholder="Ej. Veracruz")
                dir_destino_final = f"{zona_libre_destino}, {estado_libre_destino}"

    with st.container(border=True):
        st.subheader("6. Descripcion y Claves de la Mercancia")
        if tipo_unidad == "Autotanque (Pipa)":
            es_pipa_grande_ind = es_pipa_grande_naupa(empresa_activa, eco_unidad, placas)
            if es_pipa_grande_ind:
                pct_default_ind = 70.0
            elif def_capacidad_num == 4500.0:
                pct_default_ind = 60.0
            else:
                pct_default_ind = (2800.0 / def_capacidad_num * 100.0) if def_capacidad_num > 0 else 70.0
            col_calc1, col_calc2 = st.columns(2)
            with col_calc1:
                capacidad_total_num = st.number_input("Capacidad Total de la Pipa (Litros)", min_value=0.0, value=def_capacidad_num, step=100.0, key=f"cap_pipa_{def_eco}_{def_placas}")
            with col_calc2:
                porcentaje_llenado = st.number_input("Porcentaje de Llenado (%)", min_value=0.0, max_value=100.0, value=round(pct_default_ind, 2), step=0.5, key=f"pct_pipa_{def_eco}_{def_placas}")
            volumen_calculado_lts = capacidad_total_num * (porcentaje_llenado / 100.0)
            cantidad_texto = f"{volumen_calculado_lts:,.2f} Litros (Porcentaje: {porcentaje_llenado:.2f}%)"
            st.info(f"Resultado Automatico Pipa: {cantidad_texto}")
            col_m1, col_m2 = st.columns(2)
            with col_m1:
                st.text_input("Cantidad Calculada", value=cantidad_texto, disabled=True)
                clave_unidad_sat = "LTR - Litros"
                peso_texto = "N/A"
            with col_m2:
                desc_mercancia = st.text_input("Descripcion / Producto", value="Gas Licuado de Petróleo (Gas LP)")
                clave_prod_sat = st.text_input("Clave Producto", value="15111510 (Gas LP)")
        else:
            col_cil1, col_cil2 = st.columns(2)
            with col_cil1:
                cant_cil_20 = st.number_input("Cantidad de Cilindros de 20 KG", min_value=0, value=def_cant_20, step=1, key=f"cant_20_{def_eco}_{def_placas}")
            with col_cil2:
                cant_cil_30 = st.number_input("Cantidad de Cilindros de 30 KG", min_value=0, value=def_cant_30, step=1, key=f"cant_30_{def_eco}_{def_placas}")
            total_piezas = cant_cil_20 + cant_cil_30
            peso_neto_gas = (cant_cil_20 * 20.0) + (cant_cil_30 * 30.0)
            cantidad_texto = f"{total_piezas} Piezas ({cant_cil_20} de 20kg, {cant_cil_30} de 30kg)"
            st.info(f"Total Envases: {cantidad_texto} | Peso Neto de Gas: {peso_neto_gas:,.2f} KG")
            col_m1, col_m2, col_m3 = st.columns(3)
            with col_m1:
                st.text_input("Cantidad Calculada", value=cantidad_texto, disabled=True)
                clave_unidad_sat = "H87 - Pieza"
            with col_m2:
                desc_mercancia = st.text_input("Descripcion / Producto", value="Gas Licuado de Petróleo (Gas LP en Cilindros)")
                clave_prod_sat = st.text_input("Clave Producto", value="15111510 (Gas LP)")
            with col_m3:
                peso_texto = f"{peso_neto_gas:,.2f} KG"
                st.text_input("Peso Total Neto Gas", value=peso_texto, disabled=True)

    st.markdown("---")

    if st.button("Generar y Registrar Carta Porte", key="btn_generar_carta", type="primary", use_container_width=True):
        if not nombre_chofer or not num_poliza or not desc_mercancia:
            st.warning("Por favor completa los datos obligatorios del chofer, poliza y mercancia.")
        else:
            str_salida = f"{f_salida_date.strftime('%d/%m/%Y')} {hora_salida_str}"
            str_llegada = f"{f_llegada_date.strftime('%d/%m/%Y')} {hora_llegada_str}"
            folio_generado = obtener_siguiente_folio_nube()
            datos_nueva_carta = {
                "folio": folio_generado,
                "nombre_emisor": nombre_emisor,
                "rfc_emisor": rfc_emisor,
                "num_permiso_sct": num_permiso_sct,
                "nombre_chofer": nombre_chofer,
                "rfc_chofer": rfc_chofer,
                "tipo_licencia": tipo_licencia,
                "num_licencia": num_licencia,
                "tipo_unidad": tipo_unidad,
                "eco_unidad": eco_unidad or "S/N",
                "placas": placas,
                "marca_modelo": marca_modelo,
                "capacidad": capacidad,
                "aseguradora": aseguradora,
                "num_poliza": num_poliza,
                "rfc_origen": rfc_origen,
                "nombre_origen": nombre_origen,
                "fecha_salida": str_salida,
                "dir_origen": dir_origen_final,
                "rfc_destino": rfc_destino,
                "nombre_destino": nombre_destino,
                "fecha_llegada": str_llegada,
                "dir_destino": dir_destino_final,
                "cantidad_mercancia": cantidad_texto,
                "clave_unidad_sat": clave_unidad_sat,
                "desc_mercancia": desc_mercancia,
                "clave_prod_sat": clave_prod_sat,
                "peso_mercancia": peso_texto,
                "fecha_registro": ahora_mx.strftime("%d/%m/%Y %H:%M"),
                "serie": def_serie,
                "color": def_color
            }
            if guardar_carta_en_nube(datos_nueva_carta):
                st.success(f"Carta Porte con Folio {folio_generado} generada con exito en {empresa_activa}.")
                st.session_state.ultima_carta_generada = datos_nueva_carta

    if "ultima_carta_generada" in st.session_state:
        st.markdown("---")
        carta_actual = st.session_state.ultima_carta_generada
        folio_txt = limpiar_segmento_archivo(carta_actual.get("folio"), "0000001")
        chofer_txt = carta_actual.get("nombre_chofer", "OPERADOR")
        chofer_limpio = limpiar_segmento_archivo(chofer_txt, "OPERADOR")
        placa_limpia = limpiar_segmento_archivo(carta_actual.get("placas"), "S_P")
        unidad_txt = carta_actual.get("eco_unidad", "S/N")
        st.subheader("Descargar Documentos Generados")
        es_pipa_grande = es_pipa_grande_naupa(empresa_activa, unidad_txt, carta_actual.get("placas", ""))
        if es_pipa_grande:
            col_dl1, col_dl2 = st.columns(2)
            with col_dl1:
                st.download_button(
                    label=f"Descargar Carta Porte #{folio_txt} - {chofer_txt}",
                    data=generar_pdf(carta_actual),
                    file_name=f"Folio_{folio_txt}_{placa_limpia}_{chofer_limpio}.pdf",
                    mime="application/pdf",
                    key="dl_cp_grande",
                    use_container_width=True
                )
            with col_dl2:
                st.download_button(
                    label=f"Descargar Hoja de Traslado #{folio_txt} - {chofer_txt}",
                    data=generar_hoja_traslado_pdf(carta_actual),
                    file_name=f"Hoja_Traslado_Folio_{folio_txt}_{placa_limpia}_{chofer_limpio}.pdf",
                    mime="application/pdf",
                    key="dl_traslado_grande",
                    use_container_width=True
                )
        else:
            st.download_button(
                label=f"Descargar Carta Porte #{folio_txt} - {chofer_txt}",
                data=generar_pdf(carta_actual),
                file_name=f"Folio_{folio_txt}_{placa_limpia}_{chofer_limpio}.pdf",
                mime="application/pdf",
                key="dl_cp_normal",
                use_container_width=True
            )

elif accion == "Historial de Documentos":
    st.title(f"{empresa_activa} - Historial de Cartas Generadas")
    st.write("Consulta, filtra por fechas o chofer, descarga y administra los registros.")
    st.markdown("---")

    historial_nube = cargar_historial_nube()
    choferes_en_historial = sorted(list(set([c.get("nombre_chofer", "") for c in historial_nube if c.get("nombre_chofer")])))
    col_f_1, col_f_2, col_f_3 = st.columns(3)
    with col_f_1:
        filtro_inicio = st.date_input("Filtrar desde la fecha:", value=None)
    with col_f_2:
        filtro_fin = st.date_input("Filtrar hasta la fecha:", value=None)
    with col_f_3:
        filtro_chofer = st.selectbox("Filtrar por Chofer:", options=["Todos los choferes"] + choferes_en_historial)

    if not historial_nube:
        st.info(f"No hay cartas registradas en {empresa_activa}.")
    else:
        cartas_filtradas = []
        for carta in historial_nube:
            f_reg_str = carta.get("fecha_registro", "")
            c_nombre = carta.get("nombre_chofer", "")
            try:
                f_reg_date = datetime.strptime(f_reg_str.split()[0], "%d/%m/%Y").date()
                incluir = True
                if filtro_inicio and f_reg_date < filtro_inicio:
                    incluir = False
                if filtro_fin and f_reg_date > filtro_fin:
                    incluir = False
                if filtro_chofer != "Todos los choferes" and c_nombre != filtro_chofer:
                    incluir = False
                if incluir:
                    cartas_filtradas.append(carta)
            except Exception:
                if filtro_chofer == "Todos los choferes" or c_nombre == filtro_chofer:
                    cartas_filtradas.append(carta)

        if not cartas_filtradas:
            st.warning("No se encontraron cartas con los filtros seleccionados.")
        else:
            st.write(f"Mostrando {len(cartas_filtradas)} registro(s):")
            filas_excel_hist = [
                {
                    "Folio": c.get("folio", ""),
                    "Fecha Registro": c.get("fecha_registro", ""),
                    "Empresa": empresa_activa,
                    "Chofer": c.get("nombre_chofer", ""),
                    "RFC Chofer": c.get("rfc_chofer", ""),
                    "Tipo Licencia": c.get("tipo_licencia", ""),
                    "Num Licencia": c.get("num_licencia", ""),
                    "Tipo Unidad": c.get("tipo_unidad", ""),
                    "No. Eco": c.get("eco_unidad", ""),
                    "Placas": c.get("placas", ""),
                    "Marca / Modelo": c.get("marca_modelo", ""),
                    "Capacidad": c.get("capacidad", ""),
                    "Aseguradora": c.get("aseguradora", ""),
                    "Poliza": c.get("num_poliza", ""),
                    "Origen": c.get("nombre_origen", ""),
                    "Fecha Salida": c.get("fecha_salida", ""),
                    "Destino": c.get("dir_destino", "") or c.get("nombre_destino", ""),
                    "Fecha Llegada": c.get("fecha_llegada", ""),
                    "Cantidad": c.get("cantidad_mercancia", ""),
                    "Unidad SAT": c.get("clave_unidad_sat", ""),
                    "Peso": c.get("peso_mercancia", ""),
                }
                for c in cartas_filtradas
            ]
            st.download_button(
                label="Exportar historial a Excel",
                data=generar_excel_bytes(filas_excel_hist, f"Historial_{empresa_activa}"),
                file_name=f"Historial_Cartas_Porte_{empresa_activa}_{ahora_mx.strftime('%Y%m%d')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=f"dl_xlsx_hist_{empresa_activa}",
            )

            flag_borrar_masivo = f"mostrar_borrar_masivo_{empresa_activa}"
            if flag_borrar_masivo not in st.session_state:
                st.session_state[flag_borrar_masivo] = False

            if st.button("Borrar cartas porte", key=f"btn_abrir_borrar_lote_{empresa_activa}"):
                st.session_state[flag_borrar_masivo] = not st.session_state[flag_borrar_masivo]

            if st.session_state[flag_borrar_masivo]:
                with st.container(border=True):
                    st.write("**Marca las cartas porte que deseas borrar:**")

                    col_u1, col_u2, _ = st.columns([1.2, 1.2, 3])
                    with col_u1:
                        if st.button("Marcar todas", key=f"chk_all_{empresa_activa}", use_container_width=True):
                            for i in range(len(cartas_filtradas)):
                                st.session_state[f"chk_del_{empresa_activa}_{i}"] = True
                            st.rerun()
                    with col_u2:
                        if st.button("Desmarcar todas", key=f"unchk_all_{empresa_activa}", use_container_width=True):
                            for i in range(len(cartas_filtradas)):
                                st.session_state[f"chk_del_{empresa_activa}_{i}"] = False
                            st.rerun()

                    registros_seleccionados = []
                    with st.container(height=280, border=True):
                        for i, c in enumerate(cartas_filtradas):
                            etiqueta_c = (
                                f"**Folio {c.get('folio', 'N/A')}** | "
                                f"{c.get('placas', 'S/P')} | "
                                f"{c.get('nombre_chofer', '')} | "
                                f"{c.get('fecha_registro', '')}"
                            )
                            if st.checkbox(etiqueta_c, key=f"chk_del_{empresa_activa}_{i}"):
                                registros_seleccionados.append(c)

                    st.caption(f"Seleccionadas para borrar: **{len(registros_seleccionados)}**")

                    pass_lote = st.text_input(
                        "Contraseña de autorización",
                        type="password",
                        key=f"pass_borrar_lote_{empresa_activa}",
                    )
                    col_b1, col_b2 = st.columns([2, 1])
                    with col_b1:
                        if st.button(
                            f"Confirmar borrado ({len(registros_seleccionados)})",
                            key=f"btn_confirmar_borrar_lote_{empresa_activa}",
                            type="primary",
                            use_container_width=True,
                        ):
                            if not registros_seleccionados:
                                st.warning("Marca al menos una carta porte.")
                            elif pass_lote != PASSWORDS.get(empresa_activa):
                                st.error("Contraseña incorrecta.")
                            else:
                                if eliminar_cartas_lote_nube(registros_seleccionados):
                                    for i in range(len(cartas_filtradas)):
                                        st.session_state.pop(f"chk_del_{empresa_activa}_{i}", None)
                                    st.session_state[flag_borrar_masivo] = False
                                    st.success(f"Se eliminaron {len(registros_seleccionados)} carta(s) porte.")
                                    st.rerun()
                    with col_b2:
                        if st.button(
                            "Cancelar",
                            key=f"btn_cancelar_borrar_lote_{empresa_activa}",
                            use_container_width=True,
                        ):
                            for i in range(len(cartas_filtradas)):
                                st.session_state.pop(f"chk_del_{empresa_activa}_{i}", None)
                            st.session_state[flag_borrar_masivo] = False
                            st.rerun()

            for idx, carta in enumerate(cartas_filtradas):
                with st.container(border=True):
                    col_h1, col_h2, col_h3 = st.columns([3, 3, 2])
                    with col_h1:
                        st.write(f"Folio: {carta.get('folio', 'N/A')}")
                        st.write(f"Generada: {carta.get('fecha_registro') or 'Sin registro'}")
                        st.write(f"Unidad: {carta.get('tipo_unidad', '')} ({carta.get('eco_unidad', '')})")
                    with col_h2:
                        st.write(f"Chofer: {carta.get('nombre_chofer', '')}")
                        destino_historial = carta.get("dir_destino", "") or carta.get("nombre_destino", "S/D")
                        st.write(f"Ruta: {carta.get('nombre_origen', empresa_activa)} -> {destino_historial}")
                    with col_h3:
                        folio_h = limpiar_segmento_archivo(carta.get("folio"), "0000001")
                        placa_h = limpiar_segmento_archivo(carta.get("placas"), "S_P")
                        chofer_h = limpiar_segmento_archivo(carta.get("nombre_chofer"), "OPERADOR")

                        st.download_button(
                            label="Descargar PDF",
                            data=generar_pdf(carta),
                            file_name=f"Folio_{folio_h}_{placa_h}_{chofer_h}.pdf",
                            mime="application/pdf",
                            key=f"dl_{empresa_activa}_{idx}",
                            use_container_width=True
                        )
                        eco_h = str(carta.get("eco_unidad", "")).strip().upper()
                        if es_pipa_grande_naupa(empresa_activa, eco_h, carta.get("placas", "")):
                            st.download_button(
                                label="Hoja de Traslado",
                                data=generar_hoja_traslado_pdf(carta),
                                file_name=f"Hoja_Traslado_Folio_{folio_h}_{placa_h}_{chofer_h}.pdf",
                                mime="application/pdf",
                                key=f"dl_traslado_{idx}",
                                use_container_width=True
                            )
                        with st.expander("Eliminar este registro"):
                            pass_borrar = st.text_input("Contrasena de autorizacion", type="password", key=f"pass_del_{carta.get('id') or idx}")
                            if st.button("Confirmar Eliminacion", key=f"btn_del_{carta.get('id') or idx}", type="primary"):
                                if pass_borrar == PASSWORDS.get(empresa_activa):
                                    id_a_borrar = carta.get("id")
                                    folio_a_borrar = carta.get("folio")
                                    eliminar_carta_nube(id_a_borrar)
                                    st.session_state[f"historial_local_{empresa_activa.lower()}"] = [
                                        c for c in st.session_state[f"historial_local_{empresa_activa.lower()}"]
                                        if c.get("id") != id_a_borrar and c.get("folio") != folio_a_borrar
                                    ]
                                    st.success("Carta eliminada correctamente.")
                                    st.rerun()
                                else:
                                    st.error("Contrasena incorrecta.")

elif accion == "Catalogo":
    st.title("NAUPAGAS - Catalogo")
    st.write("Tablas separadas para Pipas y Cilindreras, y para Choferes (con asignacion/desasignacion).")
    st.markdown("---")

    tab_unidades, tab_choferes = st.tabs(["Pipas y cilindreras", "Choferes"])

    with tab_unidades:
        unidades_naupa = st.session_state.naupa_unidades_p1
        nombres_choferes_lista = ["Sin asignar"] + [c["nombre"] for c in st.session_state.naupa_choferes_p1]

        col_flt1, col_flt2 = st.columns(2)
        with col_flt1:
            flt_cat = st.selectbox("Filtrar por categoria:", ["Todas", "Pipa grande", "Pipa", "Cilindrera"], key="flt_cat_u")
        with col_flt2:
            flt_asig = st.selectbox("Filtrar por asignacion:", ["Todas", "Sin asignar", "Asignadas"], key="flt_asig_u")

        unidades_filtradas = []
        for u in unidades_naupa:
            if flt_cat != "Todas" and u.get("categoria") != flt_cat:
                continue
            asig_actual = u.get("chofer_asignado", "Sin asignar")
            if flt_asig == "Sin asignar" and asig_actual != "Sin asignar":
                continue
            if flt_asig == "Asignadas" and asig_actual == "Sin asignar":
                continue
            unidades_filtradas.append(u)

        st.dataframe(
            [
                {
                    "Categoria": u.get("categoria", ""),
                    "No. Eco": u.get("eco", ""),
                    "Placas": u.get("placas", ""),
                    "Marca / Modelo": u.get("marca", ""),
                    "Capacidad": u.get("capacidad_txt", ""),
                    "Aseguradora": u.get("aseguradora", ""),
                    "Poliza": u.get("poliza", ""),
                    "Serie": u.get("serie", "S/N"),
                    "Color": u.get("color", "BLANCO"),
                    "Chofer asignado": u.get("chofer_asignado", "Sin asignar"),
                }
                for u in unidades_filtradas
            ],
            use_container_width=True,
            hide_index=True,
        )

        filas_excel_unidades = [
            {
                "Categoria": u.get("categoria", ""),
                "No. Eco": u.get("eco", ""),
                "Placas": u.get("placas", ""),
                "Marca / Modelo": u.get("marca", ""),
                "Tipo Unidad SAT": u.get("tipo_unidad_sat", ""),
                "Capacidad": u.get("capacidad_txt", ""),
                "Aseguradora": u.get("aseguradora", ""),
                "Poliza": u.get("poliza", ""),
                "Serie / VIN": u.get("serie", "S/N"),
                "Color": u.get("color", "BLANCO"),
                "Chofer asignado": u.get("chofer_asignado", "Sin asignar"),
            }
            for u in unidades_filtradas
        ]
        st.download_button(
            label="Exportar unidades a Excel",
            data=generar_excel_bytes(filas_excel_unidades, "Unidades_NAUPAGAS"),
            file_name=f"Catalogo_Unidades_NAUPAGAS_{ahora_mx.strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="dl_xlsx_unidades_naupa",
        )

        with st.expander("Agregar nueva pipa o cilindrera", expanded=False):
            u_c1, u_c2, u_c3 = st.columns(3)
            with u_c1:
                nu_cat = st.selectbox("Categoria", ["Pipa", "Pipa grande", "Cilindrera"], key="nu_cat")
                nu_eco = st.text_input("No. Eco", key="nu_eco")
            with u_c2:
                nu_placas = st.text_input("Placas", key="nu_placas")
                nu_marca = st.text_input("Marca / Modelo", key="nu_marca")
            with u_c3:
                nu_aseg = st.text_input("Aseguradora", value="Qualitas", key="nu_aseg")
                nu_pol = st.text_input("No. Poliza", key="nu_pol")

            nu_sat = "Vehículo Repartidor (Cilindrera)" if nu_cat == "Cilindrera" else "Autotanque (Pipa)"
            if nu_sat == "Autotanque (Pipa)":
                nu_litros = st.number_input("Capacidad (Litros)", min_value=0.0, value=4000.0, step=100.0, key="nu_litros")
                nu_cap_txt = f"{nu_litros:,.0f} Lts"
                nu_cap_num = float(nu_litros)
                nu_c20, nu_c30 = 0, 0
            else:
                nc1, nc2 = st.columns(2)
                with nc1:
                    nu_c20 = st.number_input("Cilindros 20 KG", min_value=0, value=18, step=1, key="nu_c20")
                with nc2:
                    nu_c30 = st.number_input("Cilindros 30 KG", min_value=0, value=8, step=1, key="nu_c30")
                nu_cap_txt = f"{nu_c20} de 20 kg y {nu_c30} de 30 kg"
                nu_cap_num = 0.0

            if requiere_vin_y_color("NAUPAGAS", nu_sat, nu_eco, nu_placas) or nu_cat == "Pipa grande":
                nv1, nv2 = st.columns(2)
                with nv1:
                    nu_serie = st.text_input("No. Serie / VIN", value="S/N", key="nu_serie")
                with nv2:
                    nu_color = st.text_input("Color", value="GRIS", key="nu_color")
            else:
                nu_serie, nu_color = "S/N", "BLANCO"

            nu_ch = st.selectbox("Chofer asignado inicial", nombres_choferes_lista, key="nu_ch")
            if st.button("Guardar unidad", key="btn_add_u_naupa", type="primary"):
                if st.session_state.get("pass_cat_naupa", "") != PASSWORDS["NAUPAGAS"]:
                    st.error("Contrasena maestra incorrecta. Ingresala al final de la pagina.")
                elif not nu_eco or not nu_placas:
                    st.warning("Completa No. Eco y Placas.")
                else:
                    if guardar_unidad_naupa({
                        "categoria": nu_cat,
                        "tipo_unidad_sat": nu_sat,
                        "eco": nu_eco.strip().upper(),
                        "placas": nu_placas.strip().upper(),
                        "marca": nu_marca.strip().upper(),
                        "capacidad_txt": nu_cap_txt,
                        "capacidad_num": nu_cap_num,
                        "cant_20": int(nu_c20),
                        "cant_30": int(nu_c30),
                        "aseguradora": nu_aseg.strip().upper(),
                        "poliza": nu_pol.strip().upper(),
                        "serie": nu_serie.strip().upper(),
                        "color": nu_color.strip().upper(),
                        "chofer_asignado": nu_ch,
                    }):
                        st.session_state["cat_msg_ok"] = "Cambios guardados con exito"
                        st.rerun()

        if unidades_naupa:
            st.markdown("### Editar o asignar/desasignar unidad")
            idx_u_edit = st.selectbox(
                "Selecciona unidad:",
                options=range(len(unidades_naupa)),
                format_func=lambda i: f"{unidades_naupa[i].get('categoria')} | Eco {unidades_naupa[i].get('eco')} | {unidades_naupa[i].get('placas')} -> {unidades_naupa[i].get('chofer_asignado', 'Sin asignar')}",
                key="sel_u_edit_naupa",
            )
            u_edit = unidades_naupa[idx_u_edit]
            uk = u_edit["id"]

            with st.container(border=True):
                eu1, eu2, eu3 = st.columns(3)
                with eu1:
                    eu_cat = st.selectbox("Categoria", ["Pipa grande", "Pipa", "Cilindrera"], index=["Pipa grande", "Pipa", "Cilindrera"].index(u_edit.get("categoria", "Pipa")) if u_edit.get("categoria", "Pipa") in ["Pipa grande", "Pipa", "Cilindrera"] else 1, key=f"eu_cat_{uk}")
                    eu_eco = st.text_input("No. Eco", value=u_edit.get("eco", ""), key=f"eu_eco_{uk}")
                with eu2:
                    eu_placas = st.text_input("Placas", value=u_edit.get("placas", ""), key=f"eu_pla_{uk}")
                    eu_marca = st.text_input("Marca / Modelo", value=u_edit.get("marca", ""), key=f"eu_mar_{uk}")
                with eu3:
                    eu_aseg = st.text_input("Aseguradora", value=u_edit.get("aseguradora", ""), key=f"eu_ase_{uk}")
                    eu_pol = st.text_input("No. Poliza", value=u_edit.get("poliza", ""), key=f"eu_pol_{uk}")

                eu_sat = "Vehículo Repartidor (Cilindrera)" if eu_cat == "Cilindrera" else "Autotanque (Pipa)"
                if eu_sat == "Autotanque (Pipa)":
                    eu_litros = st.number_input("Capacidad (Litros)", min_value=0.0, value=float(u_edit.get("capacidad_num") or 0.0), step=100.0, key=f"eu_lts_{uk}")
                    eu_cap_txt = f"{eu_litros:,.0f} Lts"
                    eu_cap_num = float(eu_litros)
                    eu_c20, eu_c30 = 0, 0
                else:
                    ec1, ec2 = st.columns(2)
                    with ec1:
                        eu_c20 = st.number_input("Cilindros 20 KG", min_value=0, value=int(u_edit.get("cant_20") or 0), step=1, key=f"eu_c20_{uk}")
                    with ec2:
                        eu_c30 = st.number_input("Cilindros 30 KG", min_value=0, value=int(u_edit.get("cant_30") or 0), step=1, key=f"eu_c30_{uk}")
                    eu_cap_txt = f"{eu_c20} de 20 kg y {eu_c30} de 30 kg"
                    eu_cap_num = 0.0

                if requiere_vin_y_color("NAUPAGAS", eu_sat, eu_eco, eu_placas) or eu_cat == "Pipa grande":
                    ev1, ev2 = st.columns(2)
                    with ev1:
                        eu_serie = st.text_input("No. Serie / VIN", value=u_edit.get("serie", "S/N"), key=f"eu_ser_{uk}")
                    with ev2:
                        eu_color = st.text_input("Color", value=u_edit.get("color", "GRIS"), key=f"eu_col_{uk}")
                else:
                    eu_serie, eu_color = "S/N", "BLANCO"

                idx_ch_actual = nombres_choferes_lista.index(u_edit.get("chofer_asignado", "Sin asignar")) if u_edit.get("chofer_asignado", "Sin asignar") in nombres_choferes_lista else 0
                eu_ch = st.selectbox("Chofer asignado", nombres_choferes_lista, index=idx_ch_actual, key=f"eu_ch_{uk}")

                b_u1, b_u2 = st.columns([3, 1])
                with b_u1:
                    if st.button("Guardar cambios de unidad", key=f"btn_upd_u_{uk}", type="primary", use_container_width=True):
                        if st.session_state.get("pass_cat_naupa", "") != PASSWORDS["NAUPAGAS"]:
                            st.error("Contrasena maestra incorrecta. Ingresala al final de la pagina.")
                        else:
                            if actualizar_unidad_naupa(uk, {
                                "categoria": eu_cat,
                                "tipo_unidad_sat": eu_sat,
                                "eco": eu_eco.strip().upper(),
                                "placas": eu_placas.strip().upper(),
                                "marca": eu_marca.strip().upper(),
                                "capacidad_txt": eu_cap_txt,
                                "capacidad_num": eu_cap_num,
                                "cant_20": int(eu_c20),
                                "cant_30": int(eu_c30),
                                "aseguradora": eu_aseg.strip().upper(),
                                "poliza": eu_pol.strip().upper(),
                                "serie": eu_serie.strip().upper(),
                                "color": eu_color.strip().upper(),
                                "chofer_asignado": eu_ch,
                            }):
                                st.session_state["cat_msg_ok"] = "Cambios guardados con exito"
                                st.rerun()
                with b_u2:
                    if st.button("Eliminar unidad", key=f"btn_del_u_{uk}", use_container_width=True):
                        if st.session_state.get("pass_cat_naupa", "") != PASSWORDS["NAUPAGAS"]:
                            st.error("Contrasena maestra incorrecta. Ingresala al final de la pagina.")
                        else:
                            if eliminar_unidad_naupa(uk):
                                st.session_state["cat_msg_ok"] = "Cambios guardados con exito"
                                st.rerun()

    with tab_choferes:
        choferes_naupa = st.session_state.naupa_choferes_p1
        st.dataframe(
            [
                {
                    "Nombre Completo": c.get("nombre", ""),
                    "RFC": c.get("rfc", ""),
                    "Tipo Licencia": c.get("tipo", ""),
                    "Numero Licencia": c.get("licencia", ""),
                    "Ruta": c.get("ruta", ""),
                }
                for c in choferes_naupa
            ],
            use_container_width=True,
            hide_index=True,
        )

        filas_excel_choferes = [
            {
                "Nombre Completo": c.get("nombre", ""),
                "RFC": c.get("rfc", ""),
                "Tipo Licencia": c.get("tipo", ""),
                "Numero Licencia": c.get("licencia", ""),
                "Ruta": c.get("ruta", ""),
            }
            for c in choferes_naupa
        ]
        st.download_button(
            label="Exportar choferes a Excel",
            data=generar_excel_bytes(filas_excel_choferes, "Choferes_NAUPAGAS"),
            file_name=f"Catalogo_Choferes_NAUPAGAS_{ahora_mx.strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="dl_xlsx_choferes_naupa",
        )

        with st.expander("Agregar nuevo chofer", expanded=False):
            nc1, nc2 = st.columns(2)
            with nc1:
                nc_nom = st.text_input("Nombre Completo", key="nc_nom")
                nc_rfc = st.text_input("RFC", key="nc_rfc")
            with nc2:
                nc_tip = st.selectbox("Tipo Licencia", ["Estatal", "Federal"], key="nc_tip")
                nc_lic = st.text_input("Numero Licencia", key="nc_lic")
            nc_rut = st.text_input("Ruta", key="nc_rut")
            if st.button("Guardar chofer", key="btn_add_ch_naupa", type="primary"):
                if st.session_state.get("pass_cat_naupa", "") != PASSWORDS["NAUPAGAS"]:
                    st.error("Contrasena maestra incorrecta. Ingresala al final de la pagina.")
                elif not nc_nom:
                    st.warning("Ingresa el nombre del chofer.")
                else:
                    if guardar_chofer_nube({
                        "nombre": nc_nom,
                        "rfc": nc_rfc,
                        "tipo": nc_tip,
                        "licencia": nc_lic,
                        "ruta": nc_rut,
                    }):
                        st.session_state["cat_msg_ok"] = "Cambios guardados con exito"
                        st.rerun()

        if choferes_naupa:
            st.markdown("### Editar o eliminar chofer")
            idx_c_edit = st.selectbox(
                "Selecciona chofer:",
                options=range(len(choferes_naupa)),
                format_func=lambda i: choferes_naupa[i].get("nombre", ""),
                key="sel_ch_edit_naupa",
            )
            c_edit = choferes_naupa[idx_c_edit]
            ck = c_edit["id"]
            with st.container(border=True):
                ec1, ec2 = st.columns(2)
                with ec1:
                    ec_nom = st.text_input("Nombre Completo", value=c_edit.get("nombre", ""), key=f"ec_nom_{ck}")
                    ec_rfc = st.text_input("RFC", value=c_edit.get("rfc", ""), key=f"ec_rfc_{ck}")
                with ec2:
                    ec_tip = st.selectbox("Tipo Licencia", ["Estatal", "Federal"], index=0 if c_edit.get("tipo", "Estatal") == "Estatal" else 1, key=f"ec_tip_{ck}")
                    ec_lic = st.text_input("Numero Licencia", value=c_edit.get("licencia", ""), key=f"ec_lic_{ck}")
                ec_rut = st.text_area("Ruta", value=c_edit.get("ruta", ""), height=70, key=f"ec_rut_{ck}")

                bc1, bc2 = st.columns([3, 1])
                with bc1:
                    if st.button("Guardar cambios de chofer", key=f"btn_upd_ch_{ck}", type="primary", use_container_width=True):
                        if st.session_state.get("pass_cat_naupa", "") != PASSWORDS["NAUPAGAS"]:
                            st.error("Contrasena maestra incorrecta. Ingresala al final de la pagina.")
                        else:
                            if actualizar_chofer_nube(ck, {
                                "nombre": ec_nom.strip().upper(),
                                "rfc": ec_rfc.strip().upper(),
                                "tipo": ec_tip,
                                "licencia": ec_lic.strip().upper(),
                                "ruta": ec_rut.strip(),
                            }):
                                st.session_state["cat_msg_ok"] = "Cambios guardados con exito"
                                st.rerun()
                with bc2:
                    if st.button("Eliminar chofer", key=f"btn_del_ch_{ck}", use_container_width=True):
                        if st.session_state.get("pass_cat_naupa", "") != PASSWORDS["NAUPAGAS"]:
                            st.error("Contrasena maestra incorrecta. Ingresala al final de la pagina.")
                        else:
                            if eliminar_chofer_nube(ck):
                                st.session_state["cat_msg_ok"] = "Cambios guardados con exito"
                                st.rerun()

    st.markdown("---")
    st.text_input(
        "Contrasena Maestra para Guardar / Modificar / Eliminar",
        type="password",
        key="pass_cat_naupa"
    )
    if st.session_state.get("cat_msg_ok"):
        msg_ok = st.session_state.pop("cat_msg_ok")
        st.toast(msg_ok)
        st.success(msg_ok)

elif accion == "Administrar Catalogo":
    st.title(f"{empresa_activa} - Administracion de Choferes y Unidades")
    st.write("Agrega, edita o elimina operadores del catalogo con total seguridad.")
    st.markdown("---")

    tab_nuevo, tab_editar = st.tabs(["Agregar Nuevo Operador", "Modificar / Eliminar Operador Existente"])

    with tab_nuevo:
        st.subheader("Registrar Nuevo Chofer y Unidad")
        c1, c2 = st.columns(2)
        with c1:
            n_nombre = st.text_input("Nombre Completo del Chofer", key="n_nombre_new_ec")
            n_rfc = st.text_input("RFC del Chofer", key="n_rfc_new_ec")
        with c2:
            n_tipo_lic = st.selectbox("Tipo de Licencia", ["Estatal", "Federal"], key="n_tipo_lic_new_ec")
            n_num_lic = st.text_input("Numero de Licencia", key="n_num_lic_new_ec")

        n_tipo_unidad = st.selectbox("Tipo de Unidad SAT", ["Autotanque (Pipa)", "Vehículo Repartidor (Cilindrera)"], key="n_tipo_unidad_ec")
        c3, c4 = st.columns(2)
        with c3:
            n_marca = st.text_input("Marca / Modelo de la Unidad", key="n_marca_new_ec")
            n_eco = st.text_input("Numero Economico", key="n_eco_new_ec")
        with c4:
            n_placas = st.text_input("Placas", key="n_placas_new_ec")

        if n_tipo_unidad == "Autotanque (Pipa)":
            n_litros = st.number_input("Capacidad Total (Litros)", min_value=0.0, value=4000.0, step=100.0, key="n_litros_ec")
            n_cap_txt = f"{n_litros:,.0f} Lts"
            n_cap_num = float(n_litros)
            n_cant_20, n_cant_30 = 0, 0
        else:
            cc1, cc2 = st.columns(2)
            with cc1:
                n_cant_20 = st.number_input("Cantidad de Cilindros de 20 KG", min_value=0, value=19, step=1, key="n_c20_ec")
            with cc2:
                n_cant_30 = st.number_input("Cantidad de Cilindros de 30 KG", min_value=0, value=9, step=1, key="n_c30_ec")
            n_cap_txt = f"{n_cant_20} de 20 kg y {n_cant_30} de 30 kg"
            n_cap_num = 0.0

        c5, c6 = st.columns(2)
        with c5:
            n_aseg = st.text_input("Aseguradora", value="Qualitas", key="n_aseg_ec")
            n_pol = st.text_input("Numero de Poliza", key="n_pol_ec")
        with c6:
            n_ruta = st.text_input("Zonas de Reparto / Ruta", key="n_ruta_ec")

        pass_guardar_nuevo = st.text_input("Contrasena Maestra para Guardar", type="password", key="pass_save_ec")
        if st.button("Guardar Nuevo Operador", key="btn_save_ec", type="primary", use_container_width=True):
            if pass_guardar_nuevo != PASSWORDS.get(empresa_activa):
                st.error("Contrasena maestra incorrecta.")
            elif not n_nombre or not n_pol:
                st.warning("Completa nombre y poliza.")
            else:
                guardar_chofer_nube({
                    "nombre": n_nombre.strip().upper(),
                    "tipo": n_tipo_lic,
                    "rfc": n_rfc.strip().upper(),
                    "licencia": n_num_lic.strip().upper(),
                    "tipo_unidad_sat": n_tipo_unidad,
                    "marca": n_marca.strip().upper(),
                    "eco": n_eco.strip().upper(),
                    "capacidad_txt": n_cap_txt,
                    "capacidad_num": float(n_cap_num),
                    "cant_20": int(n_cant_20),
                    "cant_30": int(n_cant_30),
                    "placas": n_placas.strip().upper(),
                    "aseguradora": n_aseg.strip().upper(),
                    "poliza": n_pol.strip().upper(),
                    "ruta": n_ruta.strip(),
                    "serie": "S/N",
                    "color": "BLANCO",
                })
                st.success("Operador guardado en ECONOGAS.")
                st.rerun()

    with tab_editar:
        if CATALOGO_CHOFERES_ACTIVO:
            nombres_edit = [c["nombre"] for c in CATALOGO_CHOFERES_ACTIVO]
            sel_edit = st.selectbox("Seleccione al operador", options=nombres_edit, key="sel_op_ec")
            datos_sel = next((c for c in CATALOGO_CHOFERES_ACTIVO if c["nombre"] == sel_edit), None)
            if datos_sel:
                op_key = datos_sel.get("id") or sel_edit
                pass_mod = st.text_input("Contrasena Maestra", type="password", key=f"pass_ec_{op_key}")
                e_nombre = st.text_input("Nombre Completo", value=datos_sel.get("nombre", ""), key=f"en_ec_{op_key}")
                e_eco = st.text_input("Numero Economico", value=datos_sel.get("eco", ""), key=f"ee_ec_{op_key}")
                e_placas = st.text_input("Placas", value=datos_sel.get("placas", ""), key=f"ep_ec_{op_key}")
                e_pol = st.text_input("Numero de Poliza", value=datos_sel.get("poliza", ""), key=f"epo_ec_{op_key}")
                if st.button("Guardar cambios", key=f"btn_up_ec_{op_key}", type="primary"):
                    if pass_mod != PASSWORDS.get(empresa_activa):
                        st.error("Contrasena maestra incorrecta.")
                    else:
                        upd = dict(datos_sel)
                        upd.update({"nombre": e_nombre.strip().upper(), "eco": e_eco.strip().upper(), "placas": e_placas.strip().upper(), "poliza": e_pol.strip().upper()})
                        if actualizar_chofer_nube(datos_sel.get("id"), upd):
                            st.success("Actualizado.")
                            time_module.sleep(0.4)
                            st.rerun()

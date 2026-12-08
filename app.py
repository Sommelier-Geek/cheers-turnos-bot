import csv
import html
import io
import os
import re
import time
from datetime import date, datetime
from zoneinfo import ZoneInfo
import requests
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN", "")
PHONE_NUMBER_ID = os.environ.get("PHONE_NUMBER_ID", "")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "cheers_horarios_2026")
SHEET_CSV_URL = os.environ.get("SHEET_CSV_URL", "").strip()
CARGOS_CSV_URL = os.environ.get("CARGOS_CSV_URL", "").strip()
APPS_SCRIPT_URL = os.environ.get("APPS_SCRIPT_URL", "").strip()
GRAPH_API_URL = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"

FECHA_INICIO_SEMANA_1 = date(2026, 12, 7)
ZONA_HORARIA = ZoneInfo("America/Bogota")
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
SEMANAS_VALIDAS = ["Semana 1", "Semana 2", "Semana 3", "Semana 4", "Semana 5"]

PERSONAL_BASE = [
    {
        "id": "ENC-01",
        "cargo": "Encargado de Punto",
        "nombre": "Maximiliano D'Amico",
        "telefono": "+573021099825",
        "alias": ["maximiliano", "maxi", "encargado", "maximiliano d'amico", "enc-01"],
    },
    {
        "id": "HOS-01",
        "cargo": "Host / Cajero",
        "nombre": "Host / Cajero 1",
        "telefono": "573006777089",
        "alias": ["margarita", "maggie", "caja", "host / cajero 1", "hos-01"],
    },
    {
        "id": "SAL-01",
        "cargo": "Mesero / Servicio",
        "nombre": "Mesero 1",
        "telefono": "+573000000003",
        "alias": ["mesero 1", "sal-01"],
    },
    {
        "id": "SAL-02",
        "cargo": "Mesero / Servicio",
        "nombre": "Mesero 2",
        "telefono": "+573000000004",
        "alias": ["mesero 2", "sal-02"],
    },
    {
        "id": "SAL-03",
        "cargo": "Mesero / Servicio",
        "nombre": "Mesero 3",
        "telefono": "+573000000005",
        "alias": ["mesero 3", "sal-03"],
    },
    {
        "id": "BAR-01",
        "cargo": "Bartender",
        "nombre": "Bartender 1",
        "telefono": "+573000000006",
        "alias": ["bartender 1", "bar-01"],
    },
    {
        "id": "BAR-02",
        "cargo": "Bartender",
        "nombre": "Bartender 2",
        "telefono": "+573000000007",
        "alias": ["bartender 2", "bar-02"],
    },
]

# Cronograma de 5 semanas — Cierre 23:00 (T1, T2, T5, TP y DESCANSO)
_SEMANA_1 = {
    "ENC-01": ["T2 (12:00-19:30)", "T5 (15:30-23:00)", "T2 (12:00-19:30)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO"],
    "HOS-01": ["T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO"],
    "SAL-01": ["TP (11:00-14:30 / 19:00-23:00)", "T1 (10:30-18:00)", "DESCANSO", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "TP (11:00-14:30 / 19:00-23:00)", "T1 (10:30-18:00)"],
    "SAL-02": ["T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "TP (11:00-14:30 / 19:00-23:00)", "T1 (10:30-18:00)", "DESCANSO", "TP (11:00-14:30 / 19:00-23:00)"],
    "SAL-03": ["T1 (10:30-18:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO", "TP (11:00-14:30 / 19:00-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)"],
    "BAR-01": ["T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "DESCANSO", "T5 (15:30-23:00)"],
    "BAR-02": ["T1 (10:30-18:00)", "T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "DESCANSO", "T5 (15:30-23:00)", "T1 (10:30-18:00)"],
}

_SEMANA_2 = {
    "ENC-01": ["T5 (15:30-23:00)", "T2 (12:00-19:30)", "T5 (15:30-23:00)", "DESCANSO", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T2 (12:00-19:30)"],
    "HOS-01": ["DESCANSO", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)"],
    "SAL-01": ["T5 (15:30-23:00)", "TP (11:00-14:30 / 19:00-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO", "T5 (15:30-23:00)", "T5 (15:30-23:00)"],
    "SAL-02": ["T5 (15:30-23:00)", "T5 (15:30-23:00)", "TP (11:00-14:30 / 19:00-23:00)", "T1 (10:30-18:00)", "TP (11:00-14:30 / 19:00-23:00)", "DESCANSO", "T1 (10:30-18:00)"],
    "SAL-03": ["T1 (10:30-18:00)", "T1 (10:30-18:00)", "DESCANSO", "TP (11:00-14:30 / 19:00-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)"],
    "BAR-01": ["T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "T1 (10:30-18:00)", "DESCANSO"],
    "BAR-02": ["T1 (10:30-18:00)", "DESCANSO", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)"],
}

_SEMANA_3 = {
    "ENC-01": ["T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO", "T2 (12:00-19:30)", "T5 (15:30-23:00)", "T2 (12:00-19:30)", "T5 (15:30-23:00)"],
    "HOS-01": ["T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO", "T5 (15:30-23:00)"],
    "SAL-01": ["TP (11:00-14:30 / 19:00-23:00)", "DESCANSO", "T5 (15:30-23:00)", "TP (11:00-14:30 / 19:00-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)"],
    "SAL-02": ["T5 (15:30-23:00)", "TP (11:00-14:30 / 19:00-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "TP (11:00-14:30 / 19:00-23:00)", "T1 (10:30-18:00)", "DESCANSO"],
    "SAL-03": ["T1 (10:30-18:00)", "T5 (15:30-23:00)", "TP (11:00-14:30 / 19:00-23:00)", "DESCANSO", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)"],
    "BAR-01": ["T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "DESCANSO", "T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)"],
    "BAR-02": ["T1 (10:30-18:00)", "T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "DESCANSO"],
}

_SEMANA_4 = {
    "ENC-01": ["T2 (12:00-19:30)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO", "T5 (15:30-23:00)", "T2 (12:00-19:30)"],
    "HOS-01": ["T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO"],
    "SAL-01": ["T5 (15:30-23:00)", "TP (11:00-14:30 / 19:00-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO", "TP (11:00-14:30 / 19:00-23:00)"],
    "SAL-02": ["T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO", "TP (11:00-14:30 / 19:00-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T1 (10:30-18:00)"],
    "SAL-03": ["T1 (10:30-18:00)", "T1 (10:30-18:00)", "TP (11:00-14:30 / 19:00-23:00)", "T1 (10:30-18:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "DESCANSO"],
    "BAR-01": ["T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "T1 (10:30-18:00)", "DESCANSO", "T5 (15:30-23:00)", "T5 (15:30-23:00)"],
    "BAR-02": ["T1 (10:30-18:00)", "T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO", "T1 (10:30-18:00)"],
}

_SEMANA_5 = {
    "ENC-01": ["T5 (15:30-23:00)", "DESCANSO", "T2 (12:00-19:30)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T2 (12:00-19:30)"],
    "HOS-01": ["T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)"],
    "SAL-01": ["T5 (15:30-23:00)", "T5 (15:30-23:00)", "TP (11:00-14:30 / 19:00-23:00)", "T1 (10:30-18:00)", "T1 (10:30-18:00)", "TP (11:00-14:30 / 19:00-23:00)", "DESCANSO"],
    "SAL-02": ["DESCANSO", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "TP (11:00-14:30 / 19:00-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)"],
    "SAL-03": ["T5 (15:30-23:00)", "T1 (10:30-18:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO", "T5 (15:30-23:00)"],
    "BAR-01": ["T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "T1 (10:30-18:00)", "DESCANSO", "T1 (10:30-18:00)", "T5 (15:30-23:00)"],
    "BAR-02": ["T1 (10:30-18:00)", "T5 (15:30-23:00)", "T1 (10:30-18:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "T5 (15:30-23:00)", "DESCANSO"],
}

TURNOS_BASE = {
    "Semana 1": _SEMANA_1,
    "Semana 2": _SEMANA_2,
    "Semana 3": _SEMANA_3,
    "Semana 4": _SEMANA_4,
    "Semana 5": _SEMANA_5,
}

_CACHE_PERSONAL_TIEMPO = 0.0
_CACHE_PERSONAL = None
_CACHE_TURNOS_TIEMPO = 0.0
_CACHE_TURNOS = None


def limpiar_entrada(texto: str) -> str:
    decodificado = re.sub(
        r"\\x([0-9a-fA-F]{2})",
        lambda m: chr(int(m.group(1), 16)),
        texto or "",
    ).replace("\\/", "/")
    sin_entidades = html.unescape(decodificado)
    sin_tags = re.sub(r"<[^>]+>", " ", sin_entidades)
    sin_aviso = re.sub(
        r"\(so this file can't be opened\.[^)]*\)?",
        " ",
        sin_tags,
        flags=re.IGNORECASE,
    )
    return re.sub(r"\s+", " ", sin_aviso).strip()


def normalizar_telefono(valor: str) -> str:
    return re.sub(r"\D+", "", valor or "")


def cargar_personal() -> list:
    global _CACHE_PERSONAL_TIEMPO, _CACHE_PERSONAL
    if not CARGOS_CSV_URL:
        return PERSONAL_BASE

    ahora = time.time()
    if _CACHE_PERSONAL is not None and (ahora - _CACHE_PERSONAL_TIEMPO) < 60:
        return _CACHE_PERSONAL

    try:
        resp = requests.get(CARGOS_CSV_URL, timeout=10)
        resp.raise_for_status()
        filas_raw = list(csv.reader(io.StringIO(resp.text)))
        if len(filas_raw) < 2:
            return _CACHE_PERSONAL or PERSONAL_BASE

        encabezados = [h.strip().lower() for h in filas_raw[0]]
        idx_id = encabezados.index("id") if "id" in encabezados else 0
        idx_cargo = encabezados.index("cargo") if "cargo" in encabezados else (encabezados.index("rol") if "rol" in encabezados else 1)
        idx_nombre = encabezados.index("nombre") if "nombre" in encabezados else 2
        idx_tel = next((i for i, h in enumerate(encabezados) if h in ("telefono", "teléfono")), 3)
        idx_alias = encabezados.index("alias") if "alias" in encabezados else 4

        cargados = []
        for row in filas_raw[1:]:
            if not any(c.strip() for c in row):
                continue
            emp_id = (row[idx_id] if len(row) > idx_id else "").strip().upper()
            cargo = (row[idx_cargo] if len(row) > idx_cargo else "").strip()
            nombre = (row[idx_nombre] if len(row) > idx_nombre else "").strip()
            telefono = (row[idx_tel] if len(row) > idx_tel else "").strip()

            partes_alias = []
            if len(row) > idx_alias:
                partes_alias.append(row[idx_alias])
                if len(row) > idx_alias + 1:
                    partes_alias.extend(row[idx_alias + 1:])

            aliases = []
            for bloque in partes_alias:
                for token in str(bloque).split(","):
                    limpio = token.strip().lower()
                    if limpio and limpio not in aliases:
                        aliases.append(limpio)

            for extra in [nombre.lower(), emp_id.lower()]:
                if extra and extra not in aliases:
                    aliases.append(extra)

            if emp_id and nombre:
                cargados.append({
                    "id": emp_id,
                    "cargo": cargo,
                    "nombre": nombre,
                    "telefono": telefono,
                    "alias": aliases,
                })

        if cargados:
            _CACHE_PERSONAL = cargados
            _CACHE_PERSONAL_TIEMPO = ahora
            return _CACHE_PERSONAL
    except Exception as exc:
        print(f"Aviso leyendo cargos CSV: {exc}")

    return _CACHE_PERSONAL or PERSONAL_BASE


def cargar_turnos() -> dict:
    global _CACHE_TURNOS_TIEMPO, _CACHE_TURNOS
    if not SHEET_CSV_URL:
        return TURNOS_BASE

    ahora = time.time()
    if _CACHE_TURNOS is not None and (ahora - _CACHE_TURNOS_TIEMPO) < 60:
        return _CACHE_TURNOS

    try:
        resp = requests.get(SHEET_CSV_URL, timeout=10)
        resp.raise_for_status()
        reader = csv.DictReader(io.StringIO(resp.text))
        nuevo = {s: {} for s in SEMANAS_VALIDAS}
        for fila in reader:
            semana = (fila.get("Semana") or "").strip().title()
            emp_id = (fila.get("ID") or "").strip().upper()
            if semana in nuevo and emp_id:
                nuevo[semana][emp_id] = [(fila.get(d) or "DESCANSO").strip() for d in DIAS]
        if any(nuevo[s] for s in nuevo):
            for s in SEMANAS_VALIDAS:
                if not nuevo[s]:
                    nuevo[s] = TURNOS_BASE[s]
            _CACHE_TURNOS = nuevo
            _CACHE_TURNOS_TIEMPO = ahora
            return _CACHE_TURNOS
    except Exception as exc:
        print(f"Aviso leyendo turnos CSV: {exc}")

    return _CACHE_TURNOS or TURNOS_BASE


def buscar_por_telefono(telefono: str, personal: list) -> dict | None:
    tel_limpio = normalizar_telefono(telefono)
    if len(tel_limpio) < 7:
        return None
    for p in personal:
        p_limpio = normalizar_telefono(p.get("telefono", ""))
        if p_limpio and (tel_limpio == p_limpio or tel_limpio.endswith(p_limpio[-10:]) or p_limpio.endswith(tel_limpio[-10:])):
            return p
    return None


def buscar_por_nombre_o_alias(texto: str, personal: list) -> dict | None:
    limpio = (texto or "").strip().lower()
    if not limpio:
        return None
    for p in personal:
        if limpio == p["nombre"].lower() or limpio == p["id"].lower() or limpio in p["alias"]:
            return p
    for p in personal:
        if any(re.search(rf"\b{re.escape(a)}\b", limpio) for a in p["alias"]):
            return p
    return None


def autenticar_usuario(nombre_o_alias: str = "", telefono: str = "", mensaje: str = "", personal: list = None) -> tuple[dict | None, str | None]:
    personal = personal or cargar_personal()
    persona_tel = buscar_por_telefono(telefono, personal)
    persona_nom = buscar_por_nombre_o_alias(nombre_o_alias, personal)
    persona_msg = buscar_por_nombre_o_alias(mensaje, personal)
    tel_en_msg = buscar_por_telefono(mensaje, personal)

    if persona_tel and persona_nom and persona_tel["id"] != persona_nom["id"]:
        return None, "⚠️ El nombre y el número de teléfono no coinciden con el mismo colaborador."

    if persona_tel and persona_msg and persona_tel["id"] != persona_msg["id"]:
        return None, "⚠️ Solo puedes consultar la información asociada a tu propio nombre y número de teléfono."

    if persona_nom and persona_msg and persona_nom["id"] != persona_msg["id"]:
        return None, "⚠️ Solo puedes consultar la información asociada a tu propio nombre y número de teléfono."

    if persona_tel:
        return persona_tel, None
    if persona_nom:
        return persona_nom, None
    if tel_en_msg:
        return tel_en_msg, None
    if persona_msg:
        return persona_msg, None

    return None, None


def obtener_semana_activa(hoy: date) -> str:
    dias_transcurridos = max(0, (hoy - FECHA_INICIO_SEMANA_1).days)
    semana_absoluta = dias_transcurridos // 7
    return SEMANAS_VALIDAS[semana_absoluta % len(SEMANAS_VALIDAS)]


def obtener_turno_persona(turnos_map: dict, semana: str, emp_id: str, dia_idx: int) -> str:
    fila_turnos = turnos_map.get(semana, {}).get(emp_id) or TURNOS_BASE.get(semana, {}).get(emp_id) or ["DESCANSO"] * 7
    return fila_turnos[dia_idx]


def formato_personal_semana(semana: str, persona: dict, turnos_map: dict) -> str:
    fila_turnos = turnos_map.get(semana, {}).get(persona["id"]) or TURNOS_BASE.get(semana, {}).get(persona["id"]) or ["DESCANSO"] * 7
    lineas = [
        f"🍷 Hola *{persona['nombre']}* ({persona['cargo']}), tu programación de *{semana}* (Cierre 23:00):",
        ""
    ]
    for i, dia in enumerate(DIAS):
        turno = fila_turnos[i]
        icono = "🛑" if turno == "DESCANSO" else "•"
        lineas.append(f"{icono} *{dia}:* {turno}")
    lineas.append("")
    lineas.append("⏱️ _7.5h por jornada activa (45.0h/sem en 6 días) | Recargo nocturno desde 19:00._")
    return "\n".join(lineas)


def formato_turno_dia(semana: str, dia_idx: int, persona: dict, turnos_map: dict) -> str:
    turno = obtener_turno_persona(turnos_map, semana, persona["id"], dia_idx)
    dia_nombre = DIAS[dia_idx]
    estado = "🛑 *DESCANSO*" if turno == "DESCANSO" else f"✅ *{turno}*"
    return (
        f"📌 *TU TURNO — {dia_nombre.upper()} ({semana.upper()})*\n\n"
        f"• *Colaborador:* {persona['nombre']} ({persona['cargo']})\n"
        f"• *Programación:* {estado}"
    )


def procesar_mensaje(texto: str, telefono: str = "", nombre_o_alias: str = "") -> str:
    personal = cargar_personal()
    turnos_map = cargar_turnos()
    ahora = datetime.now(ZONA_HORARIA)
    hoy = ahora.date()
    texto_limpio = limpiar_entrada(texto)
    msg = texto_limpio.lower()

    persona, error = autenticar_usuario(
        nombre_o_alias=limpiar_entrada(nombre_o_alias),
        telefono=telefono,
        mensaje=msg,
        personal=personal,
    )
    if error:
        return error

    if not persona:
        return (
            "🔒 *Identificación requerida*\n\n"
            "Solo respondo con la información de tu propio cargo. "
            "Ingresa tu *nombre* (o alias) y tu *número de teléfono*."
        )

    semana = obtener_semana_activa(hoy)
    for s in SEMANAS_VALIDAS:
        if s.lower() in msg:
            semana = s
            break

    if "hoy" in msg:
        return formato_turno_dia(semana, hoy.weekday(), persona, turnos_map)

    if "mañana" in msg or "manana" in msg:
        manana = hoy.fromordinal(hoy.toordinal() + 1)
        return formato_turno_dia(obtener_semana_activa(manana), manana.weekday(), persona, turnos_map)

    dias_norm = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
    msg_sin_tilde = msg.replace("é", "e").replace("á", "a")
    for idx, d_norm in enumerate(dias_norm):
        if re.search(rf"\b{d_norm}\b", msg_sin_tilde):
            return formato_turno_dia(semana, idx, persona, turnos_map)

    return formato_personal_semana(semana, persona, turnos_map)


CHAT_HTML = r"""
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>CHEERS • Turnos & Crew</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {
      --brick-dark: #2a1210;
      --brick-mid: #4a1c17;
      --brick-light: #6b261e;
      --matte-black: #121214;
      --matte-card: #1b1b1f;
      --amber: #f59e0b;
      --emerald: #10b981;
      --cobalt: #38bdf8;
      --cream: #f8f3eb;
      --muted: #b8b0a4;
      --bubble-user: #24362c;
      --bubble-user-border: #10b981;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; font-family: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, sans-serif; }

    body {
      background:
        radial-gradient(circle at 18% 12%, rgba(245, 158, 11, 0.14), transparent 36%),
        radial-gradient(circle at 85% 82%, rgba(16, 185, 129, 0.12), transparent 40%),
        repeating-linear-gradient(
          0deg,
          rgba(255,255,255,0.015) 0px,
          rgba(255,255,255,0.015) 2px,
          transparent 2px,
          transparent 28px
        ),
        #0c0c0e;
      display: flex;
      justify-content: center;
      height: 100dvh;
      color: var(--cream);
    }

    .app {
      width: 100%;
      max-width: 480px;
      height: 100dvh;
      display: flex;
      flex-direction: column;
      background: var(--matte-black);
      position: relative;
      border-left: 1px solid rgba(245, 158, 11, 0.22);
      border-right: 1px solid rgba(245, 158, 11, 0.22);
      box-shadow: 0 0 40px rgba(0, 0, 0, 0.75);
      overflow: hidden;
    }

    .mosaic-stripe {
      height: 5px;
      width: 100%;
      background: linear-gradient(90deg, var(--amber) 0%, var(--amber) 34%, var(--emerald) 34%, var(--emerald) 68%, var(--cobalt) 68%, var(--cobalt) 100%);
    }

    .header {
      background:
        linear-gradient(135deg, rgba(18, 18, 20, 0.92) 0%, rgba(58, 20, 17, 0.92) 100%),
        repeating-linear-gradient(
          90deg,
          var(--brick-mid) 0px,
          var(--brick-mid) 44px,
          rgba(0,0,0,0.35) 44px,
          rgba(0,0,0,0.35) 47px
        );
      color: var(--cream);
      padding: 11px 14px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      border-bottom: 1px solid rgba(245, 158, 11, 0.28);
    }

    .header-left { display: flex; align-items: center; gap: 11px; }

    .avatar {
      width: 42px;
      height: 42px;
      border-radius: 12px;
      background: linear-gradient(145deg, var(--amber), #d97706);
      color: #121214;
      font-family: "Bebas Neue", sans-serif;
      font-size: 23px;
      letter-spacing: 0.8px;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 3px 10px rgba(245, 158, 11, 0.35);
      transform: rotate(-2deg);
      flex-shrink: 0;
    }

    .title-box h1 {
      font-family: "Bebas Neue", sans-serif;
      font-size: 24px;
      letter-spacing: 1.4px;
      line-height: 1;
      color: #fff;
      text-shadow: 1px 2px 0 rgba(0, 0, 0, 0.65);
    }

    .title-box h1 span.accent { color: var(--amber); }

    .title-box .tagline {
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.6px;
      text-transform: uppercase;
      color: #fcd34d;
      margin-top: 2px;
      display: block;
    }

    .badge-street {
      font-size: 10px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.7px;
      padding: 4px 8px;
      border-radius: 999px;
      background: rgba(16, 185, 129, 0.16);
      color: #6ee7b7;
      border: 1px solid rgba(16, 185, 129, 0.4);
      white-space: nowrap;
    }

    .auth-bar {
      background: #17171b;
      padding: 8px 12px;
      display: flex;
      gap: 8px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }

    .auth-bar input {
      flex: 1;
      padding: 7px 10px;
      border-radius: 8px;
      border: 1px solid rgba(245, 158, 11, 0.25);
      background: #222228;
      color: var(--cream);
      font-size: 12.5px;
      outline: none;
      transition: border-color 0.2s;
    }

    .auth-bar input:focus { border-color: var(--amber); }
    .auth-bar input::placeholder { color: #8e887e; }

    .messages {
      flex: 1;
      padding: 14px 12px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 9px;
      background-color: #131316;
      background-image:
        linear-gradient(to right, rgba(107, 38, 30, 0.12) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(107, 38, 30, 0.12) 1px, transparent 1px);
      background-size: 28px 14px;
    }

    .msg {
      max-width: 85%;
      padding: 9px 12px 7px;
      border-radius: 12px;
      font-size: 13.8px;
      line-height: 1.42;
      word-wrap: break-word;
      position: relative;
      box-shadow: 0 3px 10px rgba(0, 0, 0, 0.35);
    }

    .msg.bot {
      align-self: flex-start;
      background: var(--matte-card);
      color: var(--cream);
      border: 1px solid rgba(255, 255, 255, 0.08);
      border-top-left-radius: 3px;
    }

    .msg.user {
      align-self: flex-end;
      background: var(--bubble-user);
      color: #ecfdf5;
      border: 1px solid rgba(16, 185, 129, 0.4);
      border-top-right-radius: 3px;
    }

    .msg img.preview {
      max-width: 100%;
      border-radius: 8px;
      margin-bottom: 6px;
      display: block;
      border: 1px solid rgba(255,255,255,0.14);
    }

    .meta {
      font-size: 10px;
      color: var(--muted);
      text-align: right;
      margin-top: 4px;
    }

    .user .meta::after {
      content: " ✓✓";
      color: var(--cobalt);
      font-weight: 700;
    }

    .quick-bar {
      display: flex;
      gap: 6px;
      padding: 8px 10px;
      overflow-x: auto;
      background: #17171b;
      border-top: 1px solid rgba(255, 255, 255, 0.08);
      scrollbar-width: none;
    }

    .quick-bar::-webkit-scrollbar { display: none; }

    .chip {
      background: #232329;
      border: 1px solid rgba(255, 255, 255, 0.14);
      color: var(--cream);
      border-radius: 16px;
      padding: 6px 12px;
      font-size: 12px;
      font-weight: 600;
      white-space: nowrap;
      cursor: pointer;
      transition: all 0.15s ease;
    }

    .chip:hover {
      border-color: var(--amber);
      color: #fde68a;
    }

    .chip.checkin {
      background: linear-gradient(135deg, rgba(16, 185, 129, 0.22), rgba(245, 158, 11, 0.18));
      border-color: var(--emerald);
      color: #a7f3d0;
    }

    .input-bar {
      background: #141418;
      padding: 8px 10px 10px;
      display: flex;
      gap: 7px;
      align-items: center;
      border-top: 1px solid rgba(245, 158, 11, 0.18);
    }

    .input-bar input[type="text"] {
      flex: 1;
      border: 1px solid rgba(255, 255, 255, 0.12);
      border-radius: 22px;
      padding: 10px 15px;
      font-size: 14px;
      outline: none;
      background: #222228;
      color: var(--cream);
    }

    .input-bar input[type="text"]:focus { border-color: var(--amber); }
    .input-bar input[type="text"]::placeholder { color: #8e887e; }

    .cam-btn, .send-btn {
      width: 42px;
      height: 42px;
      border-radius: 50%;
      border: none;
      font-size: 17px;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      transition: transform 0.12s ease;
    }

    .cam-btn:active, .send-btn:active { transform: scale(0.95); }

    .cam-btn {
      background: #232329;
      color: #fde68a;
      border: 1px solid rgba(245, 158, 11, 0.35);
    }

    .send-btn {
      background: linear-gradient(135deg, var(--amber), #ea580c);
      color: #121214;
      font-weight: 700;
    }
  </style>
</head>
<body>
  <div class="app">
    <div class="mosaic-stripe"></div>
    <div class="header">
      <div class="header-left">
        <div class="avatar">CH</div>
        <div class="title-box">
          <h1>CHEERS <span class="accent">TURNS</span></h1>
          <span class="tagline">menos pose, más vino</span>
        </div>
      </div>
      <div class="badge-street">5 SEM • CIERRE 23:00</div>
    </div>

    <div class="auth-bar">
      <input id="nameInput" type="text" placeholder="Nombre o alias (ej. Margarita)" />
      <input id="phoneInput" type="tel" placeholder="Teléfono (ej. 57300...)" />
    </div>

    <div id="messages" class="messages"></div>

    <div class="quick-bar">
      <button class="chip checkin" onclick="abrirCamara()">📷 Registrar ingreso</button>
      <button class="chip" onclick="sendQuick('Mi horario')">Mi horario</button>
      <button class="chip" onclick="sendQuick('Hoy')">Hoy</button>
      <button class="chip" onclick="sendQuick('Mañana')">Mañana</button>
      <button class="chip" onclick="sendQuick('Semana 1')">Semana 1</button>
      <button class="chip" onclick="sendQuick('Semana 2')">Semana 2</button>
      <button class="chip" onclick="sendQuick('Semana 3')">Semana 3</button>
      <button class="chip" onclick="sendQuick('Semana 4')">Semana 4</button>
      <button class="chip" onclick="sendQuick('Semana 5')">Semana 5</button>
    </div>

    <form class="input-bar" onsubmit="handleSend(event)">
      <input id="photoInput" type="file" accept="image/*" capture="user" style="display:none" onchange="handlePhotoSelected(event)" />
      <button type="button" class="cam-btn" title="Tomar o subir foto de ingreso" onclick="abrirCamara()">📷</button>
      <input id="msgInput" type="text" placeholder="Escribe tu consulta..." autocomplete="off" />
      <button type="submit" class="send-btn">➤</button>
    </form>
  </div>

  <script>
    const messagesEl = document.getElementById("messages");
    const inputEl = document.getElementById("msgInput");
    const nameInput = document.getElementById("nameInput");
    const phoneInput = document.getElementById("phoneInput");
    const photoInput = document.getElementById("photoInput");

    const params = new URLSearchParams(window.location.search);
    if (params.get("name")) nameInput.value = params.get("name");
    if (params.get("phone")) phoneInput.value = params.get("phone");

    function formatWhatsAppText(text) {
      return text
        .replace(/&/g, "&").replace(/</g, "<").replace(/>/g, ">")
        .replace(/\*(.*?)\*/g, "<strong>$1</strong>")
        .replace(/_(.*?)_/g, "<em>$1</em>")
        .replace(/\n/g, "<br>");
    }

    function horaActual() {
      return new Date().toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit" });
    }

    function addBubble(text, sender, imageDataUrl = null) {
      const div = document.createElement("div");
      div.className = "msg " + sender;
      const imgHtml = imageDataUrl ? '<img class="preview" src="' + imageDataUrl + '" alt="Foto ingreso" />' : '';
      div.innerHTML = imgHtml + formatWhatsAppText(text) + '<div class="meta">' + horaActual() + '</div>';
      messagesEl.appendChild(div);
      messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function abrirCamara() {
      photoInput.click();
    }

    function comprimirImagen(file) {
      return new Promise((resolve) => {
        const reader = new FileReader();
        reader.onload = (ev) => {
          const img = new Image();
          img.onload = () => {
            const canvas = document.createElement("canvas");
            const maxW = 900;
            const scale = Math.min(1, maxW / img.width);
            canvas.width = img.width * scale;
            canvas.height = img.height * scale;
            const ctx = canvas.getContext("2d");
            ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
            resolve(canvas.toDataURL("image/jpeg", 0.78));
          };
          img.src = ev.target.result;
        };
        reader.readAsDataURL(file);
      });
    }

    async function handlePhotoSelected(e) {
      const file = e.target.files[0];
      if (!file) return;
      const dataUrl = await comprimirImagen(file);
      addBubble("📸 Registro de ingreso a turno", "user", dataUrl);
      photoInput.value = "";

      try {
        const res = await fetch("/api/checkin", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            name: nameInput.value,
            phone: phoneInput.value,
            image_data_url: dataUrl
          })
        });
        const data = await res.json();
        addBubble(data.reply, "bot");
      } catch (err) {
        addBubble("⚠️ Error subiendo el registro de ingreso.", "bot");
      }
    }

    async function sendMessage(text) {
      if (!text.trim()) return;
      addBubble(text, "user");
      inputEl.value = "";
      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: text,
            name: nameInput.value,
            phone: phoneInput.value
          })
        });
        const data = await res.json();
        addBubble(data.reply, "bot");
      } catch (e) {
        addBubble("⚠️ Error de conexión con el servidor.", "bot");
      }
    }

    function handleSend(e) {
      e.preventDefault();
      sendMessage(inputEl.value);
    }

    function sendQuick(text) {
      sendMessage(text);
    }

    addBubble("🍷 *Cheers!* Ingresa tu *nombre* (o alias) y *teléfono* arriba para ver tu turno o marcar *📷 Registrar ingreso*.", "bot");
  </script>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def home_chat():
    return render_template_string(CHAT_HTML)


@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    mensaje = limpiar_entrada(data.get("message", ""))
    nombre = limpiar_entrada(data.get("name", ""))
    telefono = data.get("phone", "")
    respuesta = procesar_mensaje(mensaje, telefono=telefono, nombre_o_alias=nombre)
    return jsonify({"reply": respuesta})


@app.route("/api/checkin", methods=["POST"])
def api_checkin():
    data = request.get_json(silent=True) or {}
    personal = cargar_personal()
    turnos_map = cargar_turnos()

    persona, error = autenticar_usuario(
        nombre_o_alias=limpiar_entrada(data.get("name", "")),
        telefono=data.get("phone", ""),
        personal=personal,
    )
    if error or not persona:
        return jsonify({"reply": error or "⚠️ Ingresa tu nombre y teléfono registrados para marcar ingreso."}), 400

    ahora = datetime.now(ZONA_HORARIA)
    hoy = ahora.date()
    semana = obtener_semana_activa(hoy)
    turno_hoy = obtener_turno_persona(turnos_map, semana, persona["id"], hoy.weekday())
    fecha_str = ahora.strftime("%Y-%m-%d")
    hora_str = ahora.strftime("%H:%M:%S")
    image_data_url = data.get("image_data_url") or ""

    if not APPS_SCRIPT_URL:
        return jsonify({
            "reply": (
                f"⚠️ Foto recibida de *{persona['nombre']}* ({hora_str}), pero falta configurar "
                "`APPS_SCRIPT_URL` en Render para guardarla en Google Sheets."
            )
        })

    image_base64 = ""
    mime_type = "image/jpeg"
    if "," in image_data_url:
        header, image_base64 = image_data_url.split(",", 1)
        if ":" in header and ";" in header:
            mime_type = header.split(":", 1)[1].split(";", 1)[0]

    payload = {
        "fecha": fecha_str,
        "hora": hora_str,
        "user_id": persona["id"],
        "nombre": persona["nombre"],
        "rol": persona["cargo"],
        "turno_programado": turno_hoy,
        "image_base64": image_base64,
        "mime_type": mime_type,
    }

    try:
        resp = requests.post(APPS_SCRIPT_URL, json=payload, timeout=20)
        res_json = resp.json()
        if res_json.get("ok"):
            return jsonify({
                "reply": (
                    f"✅ *Ingreso registrado en Google Sheets*\n"
                    f"• *Colaborador:* {persona['nombre']} ({persona['cargo']})\n"
                    f"• *Fecha y hora:* {fecha_str} — {hora_str}\n"
                    f"• *Turno hoy:* {turno_hoy}\n"
                    f"• *Evidencia:* Foto guardada en Drive"
                )
            })
        return jsonify({"reply": f"⚠️ Google Sheets devolvió un error: {res_json.get('error', 'desconocido')}"})
    except Exception as exc:
        return jsonify({"reply": f"⚠️ Error conectando con Google Sheets: {exc}"})

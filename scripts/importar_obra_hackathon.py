"""Importa la obra ficticia de la Hack 2026 CChC a ``config/obra_demo.yaml``.

Lee los Excel originales del paquete de la organización (presupuesto y carta Gantt)
y guarda solo lo que usa el agente de soluciones: partidas de terminaciones con su
precio unitario, actividades de terminaciones por piso con holgura, ruta crítica y
avance a la fecha de corte, y los hitos de recepción.

Los Excel no se suben al repositorio: son de la organización y la app no los necesita
en tiempo de ejecución. Todo el contenido es FICTICIO (lo dice cada hoja).

Uso (requiere ``pip install openpyxl``):
    python scripts/importar_obra_hackathon.py \\
        --presupuesto 01_Presupuesto_B_Condominio_Parque_Los_Boldos.xlsx \\
        --gantt 02_Carta_Gantt_B_Condominio_Parque_Los_Boldos.xlsx \\
        --salida config/obra_demo.yaml
"""

from __future__ import annotations

import argparse
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

import yaml

# Partidas del presupuesto que el agente cruza con los hallazgos de terminaciones.
PARTIDAS = ("4.4", "4.6", "4.7", "4.8", "4.10", "4.12", "4.13", "4.15", "6.1")
# Actividades del Gantt: terminaciones por piso (4.<piso>.<n>) e hitos de cierre.
ACTIVIDAD_PISO_RE = re.compile(r"^4\.(\d)\.(\d)$")
HITOS = ("9.1", "9.2", "9.3", "9.4")


def _fecha(value: Any) -> str | None:
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return None


def _num(value: Any, digits: int = 4) -> float:
    return round(float(value or 0), digits)


def leer_presupuesto(path: Path) -> dict[str, Any]:
    import openpyxl

    wb = openpyxl.load_workbook(path, data_only=True)
    resumen = wb["Resumen"]
    titulo = str(resumen["A2"].value or "")
    nombre, _, ubicacion = titulo.partition("–")
    total_uf = total_clp = None
    for row in resumen.iter_rows(values_only=True):
        if row and "TOTAL CON IVA" in row:
            nums = [c for c in row if isinstance(c, (int, float))]
            total_uf, total_clp = nums[0], nums[1]
    uf = None
    for row in wb["Parámetros"].iter_rows(values_only=True):
        if row and row[0] == "uf":
            uf = int(row[2])
    partidas: dict[str, Any] = {}
    for row in wb["Presupuesto"].iter_rows(min_row=6, values_only=True):
        item = str(row[0] or "").strip()
        if item in PARTIDAS:
            partidas[item] = {
                "descripcion": str(row[1]).strip(),
                "unidad": str(row[2]).strip(),
                "cantidad": _num(row[3], 2),
                "pu_uf": _num(row[4]),
                "total_uf": _num(row[5], 1),
            }
    faltan = sorted(set(PARTIDAS) - set(partidas))
    if faltan or uf is None:
        raise SystemExit(f"Presupuesto incompleto: faltan partidas {faltan} o el valor UF.")
    return {
        "nombre": nombre.strip(),
        "ubicacion": ubicacion.strip(),
        "uf_clp": uf,
        "total_con_iva_uf": _num(total_uf, 0),
        "total_con_iva_clp": int(total_clp or 0),
        "partidas": partidas,
    }


def leer_gantt(path: Path) -> dict[str, Any]:
    import openpyxl

    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb["Programa"]
    inicio_obra = _fecha(ws["C5"].value)
    fecha_corte = _fecha(ws["F5"].value)
    actividades: list[dict[str, Any]] = []
    hitos: list[dict[str, Any]] = []
    for row in ws.iter_rows(min_row=7, values_only=True):
        if not isinstance(row[0], int):
            continue
        edt = str(row[1]).strip()
        base = {
            "edt": edt,
            "nombre": str(row[2]).strip(),
            "inicio": _fecha(row[5]),
            "fin": _fecha(row[6]),
            "holgura_dh": int(row[7] or 0),
            "critica": str(row[8]).strip().lower().startswith("s"),
        }
        match = ACTIVIDAD_PISO_RE.match(edt)
        if match:
            actividades.append(
                {
                    **base,
                    "piso": int(match.group(1)),
                    "duracion_dh": int(row[3] or 0),
                    "avance_plan_pct": round(float(row[9] or 0) * 100),
                    "avance_real_pct": round(float(row[10] or 0) * 100),
                }
            )
        elif edt in HITOS:
            hitos.append({k: base[k] for k in ("edt", "nombre", "inicio", "fin", "critica")})
    spi = None
    for row in wb["Curva S"].iter_rows(values_only=True):
        if row and row[0] == "SPI al corte":
            spi = round(float(row[1]), 2)
    return {
        "inicio_obra": inicio_obra,
        "fecha_corte": fecha_corte,
        "spi_corte": spi,
        "actividades": actividades,
        "hitos": hitos,
    }


def construir(presupuesto: dict[str, Any], gantt: dict[str, Any]) -> dict[str, Any]:
    pisos = sorted({a["piso"] for a in gantt["actividades"]})
    return {
        "obra_version": "1.0.0",
        "ficticio": True,
        "fuente": (
            "Paquete de documentos tipo de la Hack 2026 CChC (FICTICIO, no válido para "
            "construcción): 01_Presupuesto y 02_Carta_Gantt del proyecto B."
        ),
        "obra_id": "LOS-BOLDOS",
        "nombre": presupuesto["nombre"],
        "ubicacion": presupuesto["ubicacion"],
        "uf_clp": presupuesto["uf_clp"],
        "total_con_iva_uf": presupuesto["total_con_iva_uf"],
        "inicio_obra": gantt["inicio_obra"],
        "fecha_corte": gantt["fecha_corte"],
        "spi_corte": gantt["spi_corte"],
        "pisos": pisos,
        # Unidad DEPTO-<piso><nn>: 4 departamentos por piso (ficha del proyecto).
        "unidades": [f"DEPTO-{p}{n:02d}" for p in pisos for n in range(1, 5)],
        # Qué actividad del Gantt (sufijo del EDT 4.<piso>.<sufijo>) y qué partida del
        # presupuesto corresponden a cada paso de inspección o especialidad.
        "cruce_pasos": {
            "CERAMICA_ADHERENCIA": {"actividad": 5, "partida": "4.4"},
            "SELLO_SILICONA_TINA": {"actividad": 4, "partida": "4.15"},
            "PENDIENTE_DESAGUE": {"actividad": 5, "partida": "4.4"},
        },
        "cruce_especialidades": {
            "REVESTIMIENTOS": {"actividad": 3, "partida": "4.7"},
            "GASFITERIA_SELLOS": {"actividad": 4, "partida": "4.15"},
            "ELECTRICIDAD": {"actividad": 4, "partida": "6.1"},
            "MUEBLES_TERMINACIONES": {"actividad": 4, "partida": "4.13"},
            "TERMINACIONES_GENERALES": {"actividad": 3, "partida": "4.8"},
        },
        "partidas": presupuesto["partidas"],
        "actividades": gantt["actividades"],
        "hitos": gantt["hitos"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--presupuesto", type=Path, required=True)
    parser.add_argument("--gantt", type=Path, required=True)
    parser.add_argument("--salida", type=Path, default=Path("config/obra_demo.yaml"))
    args = parser.parse_args()
    data = construir(leer_presupuesto(args.presupuesto), leer_gantt(args.gantt))
    cabecera = (
        "# Obra de la demo: generado por scripts/importar_obra_hackathon.py desde los Excel\n"
        "# de la Hack 2026 CChC. DATOS FICTICIOS: no editar a mano, regenerar.\n"
    )
    args.salida.write_text(
        cabecera + yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8",
    )
    print(f"Escrito {args.salida}: {len(data['actividades'])} actividades, {len(data['partidas'])} partidas.")


if __name__ == "__main__":
    main()

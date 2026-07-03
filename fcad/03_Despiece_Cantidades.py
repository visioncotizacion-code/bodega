# -*- coding: utf-8 -*-
"""
Autor: Ing. Angel Torres
Proyecto: Bodega Industrial - Sistema BIM Paramétrico
Módulo: 03_Despiece_Cantidades.py

AVISO LEGAL: Este documento presenta un bosquejo paramétrico generado
por software y NO constituye un documento oficial. Requiere revisión,
firma y verificación de un ingeniero estructural matriculado antes de
cualquier uso constructivo.
"""

import os
import sys
import math
import json
from dataclasses import dataclass

@dataclass
class ParametrosMortero:
    vol_saco_cemento_m3: float = 0.033 # 1 saco de 50kg de cemento gris = 33 litros
    mortero_por_m2_muro: float = 0.025  # m3 de mortero por m2 de muro N5
    rendimiento_bloque_n5: float = 15.5 # unidades por m2
    area_teja_util_m2: float = 5.70    # 0.95 m ancho util * 6.0 m largo

PM = ParametrosMortero()

def calcular_despiece_cantidades(ruta_json_origen, ruta_json_destino):
    if not os.path.exists(ruta_json_origen):
        print(f"Error: No se encontró el archivo de datos intermedio: {ruta_json_origen}")
        return

    with open(ruta_json_origen, "r") as f:
        datos = json.load(f)

    # 1. Acero Estructural (unidades de 6 metros comerciales, math.ceil)
    perfiles_acero = {
        "PTE_150x100x5": datos.get("longitudes_pte_150x100", 0.0),
        "PTE_80x80x4": datos.get("longitudes_pte_80x80", 0.0),
        "PTE_160x40x4": datos.get("longitudes_pte_160x40", 0.0),
        "C200_Correas": datos.get("longitudes_c200", 0.0),
        "IPE300_Perimetrales": datos.get("longitudes_ipe300", 0.0),
        "PTE_200x100x5_Doble": datos.get("longitudes_pte200x100", 0.0)
    }

    cant_tubos_6m = {}
    for perf, long_m in perfiles_acero.items():
        cant_tubos_6m[perf] = math.ceil(long_m / 6.0)

    # 2. Cubierta (Tejas Tj Rojo 1.01x6m, ancho útil = 0.95m)
    area_techo = datos.get("area_cubierta_m2", 0.0)
    cant_tejas = math.ceil(area_techo / PM.area_teja_util_m2)

    # 3. Mampostería (Bloque N5 12x20x30cm)
    area_muro = datos.get("area_muros_m2", 0.0)
    cant_bloques_n5 = math.ceil(area_muro * PM.rendimiento_bloque_n5)

    # 4. Mortero de pega/pañete (Proporción 1:3 Cemento:Arena)
    vol_mortero = area_muro * PM.mortero_por_m2_muro
    vol_arena = vol_mortero * (3.0 / 4.0)
    vol_cemento = vol_mortero * (1.0 / 4.0)
    sacos_cemento = math.ceil(vol_cemento / PM.vol_saco_cemento_m3)

    # 5. Acero de Refuerzo (varillas comerciales de 6 m, por diámetro)
    rebar_varillas = {
        "Varilla_1_2": datos.get("longitud_varilla_1_2", 0.0),
        "Varilla_5_8": datos.get("longitud_varilla_5_8", 0.0),
        "Varilla_3_8": datos.get("longitud_varilla_3_8", 0.0),
    }

    cant_varillas_6m = {}
    for diam, long_m in rebar_varillas.items():
        cant_varillas_6m[diam] = math.ceil(long_m / 6.0)

    # 6. Concreto total (Zapatas, Pedestales, Vigas, Columnetas, Dinteles, Contrapiso)
    concreto_vol_total = (
        datos.get("volumen_concreto_zapatas", 0.0) +
        datos.get("volumen_concreto_pedestales", 0.0) +
        datos.get("volumen_concreto_vigasant", 0.0) +
        datos.get("volumen_concreto_columnetas", 0.0) +
        datos.get("volumen_concreto_dinteles", 0.0) +
        datos.get("volumen_concreto_contrapiso", 0.0)
    )

    cantidades_finales = {
        "acero_estructural_tubos_6m": cant_tubos_6m,
        "cubierta_tejas_rojas_6m": cant_tejas,
        "mamposteria_bloques_n5": cant_bloques_n5,
        "mortero_vol_total_m3": vol_mortero,
        "mortero_arena_m3": vol_arena,
        "mortero_cemento_sacos_50kg": sacos_cemento,
        "refuerzo_varillas_6m": cant_varillas_6m,
        "concreto_volumen_total_m3": concreto_vol_total,
        "conteo_pernos_a325": datos.get("conteo_pernos_a325", 0),
        "conteo_pernos_anclaje": datos.get("conteo_pernos_anclaje", 0),
    }

    with open(ruta_json_destino, "w") as f:
        json.dump(cantidades_finales, f, indent=4)

    print("==========================================================")
    print("RESUMEN DE CANTIDADES DE OBRA (LOD 500)")
    print("==========================================================")
    print(f"Tejas Tj Rojo 1.01x6m: {cant_tejas} unidades")
    print(f"Bloques N5 (12x20x30cm): {cant_bloques_n5} unidades")
    print(f"Volumen de Mortero Total: {vol_mortero:.3f} m³")
    print(f"  -> Arena Gris de Pega: {vol_arena:.3f} m³")
    print(f"  -> Cemento Gris (Sacos 50kg): {sacos_cemento} sacos")
    print(f"Volumen de Concreto Estructural Total: {concreto_vol_total:.3f} m³")
    print("Tubos de Acero Estructural (6 metros):")
    for perf, cant in cant_tubos_6m.items():
        print(f"  -> {perf}: {cant} unidades")
    print("Varillas de Refuerzo Concrete (6 metros):")
    for diam, cant in cant_varillas_6m.items():
        print(f"  -> {diam}: {cant} unidades")
    print("==========================================================")

if __name__ == "__main__":
    ruta_origen = "/home/brahian/Escritorio/bodega juan/fcad/bodega_datos.json"
    ruta_destino = "/home/brahian/Escritorio/bodega juan/fcad/cantidades_finales.json"
    calcular_despiece_cantidades(ruta_origen, ruta_destino)

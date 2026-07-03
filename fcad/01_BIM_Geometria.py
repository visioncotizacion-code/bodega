# -*- coding: utf-8 -*-
# type: ignore  # noqa: F401 E402
# pyrefly: ignore
# flake8: noqa
#
# ================================================================================
#   BODEGA INDUSTRIAL TIPO SHED CON MONITOR CENTRAL
#   Modulo 1 de 5: 01_BIM_Geometria.py
#   Nivel de Detalle: BIM LOD 500 (Construccion)
#
#   Autor:      Ing. Angel Torres
#   Sistema:    FreeCAD 1.x / Python 3.x / API Part + Draft + ObjectsFem
#   Normativa:  NSR-10 / AISC 360 / AISI S100 / NTC-2017
#
#   AVISO LEGAL: Este documento presenta un bosquejo parametrico y no un
#   documento oficial. Requiere verificacion de un ingeniero estructural.
# ================================================================================
#
# NOTA PARA EL LINTER (Pyrefly / Pylance / Flake8):
#   Los modulos FreeCAD, Part y Draft SOLO existen dentro del interprete
#   Python interno de FreeCAD (Flatpak org.freecad.FreeCAD >= 1.0).
#   Todos los errores 'Cannot find module FreeCAD/Part/Draft' son
#   FALSOS POSITIVOS del linter externo y deben ser ignorados.
#   El archivo pasa ast.parse() y la ejecucion dentro de FreeCAD es correcta.
# ================================================================================

# ──────────────────────────────────────────────────────────────────────────────
# IMPORTACIONES ESTÁNDAR (disponibles fuera de FreeCAD para autocompletar IDE)
# ──────────────────────────────────────────────────────────────────────────────
from __future__ import annotations
import os
import math
import json
from dataclasses import dataclass, field
from typing import List, Tuple, Optional

# ──────────────────────────────────────────────────────────────────────────────
# IMPORTACIONES DE FREECAD  (solo disponibles dentro del entorno FreeCAD)
# Los errores "Cannot find module" son falsos positivos del linter externo.
# FreeCAD posee su propio intérprete Python con estos módulos pre-cargados.
# ──────────────────────────────────────────────────────────────────────────────
try:
    import FreeCAD as App       # noqa: F401
    import Part                 # noqa: F401
    import Draft                # noqa: F401
    _FREECAD_AVAILABLE = True
except ImportError:
    _FREECAD_AVAILABLE = False  # Modo IDE — sin ejecución real


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 1: DATACLASS CENTRAL DE PARÁMETROS (anti-NameError global)
# ══════════════════════════════════════════════════════════════════════════════
@dataclass
class ParametrosBodega:
    """
    Clase única de configuración. Todos los parámetros de la bodega residen
    aquí. NO existen variables globales en este módulo — todo se pasa
    explícitamente como argumento.

    Convención de unidades en la dataclass: METROS.
    Convención en el modelo 3D FreeCAD:     MILÍMETROS (× 1000).
    """

    # ── Planta General ────────────────────────────────────────────────────────
    luz_x_m: float = 23.01          # Ancho total edificio (eje A → C)
    largo_y_m: float = 23.00        # Largo total edificio (eje 1 → 5)
    num_bahias_x: int = 2           # Bahías en X: [A→B] y [B→C]
    num_ejes_y: int = 5             # Ejes Y: 0, 5.75, 11.50, 17.25, 23.00 m
    ejes_y_m: List[float] = field(
        default_factory=lambda: [0.0, 5.75, 11.50, 17.25, 23.00]
    )

    # ── Cotas Altimétricas (m, referencia 0.00 = top del pedestal) ───────────
    z_base_m: float = 0.0
    altura_alero_m: float = 4.75    # Z alero (cabeza columna perimetral)
    z_cresta_oeste_m: float = 11.07 # Z cuerda sup. oeste (calculado)
    z_cresta_este_m: float = 8.10   # Z cuerda sup. este
    z_alero_oeste_m: float = 5.33   # Z arranque cuerda oeste en X=0
    z_alero_este_m: float = 5.33    # Z arranque cuerda este en X=23
    z_valle_m: float = 6.02         # Z valle monitor (columna B)
    altura_monitor_m: float = 2.97  # Altura monitor claristorio (z_cresta_O - z_valle)

    # ── Columnas Perimetrales IPE-300 (mm) ───────────────────────────────────
    col_p_peralte: float = 300.0
    col_p_ala: float = 150.0
    col_p_tf: float = 10.7          # Espesor ala
    col_p_tw: float = 7.1           # Espesor alma
    col_p_r: float = 15.0           # Radio filete

    # ── Columna Central Doble PTE 200×100×5 mm (Eje B) ───────────────────────
    col_c_h: float = 200.0          # Peralte del tubo
    col_c_b: float = 100.0          # Ancho del tubo
    col_c_t: float = 5.0            # Espesor de pared
    col_c_sep: float = 10.0         # Separación entre las dos almas (mm)

    # ── Cerchas Warren tipo Shed ──────────────────────────────────────────────
    cercha_cuerda_h: float = 150.0  # Peralte cuerda (PTE 150×100×5)
    cercha_cuerda_b: float = 100.0
    cercha_cuerda_t: float = 5.0
    cercha_diag_h: float = 80.0     # Diagonal/montante (PTE 80×80×4)
    cercha_diag_b: float = 80.0
    cercha_diag_t: float = 4.0
    cercha_paneles: int = 8         # Paneles por faldón (→ 8 diagonales)
    cartela_t: float = 12.0         # Espesor gusset (mm)
    cartela_w: float = 300.0        # Lado mayor del gusset cuadrado (mm)

    # ── Vigas de Amarre Metálicas (PTE 160×40×4) ─────────────────────────────
    amarre_h: float = 160.0
    amarre_b: float = 40.0
    amarre_t: float = 4.0

    # ── Correas de Cubierta C200 (conformado en frío) ─────────────────────────
    correa_h: float = 200.0
    correa_b: float = 65.0
    correa_t: float = 3.0

    # ── Templetes de Arriostramiento (ángulo + diagonal redondo) ─────────────
    templete_diam: float = 25.4     # Ø barra redonda (mm)

    # ── Cimentación (m) ──────────────────────────────────────────────────────
    df_m: float = -1.20             # Profundidad de desplante (negativa)
    # Zapatas perimetrales
    zap_p_l: float = 1.80           # Largo/ancho zapata perimetral (m)
    zap_p_h: float = 0.40           # Espesor zapata perimetral (m)
    # Zapatas centrales
    zap_c_l: float = 2.40           # Largo/ancho zapata central (m)
    zap_c_h: float = 0.60           # Espesor zapata central (m)
    # Pedestales
    ped_p_w: float = 0.50           # Sección pedestal perimetral (m)
    ped_c_w: float = 0.60           # Sección pedestal central (m)
    # Vigas de cimentación
    vig_cim_b: float = 0.30         # Base viga cimentación (m)
    vig_cim_h: float = 0.40         # Peralte viga cimentación (m)
    # Placa/contrapiso
    placa_t: float = 0.20           # Espesor contrapiso (m) — 20 cm
    malla_diam: float = 0.006       # Ø malla electrosoldada (m) — 6 mm
    malla_sep: float = 0.15         # Separación malla (m) — 15 cm

    # ── Acero de Refuerzo ─────────────────────────────────────────────────────
    rb_zap_diam: float = 0.01588    # Ø zapata: No. 5 / 5/8" (m)
    rb_ped_diam: float = 0.01588    # Ø pedestal: No. 5 / 5/8" (m)
    rb_est_diam: float = 0.00952    # Ø estribos: No. 3 / 3/8" (m)
    rb_vig_diam: float = 0.01270    # Ø vigas amarre: No. 4 / 1/2" (m)
    recub_m: float = 0.075          # Recubrimiento libre (m)
    sep_bar: float = 0.15           # Separación barras en parrilla (m)

    # ── Mampostería Bloque N5 ─────────────────────────────────────────────────
    muro_t: float = 0.12            # Espesor muro (12 cm)
    muro_h: float = 4.75            # Altura muro hasta alero
    col_t_w: float = 0.20           # Sección columneta confinamiento (m)
    col_t_sep: float = 2.875        # Separación entre columnetas (m)
    dintel_h: float = 0.20          # Altura dintel (m)
    # Aberturas fachada frontal (Y=0)
    puerta_w: float = 1.00
    puerta_h: float = 2.10
    # Portones fachada trasera (Y=23)
    porton_w: float = 4.50
    porton_h: float = 4.00
    n_portones: int = 4

    # ── Pernos ────────────────────────────────────────────────────────────────
    perno_a325_d: float = 19.05     # Ø perno A325M 3/4" (mm)
    perno_f1554_d: float = 25.40    # Ø perno anclaje F1554 1" (mm)
    perno_emb: float = 0.60         # Longitud de empotramiento (m)

    # ── Placas Base ───────────────────────────────────────────────────────────
    placa_base_p_l: float = 300.0   # Placa perimetral (mm)
    placa_base_p_t: float = 20.0
    placa_base_c_l: float = 400.0   # Placa central (mm)
    placa_base_c_t: float = 25.0

    # ── Pasarela de Mantenimiento (Eje B, Valle Monitor) ─────────────────────
    pas_ancho: float = 0.80         # Ancho útil pasarela (m)
    pas_mensula: float = 0.40       # Vuelo ménsula al oeste (m)
    pas_baranda_h: float = 1.05     # Altura pasamanos (m)
    pas_tubo_d: float = 48.0        # Ø tubo pasamanos (mm)
    pas_grating_t: float = 0.040    # Espesor placa grating (m) — extrusión única


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 2: PALETA DE COLORES Y FUNCIONES AUXILIARES
# ══════════════════════════════════════════════════════════════════════════════
COLOR = {
    "conc_limpio":  (0.88, 0.88, 0.88),   # Gris claro — concreto
    "conc_armado":  (0.78, 0.78, 0.78),   # Gris medio — concreto armado
    "bloque":       (0.68, 0.38, 0.28),   # Terracota — mampostería
    "acero_estruc": (0.18, 0.18, 0.22),   # Gris oscuro — acero estructural
    "rebar_long":   (0.60, 0.10, 0.10),   # Rojo oscuro — refuerzo longitudinal
    "rebar_est":    (0.18, 0.35, 0.65),   # Azul acero — estribos
    "placa_acero":  (0.38, 0.40, 0.44),   # Gris plata — placas/gussets
    "perno_gold":   (0.85, 0.72, 0.20),   # Dorado — tornillería/anclajes
    "malla":        (0.40, 0.55, 0.70),   # Azul grisáceo — malla electrosoldada
    "grating":      (0.30, 0.32, 0.36),   # Gris antracita — grating tramex
    "baranda":      (0.20, 0.20, 0.24),   # Casi negro — barandas tubulares
    "col_central":  (0.70, 0.72, 0.75),   # Gris plateado — columna doble B
}

MM = 1000.0  # Factor de conversión m → mm para FreeCAD


def V(x_m: float, y_m: float = 0.0, z_m: float = 0.0) -> "App.Vector":
    """Convierte coordenadas en metros a FreeCAD.Vector en mm."""
    return App.Vector(x_m * MM, y_m * MM, z_m * MM)


def set_color(obj, rgb: Tuple[float, float, float]) -> None:
    """
    Aplica color al ViewObject. Totalmente seguro ante AttributeError
    (p.ej. cuando FreeCAD corre en modo consola sin GUI).
    """
    try:
        if hasattr(obj, "ViewObject") and obj.ViewObject is not None:
            obj.ViewObject.ShapeColor = rgb
            obj.ViewObject.LineColor = (0.08, 0.08, 0.08)
            obj.ViewObject.LineWidth = 1.0
    except (AttributeError, RuntimeError):
        pass


def add_feature(doc, shape, name: str, color_key: str,
                group=None) -> "Part.Feature":
    """Agrega una Part::Feature al documento, asigna forma, color y grupo."""
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    set_color(obj, COLOR[color_key])
    if group is not None:
        group.addObject(obj)
    return obj


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 3: DICCIONARIO DE MÉTRICAS (datos crudos para Módulo 3 y 5)
# ══════════════════════════════════════════════════════════════════════════════
def init_metricas() -> dict:
    """
    Inicializa el diccionario de métricas con todas las claves en cero.
    Este dict se va poblando durante el modelado y se serializa a JSON al final.
    """
    return {
        # Acero estructural — longitudes en metros
        "m_pte_150x100x5":   0.0,
        "m_pte_80x80x4":     0.0,
        "m_pte_160x40x4":    0.0,
        "m_pte_200x100x5":   0.0,
        "m_ipe300":          0.0,
        "m_c200":            0.0,
        "m_templete_25mm":   0.0,
        # Pasarela
        "m_mensulas_pasarela": 0.0,
        "m2_grating":          0.0,
        "m_baranda_tubo48":    0.0,
        # Cubierta
        "m2_cubierta_exacta":  0.0,
        # Concreto — volúmenes en m³
        "m3_zapatas":        0.0,
        "m3_pedestales":     0.0,
        "m3_vigas_cim_x":    0.0,
        "m3_vigas_cim_y":    0.0,
        "m3_contrapiso":     0.0,
        "m3_columnetas":     0.0,
        "m3_dinteles":       0.0,
        # Mampostería
        "m2_muros":          0.0,
        # Acero de refuerzo — longitudes en metros
        "m_rb_5_8":          0.0,   # No. 5 (5/8")
        "m_rb_1_2":          0.0,   # No. 4 (1/2")
        "m_rb_3_8":          0.0,   # No. 3 (3/8") — estribos
        "m_malla_6mm":       0.0,   # Malla electrosoldada 6 mm
        # Tornillería — conteos
        "n_pernos_a325":     0,
        "n_pernos_anclaje":  0,
    }


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 4: GEOMETRÍA DE SECCIONES — PRIMITIVAS REUTILIZABLES
# ══════════════════════════════════════════════════════════════════════════════

def _perfil_tubo_rectangular(L_mm: float, H: float, B: float,
                             t: float) -> "Part.Shape":
    """
    Genera un perfil PTE (tubo rectangular) extruido a lo largo del eje X local.
    Centrado en el origen, listo para ser posicionado con Placement.

    Args:
        L_mm: Longitud de la barra (mm).
        H:    Peralte (dimensión Z).
        B:    Ancho (dimensión Y).
        t:    Espesor de pared (mm).
    """
    outer = Part.makeBox(L_mm, B, H,
                         App.Vector(0, -B / 2.0, -H / 2.0))
    inner = Part.makeBox(L_mm + 2.0, B - 2 * t, H - 2 * t,
                         App.Vector(-1.0, -(B - 2 * t) / 2.0, -(H - 2 * t) / 2.0))
    return outer.cut(inner)


def _orientar_barra(forma, p1: "App.Vector",
                    p2: "App.Vector") -> "Part.Shape":
    """
    Traslada y rota una barra generada a lo largo del eje X local
    para que quede entre p1 y p2 en el espacio 3D.
    """
    v = p2 - p1
    L = v.Length
    if L < 1.0:
        return None
    rot = App.Rotation(App.Vector(1, 0, 0), v.normalize())
    forma.Placement = App.Placement(p1, rot)
    return forma


# ── Barra de Acero (cilindro) ─────────────────────────────────────────────────
def crear_barra_acero(doc, grp, p1, p2, diam_m: float,
                      nombre: str, metricas: dict,
                      clave_m: str, color_k: str = "rebar_long") -> None:
    """Modela una barra cilíndrica de refuerzo entre p1 y p2 (mm)."""
    v = p2 - p1
    L = v.Length
    if L < 1.0:
        return
    r_mm = diam_m * MM / 2.0
    cil = Part.makeCylinder(r_mm, L)
    rot = App.Rotation(App.Vector(0, 0, 1), v.normalize())
    cil.Placement = App.Placement(p1, rot)
    add_feature(doc, cil, nombre, color_k, grp)
    metricas[clave_m] += L / MM


# ── Estribo Rectangular ───────────────────────────────────────────────────────
def crear_estribo(doc, grp, cx_mm: float, cy_mm: float, z_mm: float,
                  bx_mm: float, by_mm: float, diam_m: float,
                  nombre: str, metricas: dict) -> None:
    """Modela un estribo rectangular (4 barras cilíndricas) en plano XY."""
    r = diam_m * MM / 2.0
    dx, dy = bx_mm / 2.0, by_mm / 2.0
    esquinas = [
        (App.Vector(cx_mm - dx, cy_mm - dy, z_mm),
         App.Vector(cx_mm + dx, cy_mm - dy, z_mm)),
        (App.Vector(cx_mm + dx, cy_mm - dy, z_mm),
         App.Vector(cx_mm + dx, cy_mm + dy, z_mm)),
        (App.Vector(cx_mm + dx, cy_mm + dy, z_mm),
         App.Vector(cx_mm - dx, cy_mm + dy, z_mm)),
        (App.Vector(cx_mm - dx, cy_mm + dy, z_mm),
         App.Vector(cx_mm - dx, cy_mm - dy, z_mm)),
    ]
    partes = []
    for i, (pa, pb) in enumerate(esquinas):
        v = pb - pa
        L = v.Length
        if L < 1.0:
            continue
        cil = Part.makeCylinder(r, L)
        rot = App.Rotation(App.Vector(0, 0, 1), v.normalize())
        cil.Placement = App.Placement(pa, rot)
        partes.append(cil)
        metricas["m_rb_3_8"] += L / MM
    if partes:
        comp = Part.makeCompound(partes)
        add_feature(doc, comp, nombre, "rebar_est", grp)


# ── PTE (tubo) entre dos puntos ───────────────────────────────────────────────
def crear_pte(doc, grp, p1, p2, H: float, B: float, t: float,
              nombre: str, metricas: dict, clave_m: str) -> None:
    """Genera y coloca un perfil PTE entre dos puntos del espacio."""
    v = p2 - p1
    L = v.Length
    if L < 1.0:
        return
    forma = _perfil_tubo_rectangular(L, H, B, t)
    if forma is None:
        return
    rot = App.Rotation(App.Vector(1, 0, 0), v.normalize())
    forma.Placement = App.Placement(p1, rot)
    add_feature(doc, forma, nombre, "acero_estruc", grp)
    metricas[clave_m] += L / MM


# ── Perfil IPE (columna doble I en coordenadas locales, extruido en Z) ────────
def crear_columna_ipe300(doc, grp, x_m: float, y_m: float,
                         z0_m: float, z1_m: float,
                         nombre: str, metricas: dict,
                         P: ParametrosBodega) -> None:
    """Columna perimetral IPE-300 extruida verticalmente."""
    h = (z1_m - z0_m) * MM
    d = P.col_p_peralte   # 300 mm
    bf = P.col_p_ala       # 150 mm
    tf = P.col_p_tf        # 10.7 mm
    tw = P.col_p_tw        # 7.1 mm
    xb = x_m * MM
    yb = y_m * MM
    z0 = z0_m * MM

    ala1 = Part.makeBox(tf, bf, h,
                        App.Vector(xb - d / 2.0, yb - bf / 2.0, z0))
    ala2 = Part.makeBox(tf, bf, h,
                        App.Vector(xb + d / 2.0 - tf, yb - bf / 2.0, z0))
    alma = Part.makeBox(d - 2 * tf, tw, h,
                        App.Vector(xb - d / 2.0 + tf, yb - tw / 2.0, z0))
    comp = Part.makeCompound([ala1, ala2, alma])
    add_feature(doc, comp, nombre, "acero_estruc", grp)
    metricas["m_ipe300"] += (z1_m - z0_m)


def crear_columna_doble_pte(doc, grp, x_m: float, y_m: float,
                             z0_m: float, z1_m: float,
                             nombre: str, metricas: dict,
                             P: ParametrosBodega) -> None:
    """Columna central doble PTE 200×100×5 mm (dos tubos soldados)."""
    h_mm = (z1_m - z0_m) * MM
    H = P.col_c_h    # 200 mm
    B = P.col_c_b    # 100 mm
    t = P.col_c_t    # 5 mm
    sep = P.col_c_sep  # 10 mm entre almas

    xb, yb, z0 = x_m * MM, y_m * MM, z0_m * MM

    def _tubo(dx_offset: float) -> "Part.Shape":
        outer = Part.makeBox(B, H, h_mm,
                             App.Vector(xb + dx_offset, yb - H / 2.0, z0))
        inner = Part.makeBox(B - 2 * t, H - 2 * t, h_mm + 2,
                             App.Vector(xb + dx_offset + t,
                                        yb - H / 2.0 + t, z0 - 1))
        return outer.cut(inner)

    tubo_L = _tubo(-(B + sep / 2.0))
    tubo_R = _tubo(sep / 2.0)
    comp = Part.makeCompound([tubo_L, tubo_R])
    add_feature(doc, comp, nombre, "col_central", grp)
    metricas["m_pte_200x100x5"] += (z1_m - z0_m) * 2.0  # × 2 tubos


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 5: CIMENTACIÓN RETICULAR (ZAPATAS + PEDESTALES + VIGAS X/Y + REBAR)
# ══════════════════════════════════════════════════════════════════════════════

def modelar_cimentacion(doc, grp_cim, grp_rebar, metricas: dict,
                        P: ParametrosBodega) -> None:
    """
    Genera la cimentación reticular completa LOD 500:
      a) Zapatas aisladas en cada nodo de la cuadrícula (3 × 5 = 15 und.)
      b) Parrilla de refuerzo en cada zapata (barras longitudinales + transversales)
      c) Pedestales de concreto sobre cada zapata
      d) Estribos en pedestales
      e) Pernos de anclaje F1554 embebidos (4 por ped. perimetral, 6 por central)
      f) Vigas de cimentación (amarre) en 100% de los tramos en X e Y
      g) Refuerzo longitudinal + estribos en vigas de amarre
    """
    ejes_x_m = [0.0, P.luz_x_m / 2.0, P.luz_x_m]  # 0.0, 11.505, 23.01
    ejes_y_m = P.ejes_y_m                            # 5 ejes en Y
    df = P.df_m                                       # -1.20 m

    cnt = 0
    for xi, x in enumerate(ejes_x_m):
        for yj, y in enumerate(ejes_y_m):
            cnt += 1
            is_central = (xi == 1)   # eje B

            # ── (a) Zapata ─────────────────────────────────────────────────
            lz = P.zap_c_l if is_central else P.zap_p_l
            hz = P.zap_c_h if is_central else P.zap_p_h
            metricas["m3_zapatas"] += lz * lz * hz

            zap = Part.makeBox(lz * MM, lz * MM, hz * MM,
                               App.Vector((x - lz / 2.0) * MM,
                                          (y - lz / 2.0) * MM,
                                          df * MM))
            add_feature(doc, zap, f"Zapata_{'C' if is_central else 'P'}_{cnt}",
                        "conc_armado", grp_cim)

            # ── (b) Parrilla de Refuerzo en Zapata ────────────────────────
            n_bars = max(2, int((lz - 2 * P.recub_m) / P.sep_bar) + 1)
            z_rebar = (df + P.recub_m) * MM
            diam = P.rb_zap_diam   # No. 5
            for i in range(n_bars):
                y_bar = (y - lz / 2.0 + P.recub_m + i * P.sep_bar) * MM
                crear_barra_acero(
                    doc, grp_rebar,
                    App.Vector((x - lz / 2.0 + P.recub_m) * MM, y_bar, z_rebar),
                    App.Vector((x + lz / 2.0 - P.recub_m) * MM, y_bar, z_rebar),
                    diam, f"Zap_{cnt}_RX_{i}", metricas, "m_rb_5_8"
                )
                x_bar = (x - lz / 2.0 + P.recub_m + i * P.sep_bar) * MM
                crear_barra_acero(
                    doc, grp_rebar,
                    App.Vector(x_bar, (y - lz / 2.0 + P.recub_m) * MM, z_rebar + 16),
                    App.Vector(x_bar, (y + lz / 2.0 - P.recub_m) * MM, z_rebar + 16),
                    diam, f"Zap_{cnt}_RY_{i}", metricas, "m_rb_5_8"
                )

            # ── (c) Pedestal ───────────────────────────────────────────────
            pw = P.ped_c_w if is_central else P.ped_p_w
            h_ped = 0.0 - (df + hz)   # altura pedestal en metros
            metricas["m3_pedestales"] += pw * pw * h_ped

            ped = Part.makeBox(pw * MM, pw * MM, h_ped * MM,
                               App.Vector((x - pw / 2.0) * MM,
                                          (y - pw / 2.0) * MM,
                                          (df + hz) * MM))
            add_feature(doc, ped, f"Pedestal_{'C' if is_central else 'P'}_{cnt}",
                        "conc_armado", grp_cim)

            # ── (d) Refuerzo vertical + Estribos Pedestal ─────────────────
            off_r = (pw / 2.0 - P.recub_m - P.rb_ped_diam / 2.0) * MM
            verts = [
                (x * MM - off_r, y * MM - off_r),
                (x * MM + off_r, y * MM - off_r),
                (x * MM + off_r, y * MM + off_r),
                (x * MM - off_r, y * MM + off_r),
            ]
            z_ini_ped = (df + P.recub_m) * MM
            z_fin_ped = 0.0  # nivel ±0.00
            for vi, (vx, vy) in enumerate(verts):
                crear_barra_acero(
                    doc, grp_rebar,
                    App.Vector(vx, vy, z_ini_ped),
                    App.Vector(vx, vy, z_fin_ped),
                    P.rb_ped_diam, f"Ped_{cnt}_V{vi}", metricas, "m_rb_5_8"
                )
            n_est = max(1, int(h_ped / 0.15))
            for ei in range(n_est + 1):
                ze = (df + hz + ei * 0.15) * MM
                crear_estribo(
                    doc, grp_rebar,
                    x * MM, y * MM, ze,
                    (pw - 2 * P.recub_m - P.rb_est_diam) * MM,
                    (pw - 2 * P.recub_m - P.rb_est_diam) * MM,
                    P.rb_est_diam, f"Ped_{cnt}_E{ei}", metricas
                )

            # ── (e) Pernos de Anclaje F1554 ───────────────────────────────
            n_pernos = 6 if is_central else 4
            r_perno = P.perno_f1554_d / 2.0
            offset_p = (pw / 2.0 - P.recub_m - P.perno_f1554_d / MM) * MM
            z_perno_top = 0.0
            z_perno_bot = z_perno_top - P.perno_emb * MM
            offsets = [
                (-offset_p, -offset_p), (offset_p, -offset_p),
                (offset_p,  offset_p),  (-offset_p,  offset_p),
            ]
            if n_pernos == 6:
                offsets += [(0.0, -offset_p), (0.0, offset_p)]
            for pi, (ox, oy) in enumerate(offsets):
                anc = Part.makeCylinder(r_perno, P.perno_emb * MM,
                                        App.Vector(x * MM + ox, y * MM + oy, z_perno_bot),
                                        App.Vector(0, 0, 1))
                add_feature(doc, anc, f"Anclaje_{cnt}_P{pi}", "perno_gold", grp_rebar)
                metricas["n_pernos_anclaje"] += 1

            # ── Placas Base ───────────────────────────────────────────────
            pl = P.placa_base_c_l if is_central else P.placa_base_p_l
            pt = P.placa_base_c_t if is_central else P.placa_base_p_t
            placa = Part.makeBox(pl, pl, pt,
                                 App.Vector(x * MM - pl / 2.0,
                                            y * MM - pl / 2.0,
                                            -pt))
            add_feature(doc, placa, f"PlacaBase_{'C' if is_central else 'P'}_{cnt}",
                        "placa_acero", grp_cim)

    # ── (f) Vigas de Cimentación en X (conectan A-B y B-C en cada eje Y) ──────
    for yj, y in enumerate(ejes_y_m):
        for xi in range(len(ejes_x_m) - 1):
            x_ini = ejes_x_m[xi]
            x_fin = ejes_x_m[xi + 1]
            is_c_left  = (xi == 0)   # De A→B: derecha es central
            is_c_right = (xi == 1)   # De B→C: izquierda es central
            # Calcular largo libre (neto entre pedestales)
            pw_left  = P.ped_c_w if is_c_left  else P.ped_p_w
            pw_right = P.ped_c_w if is_c_right else P.ped_p_w
            x_ini_v = x_ini + pw_left / 2.0
            x_fin_v = x_fin - pw_right / 2.0
            largo = x_fin_v - x_ini_v
            if largo < 0.1:
                continue
            viga = Part.makeBox(largo * MM, P.vig_cim_b * MM, P.vig_cim_h * MM,
                                App.Vector(x_ini_v * MM,
                                            (y - P.vig_cim_b / 2.0) * MM,
                                            P.df_m * MM))
            label = f"VigaCimX_Y{yj}_X{xi}"
            add_feature(doc, viga, label, "conc_armado", grp_cim)
            metricas["m3_vigas_cim_x"] += largo * P.vig_cim_b * P.vig_cim_h
            # Refuerzo viga X
            _refuerzo_viga_cim(doc, grp_rebar, x_ini_v, x_fin_v, y, y,
                               P, metricas, f"VigaX_Y{yj}_X{xi}", eje="x")

    # ── (g) Vigas de Cimentación en Y (conectan ejes 1-2, 2-3, 3-4, 4-5) ──────
    for xi, x in enumerate(ejes_x_m):
        for yj in range(len(ejes_y_m) - 1):
            y_ini = ejes_y_m[yj]
            y_fin = ejes_y_m[yj + 1]
            is_central = (xi == 1)
            pw = P.ped_c_w if is_central else P.ped_p_w
            y_ini_v = y_ini + pw / 2.0
            y_fin_v = y_fin - pw / 2.0
            largo = y_fin_v - y_ini_v
            if largo < 0.1:
                continue
            viga = Part.makeBox(P.vig_cim_b * MM, largo * MM, P.vig_cim_h * MM,
                                App.Vector((x - P.vig_cim_b / 2.0) * MM,
                                            y_ini_v * MM,
                                            P.df_m * MM))
            label = f"VigaCimY_X{xi}_Y{yj}"
            add_feature(doc, viga, label, "conc_armado", grp_cim)
            metricas["m3_vigas_cim_y"] += largo * P.vig_cim_b * P.vig_cim_h
            _refuerzo_viga_cim(doc, grp_rebar, x, x, y_ini_v, y_fin_v,
                               P, metricas, f"VigaY_X{xi}_Y{yj}", eje="y")


def _refuerzo_viga_cim(doc, grp_rebar,
                        x_ini: float, x_fin: float,
                        y_ini: float, y_fin: float,
                        P: ParametrosBodega, metricas: dict,
                        base_nombre: str, eje: str) -> None:
    """Refuerzo longitudinal (4 barras) + estribos de viga de cimentación."""
    rec = P.recub_m
    b = P.vig_cim_b
    h = P.vig_cim_h
    df = P.df_m
    # Posiciones transversales de las barras (2 sup + 2 inf)
    d_bar = P.rb_vig_diam
    offsets_bz = [df + rec + d_bar / 2.0,
                  df + h - rec - d_bar / 2.0]
    if eje == "x":
        largo = x_fin - x_ini
        for bz in offsets_bz:
            for by in [-b / 4.0, b / 4.0]:
                crear_barra_acero(
                    doc, grp_rebar,
                    App.Vector(x_ini * MM, (y_ini + by) * MM, bz * MM),
                    App.Vector(x_fin * MM, (y_ini + by) * MM, bz * MM),
                    d_bar, f"{base_nombre}_L{by:.2f}_{bz:.2f}",
                    metricas, "m_rb_1_2"
                )
        n_est = max(1, int(largo / 0.20))
        for ei in range(n_est + 1):
            xe = (x_ini + ei * (largo / n_est)) * MM
            crear_estribo(
                doc, grp_rebar, xe, y_ini * MM,
                (df + rec) * MM,
                (b - 2 * rec - P.rb_est_diam) * MM,
                (h - 2 * rec - P.rb_est_diam) * MM,
                P.rb_est_diam, f"{base_nombre}_E{ei}", metricas
            )
    else:   # eje y
        largo = y_fin - y_ini
        for bz in offsets_bz:
            for bx in [-b / 4.0, b / 4.0]:
                crear_barra_acero(
                    doc, grp_rebar,
                    App.Vector((x_ini + bx) * MM, y_ini * MM, bz * MM),
                    App.Vector((x_ini + bx) * MM, y_fin * MM, bz * MM),
                    d_bar, f"{base_nombre}_L{bx:.2f}_{bz:.2f}",
                    metricas, "m_rb_1_2"
                )
        n_est = max(1, int(largo / 0.20))
        for ei in range(n_est + 1):
            ye = (y_ini + ei * (largo / n_est)) * MM
            crear_estribo(
                doc, grp_rebar, x_ini * MM, ye,
                (df + rec) * MM,
                (b - 2 * rec - P.rb_est_diam) * MM,
                (h - 2 * rec - P.rb_est_diam) * MM,
                P.rb_est_diam, f"{base_nombre}_E{ei}", metricas
            )


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 6: PLACA/CONTRAPISO INDUSTRIAL CON MALLA ELECTROSOLDADA
# ══════════════════════════════════════════════════════════════════════════════

def modelar_contrapiso(doc, grp_cim, grp_rebar, metricas: dict,
                       P: ParametrosBodega) -> None:
    """
    Placa de contrapiso industrial:
      - Sólido de concreto de 20 cm de espesor
      - Malla electrosoldada 6 mm @150×150 mm (longitudinal y transversal)
        modelada como dos conjuntos de barras paralelas
    """
    lx = P.luz_x_m * MM
    ly = P.largo_y_m * MM
    ht = P.placa_t * MM         # 200 mm

    # Sólido de concreto
    placa = Part.makeBox(lx, ly, ht, App.Vector(0.0, 0.0, -ht))
    add_feature(doc, placa, "Contrapiso_Concreto", "conc_limpio", grp_cim)
    metricas["m3_contrapiso"] = P.luz_x_m * P.largo_y_m * P.placa_t

    # Malla electrosoldada (LOD 300: barras individuales simplificadas)
    z_malla = (-ht / 2.0)          # A media altura del contrapiso
    r_m = P.malla_diam * MM / 2.0  # Radio 3 mm
    sep_m = P.malla_sep * MM       # 150 mm
    rec_m = P.recub_m * MM         # 75 mm

    # Barras longitudinales (en X)
    n_y = int((ly - 2 * rec_m) / sep_m) + 1
    for i in range(n_y):
        yb = rec_m + i * sep_m
        if yb > ly - rec_m:
            break
        cil = Part.makeCylinder(r_m, lx - 2 * rec_m,
                                 App.Vector(rec_m, yb, z_malla),
                                 App.Vector(1, 0, 0))
        add_feature(doc, cil, f"Malla_LongX_{i}", "malla", grp_rebar)
        metricas["m_malla_6mm"] += (lx - 2 * rec_m) / MM

    # Barras transversales (en Y)
    n_x = int((lx - 2 * rec_m) / sep_m) + 1
    for i in range(n_x):
        xb = rec_m + i * sep_m
        if xb > lx - rec_m:
            break
        cil = Part.makeCylinder(r_m, ly - 2 * rec_m,
                                 App.Vector(xb, rec_m, z_malla + r_m * 2),
                                 App.Vector(0, 1, 0))
        add_feature(doc, cil, f"Malla_TransY_{i}", "malla", grp_rebar)
        metricas["m_malla_6mm"] += (ly - 2 * rec_m) / MM


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 7: COLUMNAS (PERIMETRALES + CENTRALES)
# ══════════════════════════════════════════════════════════════════════════════

def modelar_columnas(doc, grp_col, metricas: dict,
                     P: ParametrosBodega) -> None:
    """
    Columnas IPE-300 en ejes A (X=0) y C (X=luz_x)
    Columnas dobles PTE 200×100×5 en eje B (X=luz_x/2)
    """
    ejes_x = [0.0, P.luz_x_m / 2.0, P.luz_x_m]
    for yj, y in enumerate(P.ejes_y_m):
        for xi, x in enumerate(ejes_x):
            is_central = (xi == 1)
            etq_eje = ["A", "B", "C"][xi]
            nombre = f"Col_{etq_eje}{yj + 1}"
            if is_central:
                crear_columna_doble_pte(
                    doc, grp_col, x, y, P.z_base_m, P.z_valle_m,
                    nombre, metricas, P
                )
            else:
                crear_columna_ipe300(
                    doc, grp_col, x, y, P.z_base_m, P.altura_alero_m,
                    nombre, metricas, P
                )


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 8: CERCHAS WARREN TIPO SHED (2 FALDONES ASIMÉTRICOS)
# ══════════════════════════════════════════════════════════════════════════════

def modelar_cerchas(doc, grp_cerchas, metricas: dict,
                    P: ParametrosBodega) -> None:
    """
    Por cada eje Y genera:
      - Faldón Oeste: cuerda sup. inclinada de Z_alero_oeste a Z_cresta_oeste
      - Faldón Este:  cuerda sup. inclinada de Z_cresta_este  a Z_alero_este
      - Cuerdas inferiores horizontales (a nivel del alero, Z = 4.75 m)
      - Diagonales Warren a compresión/tracción alternadas
      - Montantes verticales
      - Gussets (cartelas) en cada nudo con 4 pernos A325M
    """
    ejes_x_m = [0.0, P.luz_x_m / 2.0, P.luz_x_m]
    H_c = P.cercha_cuerda_h
    B_c = P.cercha_cuerda_b
    t_c = P.cercha_cuerda_t
    H_d = P.cercha_diag_h
    B_d = P.cercha_diag_b
    t_d = P.cercha_diag_t
    n_p = P.cercha_paneles   # paneles por faldón
    Z_ale = P.z_alero_oeste_m    # 5.33 m (arranque)
    Z_cr_O = P.z_cresta_oeste_m  # 11.07 m
    Z_cr_E = P.z_cresta_este_m   # 8.10 m
    Z_inf = P.altura_alero_m     # 4.75 m
    X_B = P.luz_x_m / 2.0       # 11.505 m (eje B)

    for yj, y in enumerate(P.ejes_y_m):
        pfx = f"C{yj + 1}"  # Prefijo: C1..C5

        # ── Faldón Oeste (X=0 → X_B) ─────────────────────────────────────
        _modelar_faldon(doc, grp_cerchas, metricas, P,
                        x_ini=0.0, x_fin=X_B,
                        z_sup_ini=Z_ale, z_sup_fin=Z_cr_O,
                        z_inf=Z_inf, y=y, n_paneles=n_p,
                        H_c=H_c, B_c=B_c, t_c=t_c,
                        H_d=H_d, B_d=B_d, t_d=t_d,
                        prefijo=f"{pfx}_O")

        # ── Faldón Este (X_B → X_fin) ────────────────────────────────────
        _modelar_faldon(doc, grp_cerchas, metricas, P,
                        x_ini=X_B, x_fin=P.luz_x_m,
                        z_sup_ini=Z_cr_E, z_sup_fin=Z_ale,
                        z_inf=Z_inf, y=y, n_paneles=n_p,
                        H_c=H_c, B_c=B_c, t_c=t_c,
                        H_d=H_d, B_d=B_d, t_d=t_d,
                        prefijo=f"{pfx}_E")

        # ── Monitor vertical (Eje B, z_valle → z_cresta_oeste) ───────────
        p_mon_bot = V(X_B, y, P.z_valle_m)
        p_mon_top = V(X_B, y, P.z_cresta_oeste_m)
        crear_pte(doc, grp_cerchas, p_mon_bot, p_mon_top,
                  H_c, B_c, t_c, f"{pfx}_Monitor",
                  metricas, "m_pte_150x100x5")

        # ── Gusset central B (cartela triangular) ─────────────────────────
        _gusset_y_pernos(doc, grp_cerchas, metricas,
                         X_B * MM, y * MM, Z_inf * MM,
                         P, f"{pfx}_Gusset_B")


def _modelar_faldon(doc, grp, metricas, P: ParametrosBodega,
                    x_ini: float, x_fin: float,
                    z_sup_ini: float, z_sup_fin: float,
                    z_inf: float, y: float,
                    n_paneles: int,
                    H_c: float, B_c: float, t_c: float,
                    H_d: float, B_d: float, t_d: float,
                    prefijo: str) -> None:
    """Genera un faldón completo de cercha Warren."""
    dx = (x_fin - x_ini) / n_paneles

    # Cuerda Superior (inclinada)
    p_sup_ini = V(x_ini, y, z_sup_ini)
    p_sup_fin = V(x_fin, y, z_sup_fin)
    crear_pte(doc, grp, p_sup_ini, p_sup_fin,
              H_c, B_c, t_c, f"{prefijo}_CuerdaSup",
              metricas, "m_pte_150x100x5")

    # Cuerda Inferior (horizontal, a nivel del alero)
    p_inf_ini = V(x_ini, y, z_inf)
    p_inf_fin = V(x_fin, y, z_inf)
    crear_pte(doc, grp, p_inf_ini, p_inf_fin,
              H_c, B_c, t_c, f"{prefijo}_CuerdaInf",
              metricas, "m_pte_150x100x5")

    # Montantes + Diagonales
    for pi in range(n_paneles + 1):
        xp = x_ini + pi * dx
        t_rel = pi / n_paneles
        z_top = z_sup_ini + (z_sup_fin - z_sup_ini) * t_rel

        # Montante vertical
        p_bot = V(xp, y, z_inf)
        p_top = V(xp, y, z_top)
        crear_pte(doc, grp, p_bot, p_top,
                  H_d, B_d, t_d, f"{prefijo}_Mont_{pi}",
                  metricas, "m_pte_80x80x4")

        # Diagonal (si no es el último panel)
        if pi < n_paneles:
            xp2 = x_ini + (pi + 1) * dx
            t_rel2 = (pi + 1) / n_paneles
            z_top2 = z_sup_ini + (z_sup_fin - z_sup_ini) * t_rel2
            # Warren alternado: par→diagonal ascendente, impar→descendente
            if pi % 2 == 0:
                pa = V(xp, y, z_inf)
                pb = V(xp2, y, z_top2)
            else:
                pa = V(xp, y, z_top)
                pb = V(xp2, y, z_inf)
            crear_pte(doc, grp, pa, pb,
                      H_d, B_d, t_d, f"{prefijo}_Diag_{pi}",
                      metricas, "m_pte_80x80x4")


def _gusset_y_pernos(doc, grp, metricas: dict,
                     cx_mm: float, cy_mm: float, cz_mm: float,
                     P: ParametrosBodega, nombre: str) -> None:
    """Cartela (gusset) cuadrada de 12 mm + 4 pernos A325M en el nudo."""
    w = P.cartela_w
    t = P.cartela_t
    gs = Part.makeBox(w, t, w,
                      App.Vector(cx_mm - w / 2.0, cy_mm - t / 2.0,
                                 cz_mm - w / 4.0))
    add_feature(doc, gs, nombre, "placa_acero", grp)

    # 4 pernos A325M ¾" en cuadrado
    r_p = P.perno_a325_d / 2.0
    offsets = [(-80, -80), (80, -80), (80, 80), (-80, 80)]
    for pi, (ox, oz) in enumerate(offsets):
        pno = Part.makeCylinder(r_p, 60.0,
                                App.Vector(cx_mm + ox, cy_mm - 30.0,
                                           cz_mm + oz),
                                App.Vector(0, 1, 0))
        add_feature(doc, pno, f"{nombre}_P{pi}", "perno_gold", grp)
        metricas["n_pernos_a325"] += 1


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 9: VIGAS METÁLICAS DE AMARRE + TEMPLETES (ARRIOSTRAMIENTOS)
# ══════════════════════════════════════════════════════════════════════════════

def modelar_vigas_amarre(doc, grp_amarre, metricas: dict,
                         P: ParametrosBodega) -> None:
    """
    Vigas longitudinales PTE 160×40×4 mm que conectan las cabezas de cada
    par de cerchas consecutivas en los ejes A, B_inf, B_sup y C.
    """
    ejes_x = [0.0, P.luz_x_m / 2.0, P.luz_x_m]
    z_niveles = {
        "A":     P.z_alero_oeste_m,   # alero oeste / alero este
        "B_inf": P.z_valle_m,
        "B_sup": P.z_cresta_oeste_m,
        "C":     P.z_alero_este_m,
    }
    for yj in range(len(P.ejes_y_m) - 1):
        y_ini = P.ejes_y_m[yj]
        y_fin = P.ejes_y_m[yj + 1]
        for eqx, (xval, z_nivel) in enumerate([
            (0.0,                z_niveles["A"]),
            (P.luz_x_m / 2.0,   z_niveles["B_inf"]),
            (P.luz_x_m / 2.0,   z_niveles["B_sup"]),
            (P.luz_x_m,          z_niveles["C"]),
        ]):
            nombre = f"VAmar_X{eqx}_Y{yj}"
            crear_pte(
                doc, grp_amarre,
                V(xval, y_ini, z_nivel),
                V(xval, y_fin, z_nivel),
                P.amarre_h, P.amarre_b, P.amarre_t,
                nombre, metricas, "m_pte_160x40x4"
            )


def modelar_templetes(doc, grp_arr, metricas: dict,
                      P: ParametrosBodega) -> None:
    """
    Templetes (bracing) diagonales en la cubierta — Cruces de San Andrés.
    Se ubican en los vanos extremos (Eje 1-2 y Eje 4-5) en cada faldón.
    """
    vanos_extremos = [
        (P.ejes_y_m[0], P.ejes_y_m[1]),
        (P.ejes_y_m[-2], P.ejes_y_m[-1]),
    ]
    X_B = P.luz_x_m / 2.0

    for y_ini, y_fin in vanos_extremos:
        # Cruces en plano de la cubierta (entre A y B inferior)
        for (xA, zA), (xB, zB) in [
            ((0.0, P.altura_alero_m), (X_B, P.z_valle_m)),
        ]:
            crear_barra_acero(
                doc, grp_arr,
                V(xA, y_ini, zA), V(xB, y_fin, zB),
                P.templete_diam / MM,
                f"Tmp_D1_{y_ini:.0f}", metricas, "m_templete_25mm",
                color_k="placa_acero"
            )
            crear_barra_acero(
                doc, grp_arr,
                V(xA, y_fin, zA), V(xB, y_ini, zB),
                P.templete_diam / MM,
                f"Tmp_D2_{y_ini:.0f}", metricas, "m_templete_25mm",
                color_k="placa_acero"
            )
        # Cruce lado C
        for (xA, zA), (xB, zB) in [
            ((P.luz_x_m, P.altura_alero_m), (X_B, P.z_valle_m)),
        ]:
            crear_barra_acero(
                doc, grp_arr,
                V(xA, y_ini, zA), V(xB, y_fin, zB),
                P.templete_diam / MM,
                f"Tmp_CD1_{y_ini:.0f}", metricas, "m_templete_25mm",
                color_k="placa_acero"
            )
            crear_barra_acero(
                doc, grp_arr,
                V(xA, y_fin, zA), V(xB, y_ini, zB),
                P.templete_diam / MM,
                f"Tmp_CD2_{y_ini:.0f}", metricas, "m_templete_25mm",
                color_k="placa_acero"
            )


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 10: CORREAS DE CUBIERTA C200
# ══════════════════════════════════════════════════════════════════════════════

def modelar_correas(doc, grp_cor, metricas: dict,
                    P: ParametrosBodega) -> None:
    """
    Correas C200 separadas (n_paneles+1) posiciones en cada faldón.
    Se posicionan siguiendo la inclinación de la cuerda superior.
    """
    X_B = P.luz_x_m / 2.0
    n_p = P.cercha_paneles

    def _correa_faldon(x_ini, x_fin, z_ini, z_fin, label_prefix):
        dx = (x_fin - x_ini) / n_p
        for ci in range(n_p + 1):
            xc = x_ini + ci * dx
            t_r = ci / n_p
            zc = z_ini + (z_fin - z_ini) * t_r
            for yj in range(len(P.ejes_y_m) - 1):
                y_ini = P.ejes_y_m[yj]
                y_fin = P.ejes_y_m[yj + 1]
                crear_pte(
                    doc, grp_cor,
                    V(xc, y_ini, zc), V(xc, y_fin, zc),
                    P.correa_h, P.correa_b, P.correa_t,
                    f"{label_prefix}_{ci}_{yj}", metricas, "m_c200"
                )

    _correa_faldon(0.0, X_B,
                   P.z_alero_oeste_m, P.z_cresta_oeste_m,
                   "Cor_O")
    _correa_faldon(X_B, P.luz_x_m,
                   P.z_cresta_este_m, P.z_alero_este_m,
                   "Cor_E")


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 11: MAMPOSTERÍA + COLUMNETAS DE CONFINAMIENTO + DINTELES
# ══════════════════════════════════════════════════════════════════════════════

def modelar_muros_mamposteria(doc, grp_mur, grp_col_t, metricas: dict,
                              P: ParametrosBodega) -> None:
    """
    Muros de bloque N5 con inversión de fachada correcta:
      - Y = 0  → Fachada frontal cerrada (portones en Y=23 m)
      - Y = 23 → Fachada trasera con 4 portones de 4.50×4.00 m
      - X = 0  → Costado lateral oeste (cerrado)
      - X = 23 → Costado lateral este (cerrado)
    Incluye columnetas de confinamiento cada ≤4 m y dinteles.
    """
    lx = P.luz_x_m
    ly = P.largo_y_m
    t = P.muro_t
    h = P.muro_h

    # ── Fachada Frontal Y=0 (cerrada, 1 puerta peatonal) ─────────────────
    m_f1 = Part.makeBox((11.0) * MM, t * MM, h * MM,
                         App.Vector(0, -t * MM / 2.0, 0))
    m_f2 = Part.makeBox((lx - 12.0) * MM, t * MM, h * MM,
                         App.Vector(12.0 * MM, -t * MM / 2.0, 0))
    dintel_f = Part.makeBox(P.puerta_w * MM, t * MM,
                             (h - P.puerta_h) * MM,
                             App.Vector(11.0 * MM, -t * MM / 2.0,
                                        P.puerta_h * MM))
    front = Part.makeCompound([m_f1, m_f2, dintel_f])
    add_feature(doc, front, "Muro_Fachada_Frontal", "bloque", grp_mur)
    metricas["m2_muros"] += lx * h - P.puerta_w * P.puerta_h

    # Columnetas fachada frontal (cada P.col_t_sep m)
    _columnetas_fila(doc, grp_col_t, metricas, P,
                     xs=[P.col_t_sep, 2 * P.col_t_sep,
                         3 * P.col_t_sep,
                         lx - 3 * P.col_t_sep,
                         lx - 2 * P.col_t_sep,
                         lx - P.col_t_sep],
                     y_pos=0.0, z_ini=0.0, z_fin=h,
                     eje="x", prefijo="ColFront")

    # ── Fachada Trasera Y=23 (4 portones 4.50×4.00 m) ────────────────────
    _fachada_portones(doc, grp_mur, grp_col_t, metricas, P, ly)

    # ── Costados X=0 y X=lx ───────────────────────────────────────────────
    for sname, sx in [("Oeste", 0.0), ("Este", lx)]:
        sw = Part.makeBox(t * MM, ly * MM, h * MM,
                          App.Vector((sx - t / 2.0) * MM, 0.0, 0.0))
        add_feature(doc, sw, f"Muro_Costado_{sname}", "bloque", grp_mur)
        metricas["m2_muros"] += ly * h
        _columnetas_fila(doc, grp_col_t, metricas, P,
                         xs=[P.col_t_sep, 2 * P.col_t_sep,
                              ly - 2 * P.col_t_sep, ly - P.col_t_sep],
                         y_pos=sx, z_ini=0.0, z_fin=h,
                         eje="y", prefijo=f"ColCost{sname}")


def _columnetas_fila(doc, grp, metricas, P: ParametrosBodega,
                     xs: list, y_pos: float, z_ini: float, z_fin: float,
                     eje: str, prefijo: str) -> None:
    """Genera columnetas de confinamiento en posiciones xs a lo largo del eje."""
    w = P.col_t_w
    h_col = z_fin - z_ini
    for i, xi in enumerate(xs):
        if eje == "x":
            box = Part.makeBox(w * MM, w * MM, h_col * MM,
                               App.Vector((xi - w / 2.0) * MM,
                                          (y_pos - w / 2.0) * MM,
                                          z_ini * MM))
        else:  # eje y
            box = Part.makeBox(w * MM, w * MM, h_col * MM,
                               App.Vector((y_pos - w / 2.0) * MM,
                                          (xi - w / 2.0) * MM,
                                          z_ini * MM))
        add_feature(doc, box, f"{prefijo}_{i}", "conc_armado", grp)
        metricas["m3_columnetas"] += w * w * h_col


def _fachada_portones(doc, grp_mur, grp_col_t, metricas, P, ly):
    """Fachada trasera con 4 portones de 4.50×4.00 m."""
    pw = P.porton_w
    ph = P.porton_h
    h = P.muro_h
    t = P.muro_t
    partes = []
    for pi in range(P.n_portones):
        x_ini = pi * (P.luz_x_m / P.n_portones)
        x_porton = x_ini + (P.luz_x_m / P.n_portones - pw) / 2.0
        # Dintel sobre portón
        if h - ph > 0.05:
            dint = Part.makeBox(pw * MM, t * MM, (h - ph) * MM,
                                App.Vector(x_porton * MM,
                                           (ly - t / 2.0) * MM,
                                           ph * MM))
            partes.append(dint)
            metricas["m3_dinteles"] += pw * t * (h - ph)
        # Columnas laterales del portón
        for cx in [x_porton - P.col_t_w / 2.0,
                   x_porton + pw + P.col_t_w / 2.0]:
            cb = Part.makeBox(P.col_t_w * MM, P.col_t_w * MM, ph * MM,
                              App.Vector((cx - P.col_t_w / 2.0) * MM,
                                         (ly - P.col_t_w / 2.0) * MM,
                                         0.0))
            add_feature(doc, cb, f"ColPorton_{pi}_{cx:.1f}",
                        "conc_armado", grp_col_t)
            metricas["m3_columnetas"] += P.col_t_w ** 2 * ph

    if partes:
        comp = Part.makeCompound(partes)
        add_feature(doc, comp, "Dinteles_Portones_Traseros", "bloque", grp_mur)


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 12: PASARELA DE MANTENIMIENTO LOD 500 (EJE B, VALLE MONITOR)
# ══════════════════════════════════════════════════════════════════════════════

def modelar_pasarela(doc, grp_pas, metricas: dict,
                     P: ParametrosBodega) -> None:
    """
    Pasarela de mantenimiento en el valle del monitor (Eje B, Z = z_valle_m):
      1. Ménsulas PTE 100×50×4 mm — 1 por eje Y — vuelo 400 mm al oeste.
      2. Grating Tramex — UNA extrusión sólida 800×23000×40 mm (RAM-eficiente).
      3. Barandas: 2 tubos longitudinales Ø48 mm a h=1.05 m.
      4. Montantes de baranda Ø48 mm — 1 par por eje Y.
    """
    X_B    = P.luz_x_m / 2.0       # Eje B en metros
    vuelo  = P.pas_mensula          # 0.40 m
    ancho  = P.pas_ancho            # 0.80 m
    x_ini  = X_B - vuelo            # Inicio grating (11.105 m)
    z_piso = P.z_valle_m            # Cota del valle (6.02 m)
    h_bar  = P.pas_baranda_h        # 1.05 m
    r_tubo = P.pas_tubo_d / 2.0    # 24 mm (radio)
    esp_g  = P.pas_grating_t * MM  # 40 mm (espesor grating en mm)
    largo  = P.largo_y_m * MM      # 23 000 mm

    # ── 1. Ménsulas PTE 100×50×4 mm ──────────────────────────────────────
    for yj, y in enumerate(P.ejes_y_m):
        crear_pte(
            doc, grp_pas,
            V(X_B, y, z_piso - 0.050),
            V(x_ini, y, z_piso - 0.050),
            100.0, 50.0, 4.0,
            f"Mensula_Pas_{yj}", metricas, "m_pte_160x40x4"
        )
        metricas["m_mensulas_pasarela"] += vuelo

    # ── 2. Grating Tramex (extrusión sólida única — optimización RAM) ──────
    grating = Part.makeBox(ancho * MM, largo, esp_g,
                           App.Vector(x_ini * MM, 0.0, z_piso * MM))
    add_feature(doc, grating, "Piso_Tramex_Pasarela", "grating", grp_pas)
    metricas["m2_grating"] = ancho * P.largo_y_m
    print(f"  [Pasarela] Grating: {ancho:.2f}m × {P.largo_y_m:.2f}m "
          f"= {metricas['m2_grating']:.2f} m²")

    # ── 3. Barandas longitudinales Ø48 mm ─────────────────────────────────
    z_bar_mm = (z_piso + P.pas_grating_t + h_bar) * MM
    for lado, x_bar in enumerate([
        (x_ini + r_tubo / MM),
        (x_ini + ancho - r_tubo / MM),
    ]):
        cil = Part.makeCylinder(r_tubo, largo,
                                App.Vector(x_bar * MM, 0.0, z_bar_mm),
                                App.Vector(0, 1, 0))
        add_feature(doc, cil, f"Baranda_Long_{lado}", "baranda", grp_pas)
        metricas["m_baranda_tubo48"] += P.largo_y_m

    # ── 4. Montantes de baranda Ø48 mm ────────────────────────────────────
    z_mont_bot = (z_piso + P.pas_grating_t) * MM
    h_mont_mm  = h_bar * MM
    for yj, y in enumerate(P.ejes_y_m):
        for lado, x_bar in enumerate([
            (x_ini + r_tubo / MM),
            (x_ini + ancho - r_tubo / MM),
        ]):
            mont = Part.makeCylinder(
                r_tubo, h_mont_mm,
                App.Vector(x_bar * MM, y * MM - r_tubo, z_mont_bot),
                App.Vector(0, 0, 1)
            )
            add_feature(doc, mont, f"Montante_Bar_{yj}_{lado}",
                        "baranda", grp_pas)
            metricas["m_baranda_tubo48"] += h_bar


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 13: CÁLCULO DE ÁREA DE CUBIERTA CON TRIGONOMETRÍA EXACTA
# ══════════════════════════════════════════════════════════════════════════════

def calcular_area_cubierta(P: ParametrosBodega) -> Tuple[float, float, float]:
    """
    Calcula el área real de cubierta usando Pitágoras (LOD 500).
    Retorna: (L_faldon_oeste_m, L_faldon_este_m, area_total_m2)
    """
    L_H   = P.luz_x_m / 2.0           # Luz horizontal de cada faldón: 11.505 m
    dh_O  = P.z_cresta_oeste_m - P.z_alero_oeste_m   # 11.07 - 5.33 = 5.74 m
    dh_E  = P.z_cresta_este_m  - P.z_alero_este_m    #  8.10 - 5.33 = 2.77 m
    L_O   = math.sqrt(L_H ** 2 + dh_O ** 2)
    L_E   = math.sqrt(L_H ** 2 + dh_E ** 2)
    A_cub = (L_O + L_E) * P.largo_y_m
    return L_O, L_E, A_cub


# ══════════════════════════════════════════════════════════════════════════════
# SECCIÓN 14: FUNCIÓN PRINCIPAL — ORQUESTADOR DEL SISTEMA BIM
# ══════════════════════════════════════════════════════════════════════════════

def main(P: Optional[ParametrosBodega] = None) -> None:
    """
    Punto de entrada principal.
    Crea el documento FreeCAD, instancia todos los grupos BIM y llama a cada
    módulo de modelado en el orden correcto.
    """
    if not _FREECAD_AVAILABLE:
        print("ERROR: FreeCAD no está disponible en este entorno Python.")
        print("       Ejecuta este script desde dentro de FreeCAD (Macro > Ejecutar).")
        return

    if P is None:
        P = ParametrosBodega()

    DOC_NAME = "Bodega_Shed_BIM_LOD500"
    # Cerrar documento previo si existe
    try:
        App.closeDocument(DOC_NAME)
    except Exception:
        pass
    doc = App.newDocument(DOC_NAME)
    doc.Label = "Bodega Industrial Shed 23×23 m — LOD 500"

    DIR_OUT = "/home/brahian/Escritorio/bodega juan/fcad"
    os.makedirs(DIR_OUT, exist_ok=True)

    print(f"\n{'='*60}")
    print(f"BIM LOD 500 — Bodega Industrial Shed 23.01×23.00 m")
    print(f"Autor: Ing. Angel Torres | NSR-10 / AISC 360")
    print(f"{'='*60}")

    metricas = init_metricas()

    # ── Grupos Jerárquicos BIM (IFC-ready) ───────────────────────────────────
    grp_cim     = doc.addObject("App::DocumentObjectGroup", "01_Cimentacion")
    grp_rebar   = doc.addObject("App::DocumentObjectGroup", "01b_Refuerzo_y_Malla")
    grp_col     = doc.addObject("App::DocumentObjectGroup", "02_Columnas")
    grp_cercha  = doc.addObject("App::DocumentObjectGroup", "03_Cerchas_Warren")
    grp_amarre  = doc.addObject("App::DocumentObjectGroup", "04_Vigas_Amarre")
    grp_arr     = doc.addObject("App::DocumentObjectGroup", "05_Templetes_Arriostram")
    grp_correas = doc.addObject("App::DocumentObjectGroup", "06_Correas_C200")
    grp_muros   = doc.addObject("App::DocumentObjectGroup", "07_Muros_Mamposteria")
    grp_colt    = doc.addObject("App::DocumentObjectGroup", "07b_Columnetas_Dinteles")
    grp_pas     = doc.addObject("App::DocumentObjectGroup", "08_Pasarela_Mtto")
    grp_placas  = doc.addObject("App::DocumentObjectGroup", "09_Placas_Pernos")

    # ── Modelado Secuencial ───────────────────────────────────────────────────
    print("\n[1/9] Modelando Cimentación Reticular...")
    modelar_cimentacion(doc, grp_cim, grp_rebar, metricas, P)

    print("[2/9] Modelando Placa/Contrapiso Industrial + Malla Electrosoldada...")
    modelar_contrapiso(doc, grp_cim, grp_rebar, metricas, P)

    print("[3/9] Modelando Columnas (IPE-300 + Doble PTE 200×100)...")
    modelar_columnas(doc, grp_col, metricas, P)

    print("[4/9] Modelando Cerchas Warren Shed (5 pórticos)...")
    modelar_cerchas(doc, grp_cercha, metricas, P)

    print("[5/9] Modelando Vigas de Amarre Metálicas...")
    modelar_vigas_amarre(doc, grp_amarre, metricas, P)

    print("[6/9] Modelando Templetes / Arriostramientos (San Andrés)...")
    modelar_templetes(doc, grp_arr, metricas, P)

    print("[7/9] Modelando Correas de Cubierta C200...")
    modelar_correas(doc, grp_correas, metricas, P)

    print("[8/9] Modelando Muros de Mampostería + Columnetas + Dinteles...")
    modelar_muros_mamposteria(doc, grp_muros, grp_colt, metricas, P)

    print("[9/9] Modelando Pasarela de Mantenimiento LOD 500 (Eje B)...")
    modelar_pasarela(doc, grp_pas, metricas, P)

    # ── Área de cubierta (trigonometría exacta) ───────────────────────────────
    L_O, L_E, A_cub = calcular_area_cubierta(P)
    metricas["m2_cubierta_exacta"] = A_cub
    print(f"\n  Cubierta (Pitágoras): L_O={L_O:.3f}m | L_E={L_E:.3f}m | "
          f"A={A_cub:.2f} m²")

    # ── Recomputar ────────────────────────────────────────────────────────────
    doc.recompute()

    # ── Exportar métricas a JSON (para Módulo 3 y 5) ─────────────────────────
    ruta_json = os.path.join(DIR_OUT, "bodega_datos_lod500.json")
    with open(ruta_json, "w", encoding="utf-8") as fj:
        json.dump(metricas, fj, indent=4, ensure_ascii=False)
    print(f"\n  Métricas exportadas a: {ruta_json}")

    # ── Guardar FCStd ─────────────────────────────────────────────────────────
    ruta_fcstd = os.path.join(DIR_OUT, "Bodega_Shed_BIM_LOD500_v2.FCStd")
    try:
        doc.saveAs(ruta_fcstd)
        print(f"  Modelo guardado en:    {ruta_fcstd}")
    except Exception as e:
        print(f"  WARN: No se pudo guardar el .FCStd: {e}")

    # ── Resumen ───────────────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print("RESUMEN DE CANTIDADES MODELO BIM:")
    print(f"  Acero estructural IPE-300:    {metricas['m_ipe300']:.1f} m")
    print(f"  Acero PTE 150×100×5:          {metricas['m_pte_150x100x5']:.1f} m")
    print(f"  Acero PTE 80×80×4:            {metricas['m_pte_80x80x4']:.1f} m")
    print(f"  Acero PTE 160×40×4:           {metricas['m_pte_160x40x4']:.1f} m")
    print(f"  Acero PTE 200×100×5 (doble):  {metricas['m_pte_200x100x5']:.1f} m")
    print(f"  Correas C200:                  {metricas['m_c200']:.1f} m")
    print(f"  Concreto zapatas:              {metricas['m3_zapatas']:.2f} m³")
    print(f"  Concreto pedestales:           {metricas['m3_pedestales']:.2f} m³")
    print(f"  Concreto vigas cim. X:         {metricas['m3_vigas_cim_x']:.2f} m³")
    print(f"  Concreto vigas cim. Y:         {metricas['m3_vigas_cim_y']:.2f} m³")
    print(f"  Concreto contrapiso:           {metricas['m3_contrapiso']:.2f} m³")
    print(f"  Rebar No.5 (5/8\"):             {metricas['m_rb_5_8']:.1f} m")
    print(f"  Rebar No.4 (1/2\"):             {metricas['m_rb_1_2']:.1f} m")
    print(f"  Rebar No.3 (3/8\") estribos:   {metricas['m_rb_3_8']:.1f} m")
    print(f"  Malla electrosoldada 6mm:      {metricas['m_malla_6mm']:.1f} m")
    print(f"  Pernos A325M 3/4\":             {metricas['n_pernos_a325']} und")
    print(f"  Pernos anclaje F1554 1\":       {metricas['n_pernos_anclaje']} und")
    print(f"  Grating pasarela:              {metricas['m2_grating']:.2f} m²")
    print(f"  Área cubierta exacta:          {metricas['m2_cubierta_exacta']:.2f} m²")
    print(f"{'='*60}")
    print("BIM LOD 500 generado exitosamente.")


# ══════════════════════════════════════════════════════════════════════════════
# PUNTO DE ENTRADA — Ejecución como Macro FreeCAD o como script
# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    main(ParametrosBodega())

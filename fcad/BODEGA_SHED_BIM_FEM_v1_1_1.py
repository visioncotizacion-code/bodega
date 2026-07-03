# -*- coding: utf-8 -*-
# =============================================================================
#  MACRO FREECAD  –  BODEGA SHED 23×23 m  –  BIM LOD 400 + FEM + PLANOS
#  Versión : 1.1.1
#  Autor   : Ing. Angel Torres
#  Fecha   : 2026-07-01
#
#  ADVERTENCIA LEGAL:
#  Este archivo es un BOSQUEJO de modelado paramétrico y NO constituye un
#  documento de ingeniería oficial.  Requiere verificación y firma de un
#  Ingeniero Estructural certificado antes de ser utilizado en obra.
#  Normas de referencia: NSR-10 (Colombia), AISC 360, AWS D1.1, AWS D1.8,
#  ASTM A500 Gr.C, ASTM A572 Gr.50, ASTM A325M, ASTM F1554.
# =============================================================================

"""
MACRO ULTRA-COMPLEJA – FREECAD BIM + FEM – BODEGA SHED 23×23 m
================================================================
Módulos implementados
─────────────────────
  M-01  Parámetros globales del proyecto y materiales
  M-02  Geometría nodal (ejes, cotas altimétricas)
  M-03  Modelado 3-D BIM – columnas centrales (PTE Doble 200×100×5)
  M-04  Modelado 3-D BIM – columnas perimetrales (PTE Doble 200×100×5)
  M-05  Modelado 3-D BIM – cerchas Shed (cuerdas + celosía Pratt)
  M-06  Modelado 3-D BIM – vigas de amarre longitudinales (puntales)
  M-07  Modelado 3-D BIM – correas de cubierta (C/Z galvanizado)
  M-08  Modelado 3-D BIM – arriostramientos (Cruces de San Andrés)
  M-09  Modelado 3-D BIM – placas base y pernos de anclaje
  M-10  Modelado 3-D BIM – cimentación (zapatas + vigas de amarre)
  M-11  Modelado 3-D BIM – pasarela metálica de mantenimiento
  M-12  BOM – Tabla de materiales completa (LOD 400)
  M-13  Tornillería estructural (A325M / F1554)
  M-14  Grupos BIM y metadatos IFC
  M-15  Análisis FEM – malla, materiales, condiciones de contorno
  M-16  Análisis FEM – cargas (peso propio, sobrecarga, viento, sismo)
  M-17  Análisis FEM – ejecución del solver y post-proceso
  M-18  Generación de planos técnicos (TechDraw)
  M-19  Exportación: IFC, STEP, PDF
  M-20  Informe HTML de resultados
"""

# ─────────────────────────────────────────────────────────────────────────────
# IMPORTACIONES
# ─────────────────────────────────────────────────────────────────────────────
import FreeCAD as App
import FreeCADGui as Gui
import Part
import Draft
import Arch
import os
import math
import datetime

# Módulos FEM (disponibles en FreeCAD ≥ 0.19)
try:
    import FemGui
    import ObjectsFem
    from femtools import ccxtools
    FEM_AVAILABLE = True
except ImportError:
    FEM_AVAILABLE = False
    App.Console.PrintWarning("⚠  Módulo FEM no disponible. Saltar M-15 a M-17.\n")

# TechDraw para planos
try:
    import TechDraw
    import TechDrawGui
    TECHDRAW_AVAILABLE = True
except ImportError:
    TECHDRAW_AVAILABLE = False
    App.Console.PrintWarning("⚠  Módulo TechDraw no disponible. Saltar M-18.\n")

# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-01  PARÁMETROS GLOBALES DEL PROYECTO Y MATERIALES
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class ProyectoConfig:
    """Parámetros globales del proyecto – Bodega Shed 23×23 m."""

    # ── Identificación ──────────────────────────────────────────────────────
    NOMBRE_PROYECTO  = "BODEGA SHED 23×23 m – LUZ FRACCIONADA CON COLUMNA CENTRAL"
    VERSION_MACRO    = "1.1.1"
    AUTOR            = "Ing. Angel Torres"
    FECHA            = "2026-07-01"
    NORMA_PRINCIPAL  = "NSR-10 (Colombia) + AISC 360 + AWS D1.1/D1.8"
    ADVERTENCIA      = (
        "BOSQUEJO – NO ES UN DOCUMENTO OFICIAL.\n"
        "Requiere verificación de Ingeniero Estructural certificado."
    )

    # ── Geometría principal (mm) ─────────────────────────────────────────────
    LUZ_TOTAL_X      = 23000.0   # Ancho total de la nave
    LUZ_TOTAL_Y      = 23000.0   # Profundidad total de la nave
    SEMILUZ          = 11500.0   # Vano fraccionado (Eje A-B y B-C)
    SEP_PORTICOS     = 5750.0    # Separación entre pórticos (Y)
    N_PORTICOS       = 5         # Número de pórticos (1…5)

    # ── Cotas altimétricas (mm) ──────────────────────────────────────────────
    Z_PEDESTAL       =     0.0   # Base placa metálica
    Z_ALERO          =  5000.0   # Altura libre perimetral (Ejes A y C)
    Z_VALLE_SHED     =  7750.0   # Valle del monitor Shed
    Z_CUMBRERA       =  9750.0   # Cumbrera superior del monitor
    ALTURA_COL_PERI  =  5000.0   # Columnas perimetrales
    ALTURA_COL_CENT  =  7750.0   # Columnas centrales (hasta valle)
    PENDIENTE_PCT    =    10.0   # Pendiente cubierta 10 %

    # ── Secciones estructurales (mm) ─────────────────────────────────────────
    # PTE Doble 200×100×5 (columnas)
    PTE_COL_H        =  200.0
    PTE_COL_B        =  100.0
    PTE_COL_T        =    5.0
    PTE_COL_T_DISENO =    4.65  # 0.93 × t_nom (NSR-10)

    # PTE Cuerda cercha  80×40×3
    PTE_CUERDA_H     =   80.0
    PTE_CUERDA_B     =   40.0
    PTE_CUERDA_T     =    3.0

    # PTE Celosía (diagonales/montantes) 40×40×2.5
    PTE_CEL_H        =   40.0
    PTE_CEL_B        =   40.0
    PTE_CEL_T        =    2.5

    # PTE Puntal longitudinal 160×40×4
    PTE_PUNT_H       =  160.0
    PTE_PUNT_B       =   40.0
    PTE_PUNT_T        =   4.0

    # PTE Paral persiana 150×50×3
    PTE_PARAL_H      =  150.0
    PTE_PARAL_B      =   50.0
    PTE_PARAL_T      =    3.0

    # Varilla arriostramiento ⌀25.4 mm (1")
    DIA_VARILLA      =   25.4

    # ── Placas base (mm) ─────────────────────────────────────────────────────
    PLACA_BASE_L     =  400.0
    PLACA_BASE_B     =  400.0
    PLACA_BASE_T     =   25.0

    # ── Cimentación (mm) ─────────────────────────────────────────────────────
    ZAPATA_PERI_L    = 1800.0
    ZAPATA_PERI_B    = 1800.0
    ZAPATA_PERI_H    =  400.0
    ZAPATA_CENT_L    = 2500.0
    ZAPATA_CENT_B    = 2500.0
    ZAPATA_CENT_H    =  500.0
    PEDESTAL_L       =  500.0
    PEDESTAL_B       =  500.0
    PEDESTAL_H       =  500.0
    DF               = 1200.0   # Profundidad de desplante
    VIGA_AM_PRI_B    =  300.0
    VIGA_AM_PRI_H    =  600.0
    VIGA_AM_SEC_B    =  300.0
    VIGA_AM_SEC_H    =  400.0

    # ── Separaciones secundarias (mm) ────────────────────────────────────────
    SEP_CORREAS      = 1500.0
    SEP_PARALES      = 1500.0

    # ── Propiedades mecánicas ─────────────────────────────────────────────────
    # Acero ASTM A500 Gr.C (PTE)
    E_ACERO          = 200000.0  # MPa
    FY_A500C         =    315.0  # MPa (fluencia)
    FU_A500C         =    427.0  # MPa (tensión última)
    # Acero ASTM A572 Gr.50 (platinas)
    FY_A572_50       =    345.0  # MPa
    FU_A572_50       =    450.0  # MPa
    # Concreto
    FC_CONCRETO      =     21.0  # MPa (f'c)
    FY_REFUERZO      =    420.0  # MPa (A706)
    # Densidades (kg/m³)
    DENS_ACERO       =   7850.0
    DENS_CONCRETO    =   2400.0
    NU_ACERO         =      0.3  # Relación de Poisson


class MaterialesBIM:
    """Definición completa de materiales para el modelo BIM y FEM."""

    TABLA = {
        # id: {nombre, norma, fy, fu, E, nu, densidad, color_RGB}
        "A500C": {
            "nombre"   : "Acero PTE ASTM A500 Grado C",
            "norma"    : "NTC 4526 / ASTM A500 Gr.C",
            "fy_MPa"   : 315.0,
            "fu_MPa"   : 427.0,
            "E_MPa"    : 200000.0,
            "nu"       : 0.3,
            "dens"     : 7850.0,
            "color"    : (0.7, 0.7, 0.7),
            "uso"      : "Columnas PTE Doble, Cuerdas Cercha, Celosía, Puntales",
        },
        "A572_50": {
            "nombre"   : "Acero Platina ASTM A572 Grado 50",
            "norma"    : "NTC 1985 / ASTM A572 Gr.50",
            "fy_MPa"   : 345.0,
            "fu_MPa"   : 450.0,
            "E_MPa"    : 200000.0,
            "nu"       : 0.3,
            "dens"     : 7850.0,
            "color"    : (0.4, 0.6, 0.9),
            "uso"      : "Platinas de conexión, Gussets, Cartelas, Placa Base",
        },
        "A325M": {
            "nombre"   : "Perno Alta Resistencia ASTM A325M",
            "norma"    : "NTC 4029 / ASTM A325M",
            "fy_MPa"   : 635.0,
            "fu_MPa"   : 825.0,
            "E_MPa"    : 200000.0,
            "nu"       : 0.3,
            "dens"     : 7850.0,
            "color"    : (0.2, 0.2, 0.2),
            "uso"      : "Conexiones deslizamiento crítico en nodos maestros",
        },
        "F1554": {
            "nombre"   : "Perno Anclaje ASTM F1554 Grado 55",
            "norma"    : "ASTM F1554 Gr.55",
            "fy_MPa"   : 380.0,
            "fu_MPa"   : 520.0,
            "E_MPa"    : 200000.0,
            "nu"       : 0.3,
            "dens"     : 7850.0,
            "color"    : (0.1, 0.1, 0.5),
            "uso"      : "Pernos de anclaje embebidos en pedestal de concreto",
        },
        "CONCRETO_21": {
            "nombre"   : "Concreto f'c=21 MPa (3000 psi)",
            "norma"    : "NTC / NSR-10 Título C",
            "fy_MPa"   : None,
            "fu_MPa"   : None,
            "E_MPa"    : 21538.0,  # 4700√f'c
            "nu"       : 0.2,
            "dens"     : 2400.0,
            "color"    : (0.85, 0.85, 0.75),
            "uso"      : "Zapatas, Pedestales, Vigas de amarre",
        },
        "A706": {
            "nombre"   : "Acero Refuerzo ASTM A706 / NTC 2289",
            "norma"    : "ASTM A706 / NTC 2289",
            "fy_MPa"   : 420.0,
            "fu_MPa"   : 550.0,
            "E_MPa"    : 200000.0,
            "nu"       : 0.3,
            "dens"     : 7850.0,
            "color"    : (0.3, 0.1, 0.1),
            "uso"      : "Barras corrugadas No.5 long., estribos No.3",
        },
    }

    @classmethod
    def crear_material_freecad(cls, doc, mat_id):
        """Crea un objeto Material FreeCAD/Arch para el material dado."""
        m = cls.TABLA[mat_id]
        mat_obj = doc.addObject("App::MaterialObject", "MAT_" + mat_id)
        mat_obj.Material = {
            "Name"              : m["nombre"],
            "Father"            : "Metal" if m["fy_MPa"] else "Concrete",
            "YoungsModulus"     : f"{m['E_MPa']} MPa",
            "PoissonRatio"      : str(m["nu"]),
            "Density"           : f"{m['dens']} kg/m^3",
            "YieldStrength"     : f"{m['fy_MPa']} MPa" if m["fy_MPa"] else "N/A",
            "UltimateStrength"  : f"{m['fu_MPa']} MPa" if m["fu_MPa"] else "N/A",
            "StandardCode"      : m["norma"],
            "Description"       : m["uso"],
        }
        return mat_obj


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-02  GEOMETRÍA NODAL
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class GeometriaNodal:
    """
    Genera la matriz de nodos globales de la estructura.
    Sistema: X = ancho (A→B→C), Y = profundidad (1→5), Z = altura.
    Unidades: mm.
    """

    def __init__(self, cfg: ProyectoConfig):
        self.cfg = cfg

    def ejes_x(self):
        """Coordenadas X de los tres ejes longitudinales."""
        return {
            "A": 0.0,
            "B": self.cfg.SEMILUZ,
            "C": self.cfg.LUZ_TOTAL_X,
        }

    def ejes_y(self):
        """Coordenadas Y de los 5 pórticos transversales."""
        return {
            str(i + 1): i * self.cfg.SEP_PORTICOS
            for i in range(self.cfg.N_PORTICOS)
        }

    def altura_cordon_superior(self, x):
        """
        Z del cordón superior de la cercha en la coordenada X dada.
        Pendiente 10 % desde el alero en Eje A hacia el valle en Eje B;
        segundo plano del monitor desde el valle hacia la cumbrera.
        """
        if x <= self.cfg.SEMILUZ:
            # Primer plano: A→B  (Z_alero a Z_valle_shed)
            dz = self.cfg.Z_VALLE_SHED - self.cfg.Z_ALERO
            return self.cfg.Z_ALERO + (x / self.cfg.SEMILUZ) * dz
        else:
            # Segundo plano: B→C  (Z_valle→Z_alero, simétricamente)
            x2 = x - self.cfg.SEMILUZ
            dz = self.cfg.Z_VALLE_SHED - self.cfg.Z_ALERO
            return self.cfg.Z_ALERO + ((self.cfg.SEMILUZ - x2) / self.cfg.SEMILUZ) * dz

    def nodos_columnas(self):
        """
        Devuelve lista de dicts con los nodos base y cima de cada columna.
        """
        nodos = []
        ejes_x = self.ejes_x()
        ejes_y = self.ejes_y()
        for eje_x, xv in ejes_x.items():
            tipo = "CENTRAL" if eje_x == "B" else "PERIMETRAL"
            z_cima = (self.cfg.ALTURA_COL_CENT
                      if eje_x == "B"
                      else self.cfg.ALTURA_COL_PERI)
            for eje_y, yv in ejes_y.items():
                nodos.append({
                    "id"     : f"COL_{eje_x}{eje_y}",
                    "tipo"   : tipo,
                    "eje_x"  : eje_x,
                    "eje_y"  : eje_y,
                    "x"      : xv,
                    "y"      : yv,
                    "z_base" : 0.0,
                    "z_cima" : z_cima,
                })
        return nodos


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  UTILIDADES GEOMÉTRICAS
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def make_hollow_rect_profile(doc, name, height, width, thickness):
    """
    Crea un perfil rectangular hueco (PTE) en el plano XY.
    height = dimensión en Z (eje fuerte), width = dimensión en X.
    Devuelve la cara (Part.Face) del perfil.
    """
    # Perfil exterior
    p_ext = Part.makePolygon([
        App.Vector(-width / 2, -height / 2, 0),
        App.Vector( width / 2, -height / 2, 0),
        App.Vector( width / 2,  height / 2, 0),
        App.Vector(-width / 2,  height / 2, 0),
        App.Vector(-width / 2, -height / 2, 0),
    ])
    # Perfil interior
    t  = thickness
    p_int = Part.makePolygon([
        App.Vector(-width / 2 + t, -height / 2 + t, 0),
        App.Vector( width / 2 - t, -height / 2 + t, 0),
        App.Vector( width / 2 - t,  height / 2 - t, 0),
        App.Vector(-width / 2 + t,  height / 2 - t, 0),
        App.Vector(-width / 2 + t, -height / 2 + t, 0),
    ])
    face = Part.Face([p_ext, p_int])
    return face


def extrude_profile(face, direction_vec, length):
    """Extruye una cara en la dirección dada (normalizada × length)."""
    d = direction_vec.normalize()
    return face.extrude(d * length)


def make_column_double_pte(doc, name, x, y, z_base, z_top, cfg):
    """
    Columna doble PTE 200×100×5 mm.
    Los dos tubos se unen por sus caras de 200 mm → sección 200×200 con tabique.
    Retorna el sólido FreeCAD Part.
    """
    h   = cfg.PTE_COL_H
    b   = cfg.PTE_COL_B
    t   = cfg.PTE_COL_T
    lng = z_top - z_base

    # Tubo izquierdo (centrado en x-b/2)
    face1 = make_hollow_rect_profile(doc, name + "_t1", h, b, t)
    solid1 = extrude_profile(face1, App.Vector(0, 0, 1), lng)
    solid1.translate(App.Vector(x - b / 2, y, z_base))

    # Tubo derecho (centrado en x+b/2)
    face2 = make_hollow_rect_profile(doc, name + "_t2", h, b, t)
    solid2 = extrude_profile(face2, App.Vector(0, 0, 1), lng)
    solid2.translate(App.Vector(x + b / 2, y, z_base))

    # Unión booleana
    union = solid1.fuse(solid2)

    obj = doc.addObject("Part::Feature", name)
    obj.Shape = union
    obj.Label = name
    return obj


def make_rect_tube(doc, name, pt_start, pt_end, height_sec, width_sec, thick):
    """
    Perfil PTE rectangular entre dos puntos 3-D.
    height_sec = dimensión en el plano de la cercha (eje fuerte).
    Retorna objeto FreeCAD.
    """
    vec = pt_end - pt_start
    lng = vec.Length
    if lng < 1e-6:
        return None

    face = make_hollow_rect_profile(doc, name + "_p", height_sec, width_sec, thick)
    solid = extrude_profile(face, App.Vector(0, 0, 1), lng)

    # Rotación para alinear eje Z local con el vector del miembro
    z_local = App.Vector(0, 0, 1)
    axis    = z_local.cross(vec.normalize())
    angle   = math.degrees(math.acos(max(-1, min(1, z_local.dot(vec.normalize())))))

    if axis.Length > 1e-9 and abs(angle) > 1e-6:
        rot = App.Rotation(axis, angle)
        solid.rotate(App.Vector(0, 0, 0), axis, angle)

    solid.translate(pt_start)

    obj = doc.addObject("Part::Feature", name)
    obj.Shape = solid
    obj.Label = name
    return obj


def make_round_rod(doc, name, pt_start, pt_end, radius):
    """Barra redonda (varilla arriostramiento) entre dos puntos."""
    vec = pt_end - pt_start
    lng = vec.Length
    if lng < 1e-6:
        return None

    circle = Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), radius)
    face   = Part.Face(Part.Wire(circle.toShape()))
    solid  = face.extrude(App.Vector(0, 0, lng))

    z_local = App.Vector(0, 0, 1)
    axis    = z_local.cross(vec.normalize())
    angle   = math.degrees(math.acos(max(-1, min(1, z_local.dot(vec.normalize())))))
    if axis.Length > 1e-9 and abs(angle) > 1e-6:
        solid.rotate(App.Vector(0, 0, 0), axis, angle)

    solid.translate(pt_start)
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = solid
    obj.Label = name
    return obj


def make_box(doc, name, x, y, z, lx, ly, lz):
    """Caja rectangular (zapatas, pedestales, placas base)."""
    box = Part.makeBox(lx, ly, lz,
                       App.Vector(x - lx / 2, y - ly / 2, z),
                       App.Vector(0, 0, 1))
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = box
    obj.Label = name
    return obj


def make_cylinder(doc, name, cx, cy, z, radius, height):
    """Cilindro (pernos, varillas de anclaje)."""
    cyl = Part.makeCylinder(radius, height,
                            App.Vector(cx, cy, z),
                            App.Vector(0, 0, 1))
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = cyl
    obj.Label = name
    return obj


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-03 / M-04  COLUMNAS BIM
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def modelar_columnas(doc, geo, cfg, grupos):
    """Crea todas las columnas (PTE Doble 200×100×5) y las agrega a grupos BIM."""
    objs_peri = []
    objs_cent = []

    for nodo in geo.nodos_columnas():
        nombre = "COL_" + nodo["id"]
        obj = make_column_double_pte(
            doc, nombre,
            nodo["x"], nodo["y"],
            nodo["z_base"], nodo["z_cima"],
            cfg
        )
        # Colorear
        if nodo["tipo"] == "CENTRAL":
            obj.ViewObject.ShapeColor = (0.2, 0.6, 0.9)
            objs_cent.append(obj)
        else:
            obj.ViewObject.ShapeColor = (0.4, 0.4, 0.8)
            objs_peri.append(obj)

        # Metadatos BIM en propiedades personalizadas
        obj.addProperty("App::PropertyString", "Material",    "BIM", "Material estructural")
        obj.addProperty("App::PropertyString", "Seccion",     "BIM", "Sección transversal")
        obj.addProperty("App::PropertyString", "Norma",       "BIM", "Norma de diseño")
        obj.addProperty("App::PropertyString", "EjeX",        "BIM", "Eje longitudinal")
        obj.addProperty("App::PropertyString", "EjeY",        "BIM", "Pórtico")
        obj.addProperty("App::PropertyFloat",  "Fy_MPa",      "BIM", "Esfuerzo de fluencia (MPa)")
        obj.addProperty("App::PropertyFloat",  "Fu_MPa",      "BIM", "Resistencia a tensión (MPa)")
        obj.addProperty("App::PropertyString", "Tolerancia",  "BIM", "Tolerancia de plomada")
        obj.Material   = "ASTM A500 Grado C – NTC 4526"
        obj.Seccion    = "PTE Doble 200×100×5 mm (Sección compuesta 200×200)"
        obj.Norma      = "NSR-10 Título F + AISC 360"
        obj.EjeX       = nodo["eje_x"]
        obj.EjeY       = "Pórtico " + nodo["eje_y"]
        obj.Fy_MPa     = 315.0
        obj.Fu_MPa     = 427.0
        obj.Tolerancia = "L/500 = ±12 mm (Peri) / ±16.6 mm (Central)"

    grupos["Columnas_Centrales"].extend(objs_cent)
    grupos["Columnas_Perimetrales"].extend(objs_peri)
    App.Console.PrintMessage(
        f"  ✓ Columnas modeladas: {len(objs_peri)} perim. + {len(objs_cent)} centrales\n"
    )
    return objs_peri + objs_cent


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-05  CERCHAS SHED (CUERDAS + CELOSÍA PRATT)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def nodos_cercha(x_inicio, x_fin, y_portico, z_inicio, z_fin, n_paneles):
    """
    Genera los nodos de una cercha Pratt asimétrica en el plano XZ.
    Retorna (nodos_sup, nodos_inf) como listas de App.Vector.
    """
    nodos_sup = []
    nodos_inf = []
    for i in range(n_paneles + 1):
        t   = i / n_paneles
        x   = x_inicio + t * (x_fin - x_inicio)
        z_s = z_inicio + t * (z_fin - z_inicio)   # cordón superior (inclinado)
        z_i = z_inicio                              # cordón inferior (horizontal)
        nodos_sup.append(App.Vector(x, y_portico, z_s))
        nodos_inf.append(App.Vector(x, y_portico, z_i))
    return nodos_sup, nodos_inf


def modelar_cercha_modulo(doc, prefijo, x_a, x_b, y, z_a, z_b, cfg, grupos):
    """
    Modela un módulo de cercha Shed de 11.5 m (Pratt) con:
    - Cuerdas superior e inferior (PTE 80×40×3)
    - Diagonales y montantes (PTE 40×40×2.5)
    Retorna lista de objetos creados.
    """
    N_PANELES   = 8   # Número de paneles Pratt
    objs        = []

    sup, inf = nodos_cercha(x_a, x_b, y, z_a, z_b, N_PANELES)

    # ── Cuerdas ──────────────────────────────────────────────────────────────
    for i in range(N_PANELES):
        # Cuerda superior
        obj = make_rect_tube(
            doc, f"{prefijo}_CS_{i}",
            sup[i], sup[i + 1],
            cfg.PTE_CUERDA_H, cfg.PTE_CUERDA_B, cfg.PTE_CUERDA_T
        )
        if obj:
            obj.ViewObject.ShapeColor = (0.9, 0.5, 0.1)
            obj.addProperty("App::PropertyString", "Material", "BIM", "")
            obj.addProperty("App::PropertyString", "Tipo",     "BIM", "")
            obj.Material = "ASTM A500 Gr.C"
            obj.Tipo     = "Cuerda Superior – Flexocompresión"
            grupos["Cerchas_Cuerdas"].append(obj)
            objs.append(obj)

        # Cuerda inferior
        obj = make_rect_tube(
            doc, f"{prefijo}_CI_{i}",
            inf[i], inf[i + 1],
            cfg.PTE_CUERDA_H, cfg.PTE_CUERDA_B, cfg.PTE_CUERDA_T
        )
        if obj:
            obj.ViewObject.ShapeColor = (0.9, 0.7, 0.1)
            obj.addProperty("App::PropertyString", "Material", "BIM", "")
            obj.addProperty("App::PropertyString", "Tipo",     "BIM", "")
            obj.Material = "ASTM A500 Gr.C"
            obj.Tipo     = "Cuerda Inferior – Tracción CJP-UT"
            grupos["Cerchas_Cuerdas"].append(obj)
            objs.append(obj)

    # ── Montantes verticales ──────────────────────────────────────────────────
    for i in range(N_PANELES + 1):
        if i == 0 or i == N_PANELES:
            continue  # Apoyos: no hay montante en extremos
        obj = make_rect_tube(
            doc, f"{prefijo}_MT_{i}",
            inf[i], sup[i],
            cfg.PTE_CEL_H, cfg.PTE_CEL_B, cfg.PTE_CEL_T
        )
        if obj:
            obj.ViewObject.ShapeColor = (0.2, 0.8, 0.4)
            obj.addProperty("App::PropertyString", "Material", "BIM", "")
            obj.addProperty("App::PropertyString", "Tipo",     "BIM", "")
            obj.Material = "ASTM A500 Gr.C"
            obj.Tipo     = "Montante – Pratt"
            grupos["Cerchas_Celosia"].append(obj)
            objs.append(obj)

    # ── Diagonales (Pratt: tracción bajo gravedad) ────────────────────────────
    for i in range(N_PANELES):
        # Diagonal converge de nodo inferior derecho al superior izquierdo siguiente
        obj = make_rect_tube(
            doc, f"{prefijo}_DG_{i}",
            inf[i + 1], sup[i],
            cfg.PTE_CEL_H, cfg.PTE_CEL_B, cfg.PTE_CEL_T
        )
        if obj:
            obj.ViewObject.ShapeColor = (0.8, 0.2, 0.2)
            obj.addProperty("App::PropertyString", "Material", "BIM", "")
            obj.addProperty("App::PropertyString", "Tipo",     "BIM", "")
            obj.Material = "ASTM A500 Gr.C"
            obj.Tipo     = "Diagonal – Pratt (boca de pescado en nodos)"
            grupos["Cerchas_Celosia"].append(obj)
            objs.append(obj)

    return objs


def modelar_cerchas(doc, geo, cfg, grupos):
    """Modela todas las cerchas Shed de la nave (2 módulos × 5 pórticos)."""
    ejes_x = geo.ejes_x()
    ejes_y = geo.ejes_y()
    objs   = []

    for eje_y, yv in ejes_y.items():
        # Módulo A→B
        objs += modelar_cercha_modulo(
            doc,
            f"CERCHA_AB_P{eje_y}",
            ejes_x["A"], ejes_x["B"], yv,
            cfg.Z_ALERO, cfg.Z_VALLE_SHED,
            cfg, grupos
        )
        # Módulo B→C (simétrico invertido)
        objs += modelar_cercha_modulo(
            doc,
            f"CERCHA_BC_P{eje_y}",
            ejes_x["B"], ejes_x["C"], yv,
            cfg.Z_VALLE_SHED, cfg.Z_ALERO,
            cfg, grupos
        )

    App.Console.PrintMessage(f"  ✓ Cerchas modeladas: {len(objs)} miembros totales\n")
    return objs


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-06  VIGAS DE AMARRE LONGITUDINALES (PUNTALES 160×40×4)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def modelar_puntales(doc, geo, cfg, grupos):
    """
    Puntales longitudinales PTE 160×40×4 mm que interconectan los pórticos.
    Se colocan a nivel de cordón inferior de las cerchas (Z_alero) y
    a nivel de cordón superior (nivel de correa).
    """
    ejes_x  = geo.ejes_x()
    ejes_y  = geo.ejes_y()
    ys      = sorted(ejes_y.values())
    objs    = []

    niveles_z = [cfg.Z_ALERO, cfg.Z_VALLE_SHED - 500]  # dos hiladas de puntales

    for eje_x, xv in ejes_x.items():
        for zv in niveles_z:
            for j in range(len(ys) - 1):
                y1 = ys[j]
                y2 = ys[j + 1]
                nombre = f"PUNT_{eje_x}_Z{int(zv)}_Y{j+1}{j+2}"
                obj = make_rect_tube(
                    doc, nombre,
                    App.Vector(xv, y1, zv),
                    App.Vector(xv, y2, zv),
                    cfg.PTE_PUNT_H, cfg.PTE_PUNT_B, cfg.PTE_PUNT_T
                )
                if obj:
                    obj.ViewObject.ShapeColor = (0.5, 0.3, 0.8)
                    obj.addProperty("App::PropertyString", "Material", "BIM", "")
                    obj.addProperty("App::PropertyString", "Tipo",     "BIM", "")
                    obj.Material = "ASTM A500 Gr.C"
                    obj.Tipo     = "Puntal longitudinal / Viga de amarre"
                    grupos["Puntales_Longitudinales"].append(obj)
                    objs.append(obj)

    App.Console.PrintMessage(f"  ✓ Puntales longitudinales: {len(objs)}\n")
    return objs


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-07  CORREAS DE CUBIERTA (separación 1.50 m)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def modelar_correas(doc, geo, cfg, grupos):
    """
    Correas transversales a 1500 mm de separación sobre el plano inclinado
    de cada módulo de cercha. Se representa con perfil PTE simplificado
    (en producción se usarían perfiles C/Z galvanizados).
    """
    ejes_x  = geo.ejes_x()
    ejes_y  = geo.ejes_y()
    ys      = sorted(ejes_y.values())
    objs    = []

    # Para cada módulo A→B y B→C
    for seg, (x_ini, x_fin, z_ini, z_fin) in enumerate([
        (ejes_x["A"], ejes_x["B"], cfg.Z_ALERO, cfg.Z_VALLE_SHED),
        (ejes_x["B"], ejes_x["C"], cfg.Z_VALLE_SHED, cfg.Z_ALERO),
    ]):
        # Número de correas
        longitud_inclinada = math.sqrt((x_fin - x_ini) ** 2 + (z_fin - z_ini) ** 2)
        n_correas = int(longitud_inclinada / cfg.SEP_CORREAS)

        for k in range(n_correas + 1):
            t = k / max(n_correas, 1)
            x = x_ini + t * (x_fin - x_ini)
            z = z_ini + t * (z_fin - z_ini)

            # Correa va de Y=0 a Y=23000
            nombre = f"CORREA_S{seg}_K{k}_X{int(x)}"
            obj = make_rect_tube(
                doc, nombre,
                App.Vector(x, ys[0],  z),
                App.Vector(x, ys[-1], z),
                60.0, 200.0, 2.0   # Simplificación: C200 galvanizado
            )
            if obj:
                obj.ViewObject.ShapeColor = (0.6, 0.9, 0.6)
                obj.addProperty("App::PropertyString", "Material", "BIM", "")
                obj.addProperty("App::PropertyString", "Tipo",     "BIM", "")
                obj.Material = "Acero Galvanizado Conformado en Frío"
                obj.Tipo     = "Correa C/Z – Separación 1500 mm"
                grupos["Correas_Cubierta"].append(obj)
                objs.append(obj)

    App.Console.PrintMessage(f"  ✓ Correas de cubierta: {len(objs)}\n")
    return objs


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-08  ARRIOSTRAMIENTOS (CRUCES DE SAN ANDRÉS)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def modelar_arriostramientos(doc, geo, cfg, grupos):
    """
    Cruces de San Andrés (varilla ⌀25.4 mm) en planos de cubierta y fachada.
    Solo se trabajan a tensión (miembros esbeltos).
    """
    ejes_x = geo.ejes_x()
    ejes_y = geo.ejes_y()
    ys     = sorted(ejes_y.values())
    r      = cfg.DIA_VARILLA / 2
    objs   = []

    # ── Arriostramientos en plano de cubierta (entre pórticos extremos) ───────
    for j in [0, len(ys) - 2]:   # primer y último vano
        y1 = ys[j]
        y2 = ys[j + 1]
        # Diagonal 1: nodo A-alero → nodo B-valle (cruzado)
        pA1 = App.Vector(ejes_x["A"], y1, cfg.Z_ALERO)
        pB2 = App.Vector(ejes_x["B"], y2, cfg.Z_VALLE_SHED)
        obj = make_round_rod(doc, f"ARRI_CUBIERTA_D1_V{j}", pA1, pB2, r)
        if obj:
            obj.ViewObject.ShapeColor = (1.0, 0.2, 0.5)
            obj.addProperty("App::PropertyString", "Material", "BIM", "")
            obj.addProperty("App::PropertyString", "Tipo",     "BIM", "")
            obj.Material = "Varilla Roscada 1\" ASTM A36"
            obj.Tipo     = "Arriostramiento – Cruz de San Andrés (solo tracción)"
            grupos["Arriostramientos"].append(obj)
            objs.append(obj)

        # Diagonal 2: cruzada
        pA2 = App.Vector(ejes_x["A"], y2, cfg.Z_ALERO)
        pB1 = App.Vector(ejes_x["B"], y1, cfg.Z_VALLE_SHED)
        obj = make_round_rod(doc, f"ARRI_CUBIERTA_D2_V{j}", pA2, pB1, r)
        if obj:
            obj.ViewObject.ShapeColor = (1.0, 0.2, 0.5)
            obj.addProperty("App::PropertyString", "Material", "BIM", "")
            obj.addProperty("App::PropertyString", "Tipo",     "BIM", "")
            obj.Material = "Varilla Roscada 1\" ASTM A36"
            obj.Tipo     = "Arriostramiento – Cruz de San Andrés (solo tracción)"
            grupos["Arriostramientos"].append(obj)
            objs.append(obj)

    # ── Arriostramientos de fachada (Eje 1 y Eje 5) ──────────────────────────
    for y_fac in [ys[0], ys[-1]]:
        for eje_x, xv in [("A", ejes_x["A"]), ("B", ejes_x["B"])]:
            pBase = App.Vector(xv, y_fac, 0)
            pTop  = App.Vector(
                xv + cfg.SEP_PORTICOS,
                y_fac,
                cfg.Z_ALERO if eje_x != "B" else cfg.Z_VALLE_SHED
            )
            obj = make_round_rod(
                doc, f"ARRI_FAC_{eje_x}_Y{int(y_fac)}",
                pBase, pTop, r
            )
            if obj:
                obj.ViewObject.ShapeColor = (1.0, 0.5, 0.0)
                obj.addProperty("App::PropertyString", "Material", "BIM", "")
                obj.addProperty("App::PropertyString", "Tipo",     "BIM", "")
                obj.Material = "Varilla Roscada 1\" ASTM A36"
                obj.Tipo     = "Arriostramiento de Fachada – con tensor mecánico"
                grupos["Arriostramientos"].append(obj)
                objs.append(obj)

    App.Console.PrintMessage(f"  ✓ Arriostramientos (Cruces San Andrés): {len(objs)}\n")
    return objs


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-09  PLACAS BASE Y PERNOS DE ANCLAJE
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def modelar_placas_base(doc, geo, cfg, grupos):
    """
    Placa base 400×400×25 mm + 4 pernos ASTM F1554 Gr.55 ⌀1" por columna.
    """
    objs  = []
    r_perno = 12.7   # radio perno 25.4 mm / 2
    l_emb   = 600.0  # longitud embebida (mm)

    for nodo in geo.nodos_columnas():
        x, y = nodo["x"], nodo["y"]

        # Placa base
        pb = make_box(
            doc, f"PB_{nodo['id']}",
            x, y, -cfg.PLACA_BASE_T,
            cfg.PLACA_BASE_L, cfg.PLACA_BASE_B, cfg.PLACA_BASE_T
        )
        pb.ViewObject.ShapeColor = (0.4, 0.4, 0.4)
        pb.addProperty("App::PropertyString", "Material", "BIM", "")
        pb.addProperty("App::PropertyString", "Tipo",     "BIM", "")
        pb.Material = "ASTM A572 Gr.50 / ASTM A36"
        pb.Tipo     = f"Placa Base 400×400×25 mm – {nodo['id']}"
        grupos["Placas_Base"].append(pb)
        objs.append(pb)

        # 4 pernos de anclaje
        off = 80.0  # offset desde el centro
        for dx, dy in [(off, off), (-off, off), (off, -off), (-off, -off)]:
            anc = make_cylinder(
                doc, f"ANC_{nodo['id']}_d{int(dx)}_{int(dy)}",
                x + dx, y + dy,
                -cfg.PLACA_BASE_T - l_emb,
                r_perno, l_emb + cfg.PLACA_BASE_T
            )
            anc.ViewObject.ShapeColor = (0.1, 0.1, 0.6)
            anc.addProperty("App::PropertyString", "Material", "BIM", "")
            anc.addProperty("App::PropertyString", "Tipo",     "BIM", "")
            anc.Material = "ASTM F1554 Grado 55"
            anc.Tipo     = "Perno Anclaje ⌀1\" L=600 mm – deslizamiento crítico"
            grupos["Pernos_Anclaje"].append(anc)
            objs.append(anc)

    App.Console.PrintMessage(
        f"  ✓ Placas base: {len(geo.nodos_columnas())} ud. | "
        f"Pernos anclaje: {len(geo.nodos_columnas()) * 4} ud.\n"
    )
    return objs


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-10  CIMENTACIÓN (ZAPATAS + PEDESTALES + VIGAS DE AMARRE)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def modelar_cimentacion(doc, geo, cfg, grupos):
    """
    Zapatas aisladas + pedestales de concreto + vigas de amarre primarias y secundarias.
    Nivel de desplante: Z = -(DF + ZAPATA_H).
    """
    ejes_x = geo.ejes_x()
    ejes_y = geo.ejes_y()
    ys     = sorted(ejes_y.values())
    objs   = []

    for nodo in geo.nodos_columnas():
        x, y    = nodo["x"], nodo["y"]
        central = (nodo["eje_x"] == "B")

        # ── Zapata ─────────────────────────────────────────────────────────
        zL = cfg.ZAPATA_CENT_L if central else cfg.ZAPATA_PERI_L
        zB = cfg.ZAPATA_CENT_B if central else cfg.ZAPATA_PERI_B
        zH = cfg.ZAPATA_CENT_H if central else cfg.ZAPATA_PERI_H
        z_base_zap = -(cfg.DF + zH)

        zap = make_box(doc, f"ZAP_{nodo['id']}", x, y, z_base_zap, zL, zB, zH)
        zap.ViewObject.ShapeColor = (0.85, 0.82, 0.70)
        zap.ViewObject.Transparency = 30
        zap.addProperty("App::PropertyString", "Material", "BIM", "")
        zap.addProperty("App::PropertyString", "Tipo",     "BIM", "")
        zap.Material = "Concreto f'c=21 MPa – NSR-10 Título C"
        zap.Tipo     = ("Zapata Central 2.5×2.5×0.5 m (masa anti-uplift)"
                        if central else "Zapata Perimetral 1.8×1.8×0.4 m")
        grupos["Cimentacion"].append(zap)
        objs.append(zap)

        # ── Pedestal ────────────────────────────────────────────────────────
        z_base_ped = -(cfg.PEDESTAL_H)
        ped = make_box(
            doc, f"PED_{nodo['id']}",
            x, y, z_base_ped,
            cfg.PEDESTAL_L, cfg.PEDESTAL_B, cfg.PEDESTAL_H
        )
        ped.ViewObject.ShapeColor = (0.75, 0.72, 0.60)
        ped.addProperty("App::PropertyString", "Material", "BIM", "")
        ped.addProperty("App::PropertyString", "Tipo",     "BIM", "")
        ped.Material = "Concreto f'c=21 MPa – NSR-10 Título C"
        ped.Tipo     = "Pedestal 500×500×500 mm – recubrimiento 75 mm"
        grupos["Cimentacion"].append(ped)
        objs.append(ped)

    # ── Vigas de amarre primarias (X – luz 11.5 m) ────────────────────────
    z_va = -(cfg.VIGA_AM_PRI_H)
    for eje_y, yv in ejes_y.items():
        # Viga A→B
        va_ab = make_rect_tube(
            doc, f"VA_PRI_AB_P{eje_y}",
            App.Vector(ejes_x["A"], yv, z_va),
            App.Vector(ejes_x["B"], yv, z_va),
            cfg.VIGA_AM_PRI_H, cfg.VIGA_AM_PRI_B, 0.0  # sólido
        )
        # Aquí simplificamos como sólido rectangular para la visualización
        va_ab2 = make_box(
            doc, f"VA_PRI_AB2_P{eje_y}",
            (ejes_x["A"] + ejes_x["B"]) / 2, yv, z_va,
            ejes_x["B"] - ejes_x["A"],
            cfg.VIGA_AM_PRI_B, cfg.VIGA_AM_PRI_H
        )
        va_ab2.ViewObject.ShapeColor = (0.6, 0.5, 0.3)
        va_ab2.addProperty("App::PropertyString", "Material", "BIM", "")
        va_ab2.addProperty("App::PropertyString", "Tipo",     "BIM", "")
        va_ab2.Material = "Concreto f'c=21 MPa + Refuerzo A706 No.5"
        va_ab2.Tipo     = "Viga de Amarre Primaria 300×600 mm – L=11.5 m – DES"
        grupos["Cimentacion"].append(va_ab2)
        objs.append(va_ab2)

        # Viga B→C
        va_bc = make_box(
            doc, f"VA_PRI_BC2_P{eje_y}",
            (ejes_x["B"] + ejes_x["C"]) / 2, yv, z_va,
            ejes_x["C"] - ejes_x["B"],
            cfg.VIGA_AM_PRI_B, cfg.VIGA_AM_PRI_H
        )
        va_bc.ViewObject.ShapeColor = (0.6, 0.5, 0.3)
        va_bc.addProperty("App::PropertyString", "Material", "BIM", "")
        va_bc.addProperty("App::PropertyString", "Tipo",     "BIM", "")
        va_bc.Material = "Concreto f'c=21 MPa + Refuerzo A706 No.5"
        va_bc.Tipo     = "Viga de Amarre Primaria 300×600 mm – L=11.5 m"
        grupos["Cimentacion"].append(va_bc)
        objs.append(va_bc)

    # ── Vigas de amarre secundarias (Y – luz 5.75 m) ──────────────────────
    z_vas = -(cfg.VIGA_AM_SEC_H)
    for eje_x, xv in ejes_x.items():
        for j in range(len(ys) - 1):
            y1 = ys[j]
            y2 = ys[j + 1]
            vas = make_box(
                doc, f"VA_SEC_{eje_x}_Y{j+1}{j+2}",
                xv, (y1 + y2) / 2, z_vas,
                cfg.VIGA_AM_SEC_B,
                y2 - y1,
                cfg.VIGA_AM_SEC_H
            )
            vas.ViewObject.ShapeColor = (0.7, 0.6, 0.4)
            vas.addProperty("App::PropertyString", "Material", "BIM", "")
            vas.addProperty("App::PropertyString", "Tipo",     "BIM", "")
            vas.Material = "Concreto f'c=21 MPa + Refuerzo A706 No.5"
            vas.Tipo     = "Viga de Amarre Secundaria 300×400 mm – L=5.75 m"
            grupos["Cimentacion"].append(vas)
            objs.append(vas)

    App.Console.PrintMessage(f"  ✓ Cimentación: {len(objs)} elementos\n")
    return objs


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-11  PASARELA METÁLICA DE MANTENIMIENTO
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def modelar_pasarela(doc, geo, cfg, grupos):
    """
    Pasarela metálica de mantenimiento a nivel Z_alero + 200 mm.
    Vigas: PTE 160×40×4 transversales + parales 40×40×2.5 + rejilla.
    """
    ejes_x = geo.ejes_x()
    ejes_y = geo.ejes_y()
    ys     = sorted(ejes_y.values())
    z_pas  = cfg.Z_ALERO + 200.0   # Nivel piso pasarela
    objs   = []

    # Vigas transversales de pasarela (a lo largo de X, en cada pórtico)
    for yv in ys[1:-1]:  # pórticos internos
        obj = make_box(
            doc, f"PAS_VIGA_Y{int(yv)}",
            ejes_x["B"], yv, z_pas - cfg.PTE_PUNT_H,
            200.0,   # ancho visual de la viga
            cfg.SEP_PORTICOS * 0.5,
            cfg.PTE_PUNT_H
        )
        obj.ViewObject.ShapeColor = (0.3, 0.6, 0.8)
        obj.addProperty("App::PropertyString", "Material", "BIM", "")
        obj.addProperty("App::PropertyString", "Tipo",     "BIM", "")
        obj.Material = "ASTM A500 Gr.C"
        obj.Tipo     = "Viga Pasarela PTE 160×40×4 mm"
        grupos["Pasarela"].append(obj)
        objs.append(obj)

    # Parales verticales de la pasarela
    for yv in ys[1:-1]:
        for xv in [ejes_x["B"] - 500, ejes_x["B"] + 500]:
            par = make_rect_tube(
                doc, f"PAS_PARAL_X{int(xv)}_Y{int(yv)}",
                App.Vector(xv, yv, z_pas),
                App.Vector(xv, yv, z_pas + 1200.0),  # h=1200 barandal
                cfg.PTE_CEL_H, cfg.PTE_CEL_B, cfg.PTE_CEL_T
            )
            if par:
                par.ViewObject.ShapeColor = (0.3, 0.6, 0.8)
                par.addProperty("App::PropertyString", "Material", "BIM", "")
                par.addProperty("App::PropertyString", "Tipo",     "BIM", "")
                par.Material = "ASTM A500 Gr.C"
                par.Tipo     = "Paral Pasarela 40×40×2.5 mm – malla eslabonada"
                grupos["Pasarela"].append(par)
                objs.append(par)

    App.Console.PrintMessage(f"  ✓ Pasarela metálica: {len(objs)} elementos\n")
    return objs


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-12  BOM – TABLA DE MATERIALES COMPLETA (LOD 400)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

BOM_MASTER = [
    # (Elemento, Material-Norma, Sección/Dim, Config/Cant_ref, Notas_técnicas)
    ("Columna Central (Fuste)",
     "PTE – ASTM A500 Gr.C  Fy=315 MPa",
     "Doble 200×100×5 mm → 200×200 tabique",
     "1 ud/pórtico × 5 pórticos = 5 ud. L=7.75 m",
     "Flare-Bevel continuo AWS D1.1 | E_diseño=4.65 mm | KL/r≤200"),

    ("Columnas Perimetrales",
     "PTE – ASTM A500 Gr.C  Fy=315 MPa",
     "Doble 200×100×5 mm → 200×200 tabique",
     "2 ud/pórtico × 5 pórticos = 10 ud. L=5.00 m",
     "Plomada L/500 = ±10 mm | Placa base 400×400×25 mm"),

    ("Cuerda Superior Cercha",
     "PTE – ASTM A500 Gr.C  Fy=315 MPa",
     "80×40×3 mm (dim. mayor vertical)",
     "4 tramos × 5 pórticos = 20 tramos L≈11.5 m",
     "Flexocompresión | Lb=1500 mm entre correas | tol. ±2 mm"),

    ("Cuerda Inferior Cercha",
     "PTE – ASTM A500 Gr.C  Fy=315 MPa",
     "80×40×3 mm (dim. mayor vertical)",
     "4 tramos × 5 pórticos = 20 tramos L≈11.5 m",
     "Tracción pura | CJP + UT 100% | Shear Lag U verificado"),

    ("Diagonales y Montantes Celosía",
     "PTE – ASTM A500 Gr.C  Fy=315 MPa",
     "40×40×2.5 mm cuadrado",
     "~8 diag + 7 mont/cercha × 10 cerchas = ~150 ud.",
     "Boca de pescado CNC | ejes convergentes en nudo | L/r≤300"),

    ("Puntal / Viga de Amarre Long.",
     "PTE – ASTM A500 Gr.C  Fy=315 MPa",
     "160×40×4 mm (dim. mayor vertical)",
     "3 ejes × 4 vanos × 2 niveles Z = 24 ud. L=5.75 m",
     "2% fuerza compresión cuerda | conexión exacta en nudo"),

    ("Correas de Cubierta",
     "Acero Galvanizado Conformado en Frío",
     "Perfil C o Z 200 mm h",
     "Sep. 1500 mm | ~30 correas | L=23 m c/u",
     "Reducen masa sísmica | clip perno al cordón superior"),

    ("Arriostramiento Cruz San Andrés",
     "Varilla Lisa/Roscada  ASTM A36  Fy=250 MPa",
     "⌀ 25.4 mm (1\")",
     "Cubierta: 4 crujías × 2 diag; Fachada: 4 planos",
     "Solo tracción | tensor mecánico (turnbuckle) pre-tensado"),

    ("Platinas de Conexión / Gussets",
     "Acero Laminado – ASTM A572 Gr.50  Fy=345 MPa",
     "t = 9.5 mm a 16 mm (3/8\" a 5/8\")",
     "Variables por nodo | biselar sin entalladuras | r≥10 mm",
     "Block Shear verificado | φ=0.75 | Anv+Ant calculados"),

    ("Tornillería Estructural A325M",
     "Alta Resistencia – ASTM A325M  Fu=825 MPa",
     "⌀ 3/4\" o 7/8\" c/tuerca + arandela F436",
     "4 a 8 pernos/nudo de cercha principal",
     "Deslizamiento Crítico | Turn-of-Nut | sup. SSPC-SP6"),

    ("Placa Base Columna Central",
     "Acero – ASTM A572 Gr.50 o A36",
     "400×400×25 mm mín.",
     "15 ud. (5 centr. + 10 peri.)",
     "φc=0.65 | aplastamiento 0.85f'cA1 | agujeros holgados"),

    ("Pernos de Anclaje",
     "ASTM F1554 Grado 55  Fy=380 MPa",
     "⌀ 1\" (25.4 mm) L_emb=600 mm",
     "4 a 6 ud./placa base | 15 placas = ~75 pernos",
     "Pullout + Breakout verificados | Falla dúctil acero"),

    ("Pedestal de Concreto",
     "Concreto Premezclado f'c=21 MPa (3000 psi)",
     "500×500×500 mm",
     "15 ud. (uno por columna)",
     "Recubrimiento 75 mm | estribos confinamiento | dowels A706"),

    ("Zapata Perimetral",
     "Concreto f'c=21 MPa + A706 Fy=420 MPa",
     "1800×1800×400 mm",
     "10 ud. (Ejes A y C)",
     "Punzonamiento verificado | parrilla bidirecional | Df=1.2 m"),

    ("Zapata Central",
     "Concreto f'c=21 MPa + A706 Fy=420 MPa",
     "2500×2500×500 mm",
     "5 ud. (Eje B) – masa anti-uplift 180 kN",
     "Φ 500×500 pedestal | bloque masa vs. succión aerodinámica"),

    ("Viga de Amarre Primaria",
     "Concreto f'c=21 MPa + A706 No.5 cont.",
     "300×600 mm  L=11.5 m",
     "2 tramos/pórtico × 5 pórticos = 10 ud.",
     "DES NSR-10 | peralte ≥ L/20=575 mm | estribo No.3@150"),

    ("Viga de Amarre Secundaria",
     "Concreto f'c=21 MPa + A706 No.5 cont.",
     "300×400 mm  L=5.75 m",
     "3 ejes × 4 vanos = 12 ud.",
     "peralte ≥ L/20=287 mm | estribo No.3@150 | continuo"),

    ("Acero de Refuerzo Barras Longitudinales",
     "ASTM A706 / NTC 2289  Fy=420 MPa",
     "No. 5 (⌀ 15.9 mm) – Longitudinal",
     "3 inf + 3 sup /viga amarre | dowels pedestal",
     "Gancho 90° en zapata | desarrollo Ld verificado"),

    ("Acero de Refuerzo Estribos",
     "ASTM A706 / NTC 2289  Fy=420 MPa",
     "No. 3 (⌀ 9.5 mm) – Estribo cerrado",
     "Sep. 150 mm | toda longitud vigas de amarre",
     "Confinamiento DES | ganchos a 135° alternados"),

    ("Sistema Anticorrosivo",
     "Recubrimiento Industrial Epóxico + PU",
     "Primer Zn epóxico 3.0 mils DFT + PU alifático 2.0 mils",
     "100% perfiles metálicos",
     "SSPC-SP6 | sin pintura en contacto DC ni 50 mm field weld"),

    ("Pasarela – Viga soporte",
     "PTE – ASTM A500 Gr.C  Fy=315 MPa",
     "160×40×4 mm",
     "Pórticos int. – conexión exacta en nudo",
     "Carga pasarela: 2.5 kPa uso industrial | solo en nudos"),

    ("Pasarela – Superficie Tramex",
     "Rejilla Electrosoldada Galvanizada",
     "30×30 mm barra soporte + flat bar",
     "Toda el área de pasarela",
     "Drenante | anti-acumulación polvo | aporte diafragma"),
]


def generar_bom_texto(cfg):
    """Genera la BOM completa como texto estructurado."""
    lineas = []
    lineas.append("=" * 110)
    lineas.append(f"  TABLA MAESTRA DE MATERIALES Y DESPIECE – BOM LOD 400")
    lineas.append(f"  {cfg.NOMBRE_PROYECTO}")
    lineas.append(f"  Autor: {cfg.AUTOR}  |  Versión: {cfg.VERSION_MACRO}  |  Norma: {cfg.NORMA_PRINCIPAL}")
    lineas.append(f"  ADVERTENCIA: {cfg.ADVERTENCIA}")
    lineas.append("=" * 110)
    lineas.append(
        f"{'#':>3}  {'ELEMENTO':<38}  {'MATERIAL / NORMA':<38}  {'SECCIÓN':<26}  {'CANTIDAD/CONFIG':<32}  NOTAS TÉCNICAS"
    )
    lineas.append("-" * 190)

    for i, (elem, mat, sec, cant, notas) in enumerate(BOM_MASTER, 1):
        lineas.append(
            f"{i:>3}  {elem:<38}  {mat:<38}  {sec:<26}  {cant:<32}  {notas}"
        )

    lineas.append("=" * 110)
    lineas.append(f"  Total items BOM: {len(BOM_MASTER)}")
    lineas.append("=" * 110)
    return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-13  TORNILLERÍA ESTRUCTURAL (DESPIECE DETALLADO)
# ██████████████████████████████████────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────

class TornilleriaEstructural:
    """
    Despiece completo de tornillería por nodo y tipo de unión.
    NSR-10 F.2.10 + AISC 360 Capítulo J.
    """

    PERNOS = [
        # (Descripcion, Norma, Diametro_pulg, Diametro_mm, Fu_ksi, Fu_MPa,
        #  Tb_min_kN, Tipo_conexion, Ubicacion, Cant_ref, Notas)
        (
            "Perno AR A325M – Nodo Cercha/Columna Central",
            "ASTM A325M / NTC 4029",
            "3/4\"", 19.05, 120, 825,
            142.3,
            "Deslizamiento Crítico – Clase A (μ≥0.35) o Clase B (μ≥0.50)",
            "Nodos maestros Eje B (valle/cumbrera shed)",
            "4 a 8 ud. / nodo | ~40 ud. total ejes B",
            "Turn-of-Nut o DTI | agujero estándar d+2 mm | aplastamiento φ=0.75"
        ),
        (
            "Perno AR A325M – Uniones Campo Cerchas Perimetrales",
            "ASTM A325M / NTC 4029",
            "7/8\"", 22.22, 120, 825,
            192.0,
            "Deslizamiento Crítico – Clase B (μ≥0.50 – sup. metal blanco)",
            "Nodos de unión cercha a columna perimetral",
            "4 ud./nodo | ~60 ud. total ejes A y C",
            "Superficie SSPC-SP6 | prohibido aplastamiento simple | torque calibrado"
        ),
        (
            "Perno HR A490M – Empalme Cuerda Inferior (Tracción extrema)",
            "ASTM A490M",
            "7/8\"", 22.22, 150, 1035,
            257.0,
            "Deslizamiento Crítico – Pretensión máxima",
            "Empalmes del cordón inferior a tracción CJP + UT",
            "6 ud./empalme | según plano de taller",
            "Estado límite tracción en área neta | U shear lag verificado"
        ),
        (
            "Tornillo Autoperforante con Neopreno – Correas/Teja",
            "ASTM C1513 / DIN 7504",
            "No. 14", 6.30, None, None,
            None,
            "Aplastamiento – Solo cortante por fijación teja",
            "Unión teja termoacústica a correas galvanizadas",
            "~4 por correa/vano | 1000+ ud. estimados",
            "Arandela EPDM vulcanizado | impermeabilidad garantizada"
        ),
        (
            "Perno Anclaje F1554 Gr.55 – Placa Base Columna",
            "ASTM F1554 Grado 55",
            "1\"", 25.40, 75, 520,
            None,
            "Pullout + Breakout – Anclaje a concreto (NSR-10 Apéndice C-D)",
            "Placa base: 4 pernos/columna preembebidos en pedestal",
            "4 a 6 ud./col × 15 col = ~75 ud. total",
            "L_emb=600 mm | tuerca inferior forjada | agujero holgado + arandela soldada"
        ),
        (
            "Tensor Mecánico (Turnbuckle) – Arriostramientos",
            "ASTM A36 / DIN 1478",
            "1\"", 25.40, None, None,
            None,
            "Pretensión calibrada – varilla arriostramiento",
            "Cruces de San Andrés cubierta y fachadas",
            "1 ud./diagonal × ~16 diagonales = ~16 ud.",
            "Pre-tensión en obra hasta eliminar slack | inspecc. visual tensión"
        ),
    ]

    @classmethod
    def generar_despiece_texto(cls):
        lineas = []
        lineas.append("=" * 120)
        lineas.append("  DESPIECE DE TORNILLERÍA ESTRUCTURAL – LOD 400")
        lineas.append("  Norma: NSR-10 F.2.10 + AISC 360 Cap. J + NTC 4029")
        lineas.append("=" * 120)
        fmt = (f"{'#':>2}  {'DESCRIPCIÓN':<45}  {'NORMA':<20}  "
               f"{'Ø':<5}  {'Fu(MPa)':>8}  {'Tb(kN)':>7}  "
               f"{'TIPO_CONEXIÓN':<30}  {'CANT/CONFIG':<30}  NOTAS")
        lineas.append(fmt)
        lineas.append("-" * 200)
        for i, p in enumerate(cls.PERNOS, 1):
            desc, norma, d_p, d_mm, fu_ksi, fu_mpa, tb, tipo, ubi, cant, notas = p
            fu_str = f"{fu_mpa}" if fu_mpa else "N/A"
            tb_str = f"{tb:.1f}" if tb else "N/A"
            lineas.append(
                f"{i:>2}  {desc:<45}  {norma:<20}  "
                f"{d_p:<5}  {fu_str:>8}  {tb_str:>7}  "
                f"{tipo:<30}  {cant:<30}  {notas}"
            )
        lineas.append("=" * 120)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-14  GRUPOS BIM Y METADATOS IFC
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

GRUPOS_BIM = [
    "Columnas_Centrales",
    "Columnas_Perimetrales",
    "Cerchas_Cuerdas",
    "Cerchas_Celosia",
    "Puntales_Longitudinales",
    "Correas_Cubierta",
    "Arriostramientos",
    "Placas_Base",
    "Pernos_Anclaje",
    "Cimentacion",
    "Pasarela",
    "Materiales",
]


def crear_grupos(doc):
    """Crea la estructura de grupos BIM en el documento FreeCAD."""
    grupos = {}
    for g in GRUPOS_BIM:
        obj = doc.addObject("App::DocumentObjectGroup", g)
        obj.Label = g.replace("_", " ")
        grupos[g] = []
    return grupos


def asignar_grupos(doc, grupos):
    """Agrega los objetos a sus grupos correspondientes en el documento."""
    for nombre_grp, lista in grupos.items():
        if nombre_grp == "Materiales":
            continue
        grp = doc.getObject(nombre_grp)
        if grp is None:
            continue
        for obj in lista:
            if obj is not None:
                try:
                    grp.addObject(obj)
                except Exception:
                    pass


def agregar_metadatos_proyecto(doc, cfg):
    """Agrega metadatos del proyecto como hoja de cálculo FreeCAD."""
    try:
        sheet = doc.addObject("Spreadsheet::Sheet", "MetadatosProyecto")
        sheet.Label = "Metadatos del Proyecto"
        datos = [
            ("A1", "METADATOS DEL PROYECTO"),
            ("A2", "Nombre del Proyecto"),   ("B2", cfg.NOMBRE_PROYECTO),
            ("A3", "Versión Macro"),          ("B3", cfg.VERSION_MACRO),
            ("A4", "Autor"),                  ("B4", cfg.AUTOR),
            ("A5", "Fecha"),                  ("B5", cfg.FECHA),
            ("A6", "Norma"),                  ("B6", cfg.NORMA_PRINCIPAL),
            ("A7", "ADVERTENCIA"),            ("B7", cfg.ADVERTENCIA),
            ("A9", "PARÁMETROS GEOMÉTRICOS"),
            ("A10", "Luz Total X (m)"),        ("B10", cfg.LUZ_TOTAL_X / 1000),
            ("A11", "Luz Total Y (m)"),        ("B11", cfg.LUZ_TOTAL_Y / 1000),
            ("A12", "Semiluz (m)"),            ("B12", cfg.SEMILUZ / 1000),
            ("A13", "Sep. Pórticos (m)"),      ("B13", cfg.SEP_PORTICOS / 1000),
            ("A14", "N° Pórticos"),            ("B14", cfg.N_PORTICOS),
            ("A15", "Z Alero (m)"),            ("B15", cfg.Z_ALERO / 1000),
            ("A16", "Z Valle Shed (m)"),       ("B16", cfg.Z_VALLE_SHED / 1000),
            ("A17", "Z Cumbrera (m)"),         ("B17", cfg.Z_CUMBRERA / 1000),
            ("A18", "Pendiente Cubierta (%)"), ("B18", cfg.PENDIENTE_PCT),
            ("A20", "PROPIEDADES MECÁNICAS"),
            ("A21", "E Acero (MPa)"),          ("B21", cfg.E_ACERO),
            ("A22", "Fy A500 Gr.C (MPa)"),     ("B22", cfg.FY_A500C),
            ("A23", "Fu A500 Gr.C (MPa)"),     ("B23", cfg.FU_A500C),
            ("A24", "Fy A572 Gr.50 (MPa)"),    ("B24", cfg.FY_A572_50),
            ("A25", "Fu A572 Gr.50 (MPa)"),    ("B25", cfg.FU_A572_50),
            ("A26", "f'c Concreto (MPa)"),     ("B26", cfg.FC_CONCRETO),
        ]
        for celda, valor in datos:
            sheet.set(celda, str(valor))
        sheet.recompute()
        return sheet
    except Exception as e:
        App.Console.PrintWarning(f"  ⚠ Metadatos: {e}\n")
        return None


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-15  ANÁLISIS FEM – MALLA, MATERIALES, CONDICIONES DE CONTORNO
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class CalculoEstructural:
    """
    Parámetros de cálculo estructural y verificaciones LRFD NSR-10.
    Se usan para el análisis FEM y para los informes.
    """
    def __init__(self, cfg: ProyectoConfig):
        self.cfg = cfg

    # ── Sección PTE Doble compuesta ──────────────────────────────────────────
    def propiedades_seccion_col_doble(self):
        """
        Propiedades de la sección PTE Doble 200×100×5 mm (compuesta 200×200 tabique).
        Método analítico exacto con t_diseño = 0.93 × t_nom.
        """
        t  = self.cfg.PTE_COL_T_DISENO
        h  = self.cfg.PTE_COL_H
        b  = self.cfg.PTE_COL_B
        # Área un perfil (rectangular hueco)
        A1 = h * b - (h - 2 * t) * (b - 2 * t)
        Ag = 2 * A1   # Sección compuesta

        # Inercia eje X (flexión en plano → dimensión 200 mm)
        Ix1 = (b * h**3 - (b - 2*t) * (h - 2*t)**3) / 12
        Ix  = 2 * Ix1

        # Inercia eje Y (flexión perpendicular al tabique)
        Iy1 = (h * b**3 - (h - 2*t) * (b - 2*t)**3) / 12
        d   = b / 2   # distancia centroide individual al global
        Iy  = 2 * (Iy1 + A1 * d**2)

        # Radios de giro
        rx = math.sqrt(Ix / Ag)
        ry = math.sqrt(Iy / Ag)

        return {
            "Ag_mm2"  : round(Ag, 1),
            "Ix_mm4"  : round(Ix, 0),
            "Iy_mm4"  : round(Iy, 0),
            "rx_mm"   : round(rx, 2),
            "ry_mm"   : round(ry, 2),
            "r_min_mm": round(min(rx, ry), 2),
        }

    # ── Verificación compacidad b/t ──────────────────────────────────────────
    def verificacion_compacidad(self):
        t  = self.cfg.PTE_COL_T_DISENO
        b  = self.cfg.PTE_COL_B
        E  = self.cfg.E_ACERO
        Fy = self.cfg.FY_A500C
        # Ancho plano efectivo (cara libre de 100 mm)
        b_plano = b - 3 * t
        bt_ratio = b_plano / t
        lambda_r = 1.40 * math.sqrt(E / Fy)
        compacta = bt_ratio <= lambda_r
        return {
            "b_plano_mm": round(b_plano, 2),
            "b/t"       : round(bt_ratio, 2),
            "lambda_r"  : round(lambda_r, 2),
            "compacta"  : compacta,
            "Q_factor"  : 1.0 if compacta else "< 1.0 (calcular Qa)",
        }

    # ── Pandeo por compresión (Euler + Inelástico) ────────────────────────────
    def verificacion_pandeo(self, KL_mm, seccion=None):
        """
        Verifica pandeo flexional para una longitud efectiva KL.
        Retorna Fcr y φPn.
        """
        if seccion is None:
            seccion = self.propiedades_seccion_col_doble()

        Ag = seccion["Ag_mm2"]
        r  = seccion["r_min_mm"]
        E  = self.cfg.E_ACERO
        Fy = self.cfg.FY_A500C
        phi_c = 0.90

        KL_r = KL_mm / r
        Fe   = (math.pi**2 * E) / (KL_r**2)
        lim  = 4.71 * math.sqrt(E / Fy)

        if KL_r <= lim:
            # Pandeo inelástico
            Fcr = (0.658 ** (Fy / Fe)) * Fy
        else:
            # Pandeo elástico
            Fcr = 0.877 * Fe

        Pn    = Fcr * Ag
        phi_Pn = phi_c * Pn

        return {
            "KL_r"      : round(KL_r, 2),
            "Fe_MPa"    : round(Fe, 1),
            "Fcr_MPa"   : round(Fcr, 1),
            "Pn_kN"     : round(Pn / 1000, 1),
            "phi_Pn_kN" : round(phi_Pn / 1000, 1),
            "limite_KLr": round(lim, 2),
            "tipo_pandeo": "Inelástico" if KL_r <= lim else "Elástico",
        }

    # ── Deflexión máxima cercha (L/240) ──────────────────────────────────────
    def deflexion_maxima_admisible(self, L_mm=None):
        if L_mm is None:
            L_mm = self.cfg.SEMILUZ
        return {
            "L_mm"      : L_mm,
            "delta_adm" : round(L_mm / 240, 1),
            "criterio"  : "L/240 – NSR-10 F.2.12 (sin cielo raso frágil)",
        }

    # ── Cortante rasante (cuerda inferior tracción) ───────────────────────────
    def resistencia_traccion(self, seccion=None):
        if seccion is None:
            seccion = self.propiedades_seccion_col_doble()
        Ag = seccion["Ag_mm2"]
        Fy = self.cfg.FY_A500C
        Fu = self.cfg.FU_A500C
        # Fluencia en bruta
        Rn_fluencia = 0.90 * Fy * Ag / 1000  # kN
        # Fractura en neta efectiva (U=0.85 aproximado para PTE)
        Ae = 0.85 * Ag
        Rn_fractura = 0.75 * Fu * Ae / 1000  # kN
        return {
            "phi_Pn_fluencia_kN": round(Rn_fluencia, 1),
            "phi_Pn_fractura_kN": round(Rn_fractura, 1),
            "phi_Pn_min_kN"     : round(min(Rn_fluencia, Rn_fractura), 1),
            "governa"           : "Fluencia" if Rn_fluencia < Rn_fractura else "Fractura",
        }

    # ── Block Shear (NSR-10 F.2.10.4.3) ─────────────────────────────────────
    def block_shear(self, Anv_mm2, Agv_mm2, Ant_mm2, Ubs=1.0):
        Fy = self.cfg.FY_A572_50
        Fu = self.cfg.FU_A572_50
        phi = 0.75
        # Rotura cortante + tensión
        Rn1 = 0.6 * Fu * Anv_mm2 + Ubs * Fu * Ant_mm2
        # Límite: fluencia cortante + tensión rotura
        Rn2 = 0.6 * Fy * Agv_mm2 + Ubs * Fu * Ant_mm2
        Rn  = min(Rn1, Rn2)
        return {
            "phi_Rn_kN"   : round(phi * Rn / 1000, 1),
            "Rn1_kN"      : round(Rn1 / 1000, 1),
            "Rn2_kN"      : round(Rn2 / 1000, 1),
            "governa"      : "Rotura" if Rn1 < Rn2 else "Fluencia cortante",
        }

    # ── Placa Base (aplastamiento concreto) ──────────────────────────────────
    def placa_base(self):
        A1   = self.cfg.PLACA_BASE_L * self.cfg.PLACA_BASE_B  # mm²
        fc   = self.cfg.FC_CONCRETO
        phi  = 0.65
        Pp_kN = phi * 0.85 * fc * A1 / 1000
        return {
            "A1_mm2"  : A1,
            "phi_Pp_kN": round(Pp_kN, 1),
            "nota"    : "Aplastamiento pleno (placa cubre área pedestal)",
        }

    # ── Índice de estabilidad P-Delta ─────────────────────────────────────────
    def indice_estabilidad(self, Pu_kN, Deltau_mm, Vu_kN, hs_mm):
        """Q_i = P_u × Δ_u / (V_u × h_s) – NSR-10 A.3"""
        Qi = (Pu_kN * Deltau_mm) / (Vu_kN * hs_mm)
        return {
            "Qi"     : round(Qi, 4),
            "limite" : 0.30,
            "OK"     : Qi <= 0.30,
            "factor" : round(1 / (1 - Qi), 3) if Qi < 1.0 else "INESTABLE",
        }

    # ── Resumen de resultados ─────────────────────────────────────────────────
    def generar_reporte_texto(self):
        sec    = self.propiedades_seccion_col_doble()
        comp   = self.verificacion_compacidad()
        pandeo_peri = self.verificacion_pandeo(1.0 * self.cfg.ALTURA_COL_PERI)
        pandeo_cent = self.verificacion_pandeo(1.0 * self.cfg.ALTURA_COL_CENT)
        trac   = self.resistencia_traccion(sec)
        def_a  = self.deflexion_maxima_admisible()
        pb     = self.placa_base()

        lineas = []
        lineas.append("=" * 90)
        lineas.append("  REPORTE DE CÁLCULO ESTRUCTURAL – BODEGA SHED 23×23 m")
        lineas.append(f"  Autor: {self.cfg.AUTOR}  |  Versión Macro: {self.cfg.VERSION_MACRO}")
        lineas.append(f"  {self.cfg.ADVERTENCIA}")
        lineas.append("=" * 90)

        lineas.append("\n── SECCIÓN PTE DOBLE COMPUESTA 200×100×5 mm ──")
        for k, v in sec.items():
            lineas.append(f"   {k:<15} = {v}")

        lineas.append("\n── VERIFICACIÓN COMPACIDAD b/t (NSR-10 Tabla F.2.2.4-1a) ──")
        for k, v in comp.items():
            lineas.append(f"   {k:<15} = {v}")

        lineas.append("\n── PANDEO COMPRESIÓN – Columna Perimetral KL=5000 mm ──")
        for k, v in pandeo_peri.items():
            lineas.append(f"   {k:<15} = {v}")

        lineas.append("\n── PANDEO COMPRESIÓN – Columna Central KL=7750 mm ──")
        for k, v in pandeo_cent.items():
            lineas.append(f"   {k:<15} = {v}")

        lineas.append("\n── RESISTENCIA A TRACCIÓN – Cuerda Inferior Cercha ──")
        for k, v in trac.items():
            lineas.append(f"   {k:<25} = {v}")

        lineas.append("\n── DEFLEXIÓN ADMISIBLE CERCHA L=11500 mm ──")
        for k, v in def_a.items():
            lineas.append(f"   {k:<15} = {v}")

        lineas.append("\n── PLACA BASE COLUMNA – APLASTAMIENTO CONCRETO ──")
        for k, v in pb.items():
            lineas.append(f"   {k:<15} = {v}")

        # Block shear ejemplo
        lineas.append("\n── BLOCK SHEAR EJEMPLO (Gusset A572 Gr.50) ──")
        bs = self.block_shear(2000, 2500, 800, 1.0)
        for k, v in bs.items():
            lineas.append(f"   {k:<15} = {v}")

        lineas.append("\n── ESTADO LÍMITE DE SERVICIO NSR-10 F.2.12 ──")
        lineas.append("   δ_max_cercha ≤ L/240 = 11500/240 = 47.9 mm bajo (D+Lr)")
        lineas.append("   Deriva horizontal ≤ h/400 bajo (D+W) de servicio")

        lineas.append("\n── VERIFICACIÓN EFECTOS SEGUNDO ORDEN (P-Δ) ──")
        # Ejemplo: Pu=500 kN, Δu=15 mm, Vu=200 kN, hs=5000 mm
        pdelta = self.indice_estabilidad(500, 15, 200, 5000)
        for k, v in pdelta.items():
            lineas.append(f"   {k:<15} = {v}")

        lineas.append("\n── SOLDADURAS AWS D1.1 (Referencia) ──")
        lineas.append("   Columna doble: Flare-Bevel continuo E70XX | UT 100% en CJP tracción")
        lineas.append("   Gussets a tubo: filete perimetral continuo t_min=3 mm (t_pared=5 mm)")
        lineas.append("   MT 25% CJP pórticos | MT 100% zona k y SDC")

        lineas.append("\n── ANTICORROSIÓN ──")
        lineas.append("   SSPC-SP6 | Primer Zn-epoxi 3.0 mils DFT + PU alifático 2.0 mils")
        lineas.append("   Sin pintura en contacto deslizamiento crítico ni 50 mm de field weld")

        lineas.append("=" * 90)
        return "\n".join(lineas)


def configurar_fem(doc, cfg, grupos):
    """
    Configura el análisis FEM en FreeCAD para la estructura.
    Genera un análisis lineal estático con materiales, restricciones y cargas.
    """
    if not FEM_AVAILABLE:
        App.Console.PrintWarning("  ⚠ FEM no disponible – saltando configuración FEM.\n")
        return None

    App.Console.PrintMessage("  → Configurando análisis FEM...\n")

    # Crear contenedor de análisis
    analysis = ObjectsFem.makeAnalysis(doc, "AnalisisBIM_FEM")

    # ── Material acero ────────────────────────────────────────────────────────
    mat_acero = ObjectsFem.makeMaterialSolid(doc, "Material_Acero_A500C")
    mat_acero.Material = {
        "Name"         : "Acero_A500C",
        "YoungsModulus": f"{cfg.E_ACERO} MPa",
        "PoissonRatio" : str(cfg.NU_ACERO),
        "Density"      : f"{cfg.DENS_ACERO} kg/m^3",
        "YieldStrength": f"{cfg.FY_A500C} MPa",
    }
    analysis.addObject(mat_acero)

    # ── Material concreto ─────────────────────────────────────────────────────
    E_concreto = 4700 * math.sqrt(cfg.FC_CONCRETO)  # MPa
    mat_conc   = ObjectsFem.makeMaterialSolid(doc, "Material_Concreto_21MPa")
    mat_conc.Material = {
        "Name"         : "Concreto_f'c=21MPa",
        "YoungsModulus": f"{round(E_concreto, 0)} MPa",
        "PoissonRatio" : "0.2",
        "Density"      : f"{cfg.DENS_CONCRETO} kg/m^3",
    }
    analysis.addObject(mat_conc)

    # ── Condiciones de contorno (empotramientos en bases) ─────────────────────
    # Se crea una restricción de desplazamiento fija en Z=0
    fixed = ObjectsFem.makeConstraintFixed(doc, "Empotramiento_Base")
    fixed.References = []  # Se asignarán manualmente en la GUI
    analysis.addObject(fixed)

    # ── Carga gravedad (peso propio) ──────────────────────────────────────────
    gravity = ObjectsFem.makeConstraintSelfWeight(doc, "PesoPropio_Gravedad")
    gravity.Gravity_x = 0.0
    gravity.Gravity_y = 0.0
    gravity.Gravity_z = -9810.0  # mm/s² → g en mm/s²
    analysis.addObject(gravity)

    # ── Presión de viento (simplificada sobre plano inclinado) ────────────────
    # q_h = 0.613 × Kz × Kzt × Kd × V² [N/m²]
    # Parámetros típicos zona colombiana: V=120 km/h, Kz=0.85, Kzt=1.0, Kd=0.85
    V_ms  = 120 / 3.6         # m/s
    Kz    = 0.85
    Kzt   = 1.0
    Kd    = 0.85
    q_h   = 0.613 * Kz * Kzt * Kd * V_ms**2   # Pa = N/m²
    GCp   = 0.55               # Presión interna – Edificio Parcialmente Cerrado
    P_dis = q_h * (1 + GCp)   # N/m² presión de diseño

    # Convertir a N/mm² (MPa)
    P_dis_MPa = P_dis / 1e6

    presion_viento = ObjectsFem.makeConstraintPressure(doc, "Carga_Viento_Cubierta")
    presion_viento.Pressure  = P_dis_MPa
    presion_viento.Reversed  = False
    presion_viento.References = []   # Asignar caras en GUI
    analysis.addObject(presion_viento)

    App.Console.PrintMessage(
        f"  ✓ FEM configurado | q_h={q_h:.1f} Pa | P_diseño={P_dis:.1f} Pa | "
        f"GCpi=±{GCp}\n"
    )
    return analysis


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-16  CARGAS FEM (PESO PROPIO, SOBRECARGA, VIENTO, SISMO)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class CargarEstructurales:
    """
    Combinaciones de carga LRFD – NSR-10 Capítulo B.2.4.
    """
    def __init__(self, cfg: ProyectoConfig):
        self.cfg = cfg

    def combinaciones_lrfd(self):
        """Combinaciones de carga mayoradas LRFD NSR-10."""
        D  = 1.0   # Factor carga muerta nominal
        L  = 1.0   # Factor carga viva nominal
        Lr = 1.0   # Factor carga viva cubierta
        W  = 1.0   # Factor viento nominal
        E  = 1.0   # Factor sismo nominal
        S  = 1.0   # Factor nieve (no aplica Colombia – S=0)

        combinaciones = {
            "CO-1 (1.4D)"        : f"1.4×{D}D",
            "CO-2 (1.2D+1.6L)"   : f"1.2×{D}D + 1.6×{L}L",
            "CO-3 (1.2D+1.6Lr)"  : f"1.2×{D}D + 1.6×{Lr}Lr + max(L, 0.8W)",
            "CO-4 (1.2D+1.6W)"   : f"1.2×{D}D + 1.6×{W}W + L + 0.5×{Lr}Lr",
            "CO-5 (0.9D+1.6W)"   : f"0.9×{D}D + 1.6×{W}W (succión – uplift)",
            "CO-6 (1.2D+E)"      : f"1.2×{D}D + {E}E + L (sismo)",
            "CO-7 (0.9D+E)"      : f"0.9×{D}D + {E}E (sismo + levantamiento)",
        }
        return combinaciones

    def espectro_sismico(self, Aa=0.25, Av=0.25, Fa=1.2, Fv=1.7, R=5.0):
        """
        Espectro de diseño NSR-10 Título A.
        Parámetros por defecto: zona sísmica moderada colombiana.
        """
        Sa_meseta = Av * Fv * 2.5 / R   # Aceleración espectral en meseta
        T_a = 0.10 * Fa * Av / (Av * Fv * 2.5)
        T_s = Av * Fv / (Aa * Fa * 2.5)
        return {
            "Aa"        : Aa,
            "Av"        : Av,
            "Fa"        : Fa,
            "Fv"        : Fv,
            "R"         : R,
            "Sa_meseta" : round(Sa_meseta, 4),
            "Ta_s"      : round(T_a, 3),
            "Ts_s"      : round(T_s, 3),
            "nota"      : "Verificar parámetros locales con estudio de microzonificación",
        }

    def carga_viento_panel(self, V_kmh=120.0):
        """Presión dinámica del viento NSR-10 Título B.6."""
        V_ms = V_kmh / 3.6
        Kz   = 0.85
        Kzt  = 1.0
        Kd   = 0.85
        q_h  = 0.613 * Kz * Kzt * Kd * V_ms**2  # Pa
        GCpi_pos =  0.55
        GCpi_neg = -0.55
        GCp_barlovento = -1.3   # Zona 3 cumbrera – succión extrema (Fig.B.6.5-12)
        return {
            "V_kmh"             : V_kmh,
            "q_h_Pa"            : round(q_h, 1),
            "GCpi_positivo"     : GCpi_pos,
            "GCpi_negativo"     : GCpi_neg,
            "GCp_barlovento"    : GCp_barlovento,
            "P_dis_succion_Pa"  : round(q_h * (abs(GCp_barlovento) + abs(GCpi_pos)), 1),
            "clasificacion"     : "Edificio Parcialmente Cerrado (claristorio)",
        }

    def generar_reporte_cargas(self):
        lineas = []
        lineas.append("=" * 80)
        lineas.append("  ESTADOS DE CARGA Y COMBINACIONES LRFD")
        lineas.append("  NSR-10 Capítulo B.2.4 + Título A (Sismo) + Título B.6 (Viento)")
        lineas.append("=" * 80)

        lineas.append("\n── COMBINACIONES LRFD ──")
        for comb, expr in self.combinaciones_lrfd().items():
            lineas.append(f"   {comb:<25} : {expr}")

        lineas.append("\n── ESPECTRO SÍSMICO NSR-10 ──")
        esp = self.espectro_sismico()
        for k, v in esp.items():
            lineas.append(f"   {k:<15} = {v}")

        lineas.append("\n── CARGA DE VIENTO V=120 km/h ──")
        viento = self.carga_viento_panel()
        for k, v in viento.items():
            lineas.append(f"   {k:<25} = {v}")

        lineas.append("\n── CARGA VIVA CUBIERTA ──")
        lineas.append("   Lr = 0.97 kPa (cubierta accesible solo mantenimiento – NSR-10 B.4)")
        lineas.append("   L  = 5.0  kPa (bodegaje industrial – cargas apiladas)")

        lineas.append("\n── DEFLEXIÓN LÍMITE ──")
        lineas.append("   δ_v ≤ L/240 = 11500/240 = 47.9 mm (cercha sin cielo raso frágil)")
        lineas.append("   δ_h ≤ h/400 = 5000/400  = 12.5 mm (columna perimetral – servicio)")

        lineas.append("=" * 80)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-17  EJECUTAR SOLVER FEM Y POST-PROCESO
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def ejecutar_fem(doc, analysis, cfg):
    """
    Ejecuta el solver CalculiX (ccx) si está disponible.
    """
    if not FEM_AVAILABLE or analysis is None:
        App.Console.PrintWarning("  ⚠ FEM no disponible – omitiendo ejecución del solver.\n")
        return

    try:
        # Crear directorio de trabajo FEM
        dir_trabajo = os.path.join(
            os.path.dirname(doc.FileName) if doc.FileName else os.path.expanduser("~"),
            "FEM_CalculiX"
        )
        os.makedirs(dir_trabajo, exist_ok=True)

        # Solver CalculiX
        solver = ObjectsFem.makeSolverCalculixCcxTools(doc, "SolverCalculiX")
        solver.WorkingDir = dir_trabajo
        solver.SplitInputWriter = False
        analysis.addObject(solver)

        # Malla FEM (GMSH)
        try:
            from femmesh import gmshtools
            mesh_obj = ObjectsFem.makeMeshGmsh(doc, "MallaFEM_GMSH")
            mesh_obj.CharacteristicLengthMin = 50.0   # mm
            mesh_obj.CharacteristicLengthMax = 300.0  # mm
            mesh_obj.ElementDimension = "3D"
            analysis.addObject(mesh_obj)
            App.Console.PrintMessage("  ✓ Malla GMSH configurada\n")
        except Exception as me:
            App.Console.PrintWarning(f"  ⚠ GMSH no disponible: {me}\n")

        doc.recompute()
        App.Console.PrintMessage(
            f"  ✓ Análisis FEM preparado – Directorio: {dir_trabajo}\n"
            "  → Para ejecutar: seleccione el análisis en GUI → FEM → Iniciar análisis\n"
        )

    except Exception as e:
        App.Console.PrintWarning(f"  ⚠ Error al configurar solver FEM: {e}\n")


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-18  GENERACIÓN DE PLANOS (TECHDRAW)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def generar_planos(doc, cfg):
    """
    Genera planos técnicos con TechDraw:
      P-01  Planta de cimentación y ejes
      P-02  Pórtico tipo transversal (vista frontal)
      P-03  Elevación longitudinal (vista lateral)
      P-04  Detalle nodo maestro central (Eje B)
      P-05  Detalles conexiones y soldaduras
    """
    if not TECHDRAW_AVAILABLE:
        App.Console.PrintWarning("  ⚠ TechDraw no disponible – omitiendo planos.\n")
        return []

    planos = []

    # Definición de hojas
    hojas_def = [
        ("P01_Planta_Cimentacion",
         "PLANO P-01: PLANTA DE CIMENTACIÓN Y EJES",
         (841, 594),   # A1 mm
         "PLANTA", "Z=+"),

        ("P02_Portico_Transversal",
         "PLANO P-02: PÓRTICO TIPO TRANSVERSAL – SHED",
         (841, 594),
         "FRENTE", "Y=11500"),

        ("P03_Elevacion_Longitudinal",
         "PLANO P-03: ELEVACIÓN LONGITUDINAL",
         (841, 594),
         "DERECHA", "X=0"),

        ("P04_Detalle_Nodo_Central",
         "PLANO P-04: DETALLE NODO MAESTRO CENTRAL EJE B",
         (594, 420),   # A2
         "FRENTE", "Escala 1:10"),

        ("P05_Tornilleria_Soldaduras",
         "PLANO P-05: DETALLES TORNILLERÍA Y SOLDADURAS AWS D1.1",
         (594, 420),
         "FRENTE", "Escala 1:5"),
    ]

    for (id_hoja, titulo, (ancho, alto), dir_proj, nota_escala) in hojas_def:
        try:
            hoja = doc.addObject("TechDraw::DrawPage", id_hoja)
            template_path = App.getResourceDir() + "Mod/TechDraw/Templates/A1_Landscape_ISO.svg"
            if os.path.exists(template_path):
                template = doc.addObject("TechDraw::DrawSVGTemplate", id_hoja + "_Tpl")
                template.Template = template_path
                hoja.Template = template

            # Cuadro de datos del plano
            try:
                hoja.setEditFieldContent("FC-Title",    titulo)
                hoja.setEditFieldContent("FC-SC",       cfg.AUTOR)
                hoja.setEditFieldContent("FC-Date",     cfg.FECHA)
                hoja.setEditFieldContent("FC-Sheet",    id_hoja)
                hoja.setEditFieldContent("FC-Scale",    nota_escala)
                hoja.setEditFieldContent("FC-Owner",
                    "ADVERTENCIA: BOSQUEJO – NO ES DOCUMENTO OFICIAL")
            except Exception:
                pass  # Algunos templates no tienen estos campos

            planos.append(hoja)
            App.Console.PrintMessage(f"  ✓ Plano creado: {id_hoja}\n")

        except Exception as e:
            App.Console.PrintWarning(f"  ⚠ Error al crear plano {id_hoja}: {e}\n")

    # Anotación de cajetín manual si no hay template
    App.Console.PrintMessage(
        "  → Para completar planos: Vista → TechDraw → Nueva Vista → "
        "seleccionar objeto y asignar hoja\n"
    )
    return planos


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-19  EXPORTACIÓN: IFC, STEP, PDF, TXT
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def exportar_archivos(doc, cfg, reporte_txt, bom_txt, tornilleria_txt):
    """Exporta el modelo a formatos IFC, STEP, y los reportes en TXT."""
    directorio = os.path.dirname(doc.FileName) if doc.FileName else os.path.expanduser("~")

    # ── Reporte estructural TXT ───────────────────────────────────────────────
    ruta_rpt = os.path.join(directorio, "BODEGA_SHED_Reporte_Estructural.txt")
    try:
        with open(ruta_rpt, "w", encoding="utf-8") as f:
            f.write(reporte_txt)
        App.Console.PrintMessage(f"  ✓ Reporte estructural: {ruta_rpt}\n")
    except Exception as e:
        App.Console.PrintWarning(f"  ⚠ No se pudo guardar reporte: {e}\n")

    # ── BOM TXT ───────────────────────────────────────────────────────────────
    ruta_bom = os.path.join(directorio, "BODEGA_SHED_BOM_LOD400.txt")
    try:
        with open(ruta_bom, "w", encoding="utf-8") as f:
            f.write(bom_txt)
        App.Console.PrintMessage(f"  ✓ BOM LOD 400: {ruta_bom}\n")
    except Exception as e:
        App.Console.PrintWarning(f"  ⚠ No se pudo guardar BOM: {e}\n")

    # ── Tornillería TXT ───────────────────────────────────────────────────────
    ruta_torn = os.path.join(directorio, "BODEGA_SHED_Tornilleria.txt")
    try:
        with open(ruta_torn, "w", encoding="utf-8") as f:
            f.write(tornilleria_txt)
        App.Console.PrintMessage(f"  ✓ Despiece tornillería: {ruta_torn}\n")
    except Exception as e:
        App.Console.PrintWarning(f"  ⚠ No se pudo guardar tornillería: {e}\n")

    # ── IFC ───────────────────────────────────────────────────────────────────
    ruta_ifc = os.path.join(directorio, "BODEGA_SHED_BIM_LOD400.ifc")
    try:
        import importIFC
        importIFC.export([o for o in doc.Objects if hasattr(o, "Shape")], ruta_ifc)
        App.Console.PrintMessage(f"  ✓ IFC exportado: {ruta_ifc}\n")
    except Exception as e:
        App.Console.PrintWarning(f"  ⚠ IFC no exportado: {e}\n")

    # ── STEP ──────────────────────────────────────────────────────────────────
    ruta_step = os.path.join(directorio, "BODEGA_SHED_BIM_LOD400.step")
    try:
        import Import
        Import.export([o for o in doc.Objects if hasattr(o, "Shape")], ruta_step)
        App.Console.PrintMessage(f"  ✓ STEP exportado: {ruta_step}\n")
    except Exception as e:
        App.Console.PrintWarning(f"  ⚠ STEP no exportado: {e}\n")

    return ruta_rpt, ruta_bom, ruta_torn


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  M-20  INFORME HTML DE RESULTADOS
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def generar_html(directorio, cfg, calc, cargas):
    """Genera un informe HTML completo con todos los resultados."""
    sec     = calc.propiedades_seccion_col_doble()
    comp    = calc.verificacion_compacidad()
    pandeo1 = calc.verificacion_pandeo(cfg.ALTURA_COL_PERI)
    pandeo2 = calc.verificacion_pandeo(cfg.ALTURA_COL_CENT)
    trac    = calc.resistencia_traccion(sec)
    def_a   = calc.deflexion_maxima_admisible()
    viento  = cargas.carga_viento_panel()
    sismo   = cargas.espectro_sismico()
    combis  = cargas.combinaciones_lrfd()
    bs      = calc.block_shear(2000, 2500, 800)
    pb      = calc.placa_base()

    def tabla_dict(d, titulo):
        rows = "".join(
            f"<tr><td>{k}</td><td><strong>{v}</strong></td></tr>"
            for k, v in d.items()
        )
        return f"""
        <div class='card'>
          <h3>🔩 {titulo}</h3>
          <table><thead><tr><th>Parámetro</th><th>Valor</th></tr></thead>
          <tbody>{rows}</tbody></table>
        </div>"""

    bom_rows = "".join(
        f"<tr><td>{i}</td><td>{e}</td><td>{m}</td><td>{s}</td><td>{c}</td>"
        f"<td style='font-size:0.75em'>{n}</td></tr>"
        for i, (e, m, s, c, n) in enumerate(BOM_MASTER, 1)
    )

    torn_rows = "".join(
        f"<tr><td>{i}</td><td>{d}</td><td>{no}</td><td>{dp}</td>"
        f"<td>{str(fu) if fu else 'N/A'}</td><td>{tip}</td><td>{ca}</td></tr>"
        for i, (d, no, dp, dm, fu_k, fu, tb, tip, ubi, ca, nota)
        in enumerate(TornilleriaEstructural.PERNOS, 1)
    )

    comb_rows = "".join(
        f"<tr><td>{c}</td><td>{expr}</td></tr>"
        for c, expr in combis.items()
    )

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>BIM FEM – Bodega Shed 23×23 m – {cfg.AUTOR}</title>
<style>
  :root {{
    --azul: #1a3a6b; --naranja: #e67e22; --verde: #27ae60;
    --gris: #ecf0f1; --oscuro: #2c3e50;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', sans-serif; background: #f5f7fa; color: #333; }}
  header {{
    background: linear-gradient(135deg, var(--azul), #2980b9);
    color: white; padding: 2rem 3rem;
  }}
  header h1 {{ font-size: 1.8rem; }}
  header .meta {{ margin-top: .5rem; font-size: .9rem; opacity: .85; }}
  .advertencia {{
    background: #e74c3c; color: white; padding: 1rem 3rem;
    font-weight: bold; text-align: center;
  }}
  main {{ max-width: 1400px; margin: auto; padding: 2rem; }}
  h2 {{
    color: var(--azul); border-left: 5px solid var(--naranja);
    padding-left: 1rem; margin: 2rem 0 1rem;
  }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
           gap: 1.5rem; margin-bottom: 2rem; }}
  .card {{
    background: white; border-radius: 8px; padding: 1.2rem;
    box-shadow: 0 2px 8px rgba(0,0,0,.08);
  }}
  .card h3 {{ color: var(--azul); margin-bottom: .8rem; font-size: 1rem; }}
  table {{ width: 100%; border-collapse: collapse; font-size: .85rem; }}
  th {{ background: var(--azul); color: white; padding: .5rem; text-align: left; }}
  td {{ padding: .4rem .6rem; border-bottom: 1px solid #eee; }}
  tr:nth-child(even) {{ background: var(--gris); }}
  .ok   {{ color: var(--verde); font-weight: bold; }}
  .fail {{ color: #e74c3c; font-weight: bold; }}
  footer {{
    background: var(--oscuro); color: #aaa; text-align: center;
    padding: 1.5rem; margin-top: 2rem; font-size: .8rem;
  }}
  .badge {{
    display: inline-block; padding: .2rem .6rem; border-radius: 12px;
    font-size: .75rem; font-weight: bold;
    background: var(--naranja); color: white;
  }}
</style>
</head>
<body>
<header>
  <h1>🏭 BODEGA SHED 23×23 m – INFORME BIM + FEM LOD 400</h1>
  <div class="meta">
    <strong>Autor:</strong> {cfg.AUTOR} &nbsp;|&nbsp;
    <strong>Versión Macro:</strong> {cfg.VERSION_MACRO} &nbsp;|&nbsp;
    <strong>Fecha:</strong> {cfg.FECHA} &nbsp;|&nbsp;
    <strong>Norma:</strong> {cfg.NORMA_PRINCIPAL}
  </div>
</header>
<div class="advertencia">
  ⚠ {cfg.ADVERTENCIA}
</div>

<main>

  <h2>📐 Geometría del Proyecto</h2>
  <div class="grid">
    <div class="card">
      <h3>🗺 Ejes y Cotas</h3>
      <table><tbody>
        <tr><td>Luz total X</td><td><b>{cfg.LUZ_TOTAL_X/1000:.2f} m</b></td></tr>
        <tr><td>Luz total Y</td><td><b>{cfg.LUZ_TOTAL_Y/1000:.2f} m</b></td></tr>
        <tr><td>Semiluz (vano)</td><td><b>{cfg.SEMILUZ/1000:.2f} m</b></td></tr>
        <tr><td>Sep. pórticos</td><td><b>{cfg.SEP_PORTICOS/1000:.2f} m</b></td></tr>
        <tr><td>N° pórticos</td><td><b>{cfg.N_PORTICOS}</b></td></tr>
        <tr><td>Z Alero</td><td><b>{cfg.Z_ALERO/1000:.2f} m</b></td></tr>
        <tr><td>Z Valle Shed</td><td><b>{cfg.Z_VALLE_SHED/1000:.2f} m</b></td></tr>
        <tr><td>Z Cumbrera</td><td><b>{cfg.Z_CUMBRERA/1000:.2f} m</b></td></tr>
        <tr><td>Pendiente cubierta</td><td><b>{cfg.PENDIENTE_PCT:.0f}%</b></td></tr>
      </tbody></table>
    </div>
    <div class="card">
      <h3>🏗 Sistema Estructural</h3>
      <table><tbody>
        <tr><td>Tipo cubierta</td><td><b>Shed (Diente de Sierra)</b></td></tr>
        <tr><td>Col. central</td><td><b>PTE Doble 200×100×5 mm</b></td></tr>
        <tr><td>Col. perimetral</td><td><b>PTE Doble 200×100×5 mm</b></td></tr>
        <tr><td>Cuerda cercha</td><td><b>PTE 80×40×3 mm</b></td></tr>
        <tr><td>Celosía</td><td><b>PTE 40×40×2.5 mm – Pratt</b></td></tr>
        <tr><td>Puntal long.</td><td><b>PTE 160×40×4 mm</b></td></tr>
        <tr><td>Arriostramiento</td><td><b>Varilla ⌀1" – Cruz San Andrés</b></td></tr>
        <tr><td>Correas</td><td><b>C/Z Galv. sep. 1500 mm</b></td></tr>
        <tr><td>Sep. correas</td><td><b>1500 mm</b></td></tr>
      </tbody></table>
    </div>
  </div>

  <h2>🔬 Análisis Estructural LRFD – NSR-10</h2>
  <div class="grid">
    {tabla_dict(sec,    "Propiedades Sección PTE Doble 200×100×5")}
    {tabla_dict(comp,   "Verificación Compacidad b/t (NSR-10 F.2.2.4-1a)")}
    {tabla_dict(pandeo1,"Pandeo Compresión – Col. Perimetral KL=5000 mm")}
    {tabla_dict(pandeo2,"Pandeo Compresión – Col. Central KL=7750 mm")}
    {tabla_dict(trac,   "Resistencia a Tracción – Cuerda Inferior")}
    {tabla_dict(bs,     "Block Shear – Gusset ASTM A572 Gr.50 (ejemplo)")}
    {tabla_dict(pb,     "Placa Base – Aplastamiento Concreto φPp")}
    {tabla_dict(def_a,  "Deflexión Admisible NSR-10 F.2.12")}
  </div>

  <h2>🌪 Cargas y Combinaciones LRFD</h2>
  <div class="grid">
    {tabla_dict(viento, "Carga de Viento – NSR-10 Título B.6")}
    {tabla_dict(sismo,  "Espectro Sísmico – NSR-10 Título A")}
    <div class='card'>
      <h3>⚡ Combinaciones LRFD (B.2.4)</h3>
      <table><thead><tr><th>Combinación</th><th>Expresión</th></tr></thead>
      <tbody>{comb_rows}</tbody></table>
    </div>
  </div>

  <h2>📦 BOM – Tabla Maestra de Materiales (LOD 400)</h2>
  <div class="card" style="overflow-x:auto">
    <table>
      <thead>
        <tr>
          <th>#</th><th>Elemento</th><th>Material / Norma</th>
          <th>Sección / Dimensión</th><th>Cantidad / Config.</th><th>Notas Técnicas</th>
        </tr>
      </thead>
      <tbody>{bom_rows}</tbody>
    </table>
  </div>

  <h2>🔩 Despiece de Tornillería Estructural</h2>
  <div class="card" style="overflow-x:auto">
    <table>
      <thead>
        <tr><th>#</th><th>Descripción</th><th>Norma</th><th>Diámetro</th>
            <th>Fu (MPa)</th><th>Tipo Conexión</th><th>Cant./Config.</th></tr>
      </thead>
      <tbody>{torn_rows}</tbody>
    </table>
  </div>

  <h2>🏗 Soldaduras AWS D1.1 / D1.8</h2>
  <div class="grid">
    <div class="card">
      <h3>⚙ Especificaciones de Soldadura</h3>
      <table><tbody>
        <tr><td>Columna doble (long.)</td><td><b>Flare-Bevel Groove – Continua E70XX</b></td></tr>
        <tr><td>Empalmes cuerda inf.</td><td><b>CJP + Inspección UT 100%</b></td></tr>
        <tr><td>Gussets al tubo</td><td><b>Filete perimetral continuo mín. 3 mm</b></td></tr>
        <tr><td>Proceso</td><td><b>SMAW E7018 / FCAW E70T</b></td></tr>
        <tr><td>Metal aporte</td><td><b>E70XX Fu=480 MPa CVN≥27J @ -29°C</b></td></tr>
        <tr><td>SDC (Demanda Crítica)</td><td><b>AWS D1.8 | precalentamiento</b></td></tr>
        <tr><td>UT en CJP tracción</td><td><b>100% mandatorio</b></td></tr>
        <tr><td>MT en CJP pórticos</td><td><b>25% (100% zona k)</b></td></tr>
        <tr><td>Prohibido</td><td><b>Soldadura intermitente en col. doble</b></td></tr>
      </tbody></table>
    </div>
    <div class="card">
      <h3>🛡 Protección Anticorrosiva (SSPC)</h3>
      <table><tbody>
        <tr><td>Preparación</td><td><b>SSPC-SP6 (Grado Comercial)</b></td></tr>
        <tr><td>Imprimante</td><td><b>Epóxico rico en zinc 3.0 mils DFT</b></td></tr>
        <tr><td>Acabado</td><td><b>PU alifático UV 2.0 mils DFT</b></td></tr>
        <tr><td>Sin pintura en</td><td><b>Contacto DC + 50 mm field weld</b></td></tr>
      </tbody></table>
    </div>
  </div>

  <h2>📋 Planos Técnicos Requeridos</h2>
  <div class="card">
    <table><thead><tr><th>#</th><th>Plano</th><th>Contenido</th><th>Escala Ref.</th></tr></thead>
    <tbody>
      <tr><td>P-01</td><td>Planta de Cimentación y Ejes</td>
          <td>Zapatas, vigas de amarre, pedestales, pernos anclaje</td><td>1:75</td></tr>
      <tr><td>P-02</td><td>Pórtico Tipo Transversal – Shed</td>
          <td>Columnas, cerchas, cotas Z, secciones, nodos</td><td>1:50</td></tr>
      <tr><td>P-03</td><td>Elevación Longitudinal</td>
          <td>Puntales, correas, arriostramientos, pasarela</td><td>1:75</td></tr>
      <tr><td>P-04</td><td>Detalle Nodo Maestro Central (Eje B)</td>
          <td>Columna doble, gussets, pernos A325M, soldaduras</td><td>1:10</td></tr>
      <tr><td>P-05</td><td>Detalles Tornillería y Soldaduras</td>
          <td>Placa base, pernos anclaje, filete, CJP, turn-of-nut</td><td>1:5</td></tr>
      <tr><td>P-06</td><td>Planta Cubierta – Correas y Arriostramientos</td>
          <td>Cruces San Andrés, correas 1500 mm, montaje teja</td><td>1:75</td></tr>
      <tr><td>P-07</td><td>Pasarela Metálica de Mantenimiento</td>
          <td>Vigas PTE 160×40, parales, tramex, malla eslabonada</td><td>1:25</td></tr>
    </tbody></table>
  </div>

  <h2>⚠ Irregularidades y Alertas Normativas NSR-10</h2>
  <div class="card">
    <table><tbody>
      <tr><td>Irregularidad en Planta Tipo 3P</td>
          <td class='fail'>⚠ PRESENTE – Discontinuidad diafragma en Eje B</td></tr>
      <tr><td>Diafragma</td>
          <td class='ok'>FLEXIBLE o SEMI-RÍGIDO – No rígido continuo</td></tr>
      <tr><td>Viga colectora (strut) Eje B</td>
          <td class='ok'>REQUERIDA – Recoge cortante sísmico sub-diafragmas</td></tr>
      <tr><td>Empozamiento cubierta (F.2.11.2)</td>
          <td class='ok'>Pendiente 10% &gt; 2% mín. – Verificar bajo D+Lr</td></tr>
      <tr><td>Clasificación envolvente viento</td>
          <td class='fail'>⚠ EDIFICIO PARCIALMENTE CERRADO – GCpi=±0.55</td></tr>
      <tr><td>Efectos P-Δ</td>
          <td class='ok'>Qi verificar ≤ 0.30 | Factor 1/(1-Qi) si Qi&gt;0.10</td></tr>
      <tr><td>KL/r máximo</td>
          <td class='ok'>≤ 200 para compresión | ≤ 300 para tensión (recom.)</td></tr>
    </tbody></table>
  </div>

</main>

<footer>
  <p>
    <strong>{cfg.AUTOR}</strong> &nbsp;|&nbsp;
    Macro FreeCAD v{cfg.VERSION_MACRO} &nbsp;|&nbsp;
    Generado: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')} &nbsp;|&nbsp;
    <em>Este documento NO es un informe estructural oficial. Requiere revisión de Ingeniero Estructural.</em>
  </p>
</footer>
</body>
</html>"""

    ruta_html = os.path.join(directorio, "BODEGA_SHED_Informe_BIM_FEM.html")
    try:
        with open(ruta_html, "w", encoding="utf-8") as f:
            f.write(html)
        App.Console.PrintMessage(f"  ✓ Informe HTML: {ruta_html}\n")
    except Exception as e:
        App.Console.PrintWarning(f"  ⚠ No se pudo guardar HTML: {e}\n")
        ruta_html = None

    return ruta_html


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  FUNCIÓN PRINCIPAL – ORQUESTADOR MACRO
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def main():
    """
    Punto de entrada del macro FreeCAD.
    Ejecuta todos los módulos M-01 a M-20 en secuencia.
    """
    App.Console.PrintMessage("\n")
    App.Console.PrintMessage("=" * 70 + "\n")
    App.Console.PrintMessage("  MACRO BODEGA SHED 23×23 m – BIM LOD 400 + FEM\n")
    App.Console.PrintMessage("  Versión 1.1.1 | Autor: Ing. Angel Torres\n")
    App.Console.PrintMessage("  NSR-10 + AISC 360 + AWS D1.1/D1.8\n")
    App.Console.PrintMessage(
        "  ADVERTENCIA: BOSQUEJO – NO ES DOCUMENTO OFICIAL\n"
        "  Requiere revisión de Ingeniero Estructural certificado.\n"
    )
    App.Console.PrintMessage("=" * 70 + "\n\n")

    # ── Inicializar configuración ─────────────────────────────────────────────
    cfg   = ProyectoConfig()
    geo   = GeometriaNodal(cfg)
    calc  = CalculoEstructural(cfg)
    cargas = CargarEstructurales(cfg)

    # ── Crear / obtener documento FreeCAD ─────────────────────────────────────
    doc_name = "BODEGA_SHED_BIM_FEM_v1_1_1"
    if doc_name in [d.Name for d in App.listDocuments().values()]:
        doc = App.getDocument(doc_name)
        # Limpiar objetos previos
        for obj in doc.Objects:
            doc.removeObject(obj.Name)
    else:
        doc = App.newDocument(doc_name)

    doc.Label = cfg.NOMBRE_PROYECTO

    # ── M-14: Crear grupos BIM ────────────────────────────────────────────────
    App.Console.PrintMessage("M-14: Creando grupos BIM...\n")
    grupos = crear_grupos(doc)

    # ── M-01: Materiales ──────────────────────────────────────────────────────
    App.Console.PrintMessage("M-01: Creando materiales BIM...\n")
    for mat_id in MaterialesBIM.TABLA:
        mat_obj = MaterialesBIM.crear_material_freecad(doc, mat_id)
        grupos["Materiales"].append(mat_obj)

    # ── M-03/04: Columnas ────────────────────────────────────────────────────
    App.Console.PrintMessage("M-03/04: Modelando columnas (PTE Doble 200×100×5)...\n")
    modelar_columnas(doc, geo, cfg, grupos)

    # ── M-05: Cerchas Shed ───────────────────────────────────────────────────
    App.Console.PrintMessage("M-05: Modelando cerchas Shed Pratt (11.5 m)...\n")
    modelar_cerchas(doc, geo, cfg, grupos)

    # ── M-06: Puntales longitudinales ────────────────────────────────────────
    App.Console.PrintMessage("M-06: Modelando puntales longitudinales (160×40×4)...\n")
    modelar_puntales(doc, geo, cfg, grupos)

    # ── M-07: Correas de cubierta ────────────────────────────────────────────
    App.Console.PrintMessage("M-07: Modelando correas de cubierta (sep. 1500 mm)...\n")
    modelar_correas(doc, geo, cfg, grupos)

    # ── M-08: Arriostramientos ───────────────────────────────────────────────
    App.Console.PrintMessage("M-08: Modelando arriostramientos (Cruces San Andrés)...\n")
    modelar_arriostramientos(doc, geo, cfg, grupos)

    # ── M-09: Placas base y pernos anclaje ──────────────────────────────────
    App.Console.PrintMessage("M-09: Modelando placas base y pernos de anclaje...\n")
    modelar_placas_base(doc, geo, cfg, grupos)

    # ── M-10: Cimentación ────────────────────────────────────────────────────
    App.Console.PrintMessage("M-10: Modelando cimentación (zapatas + vigas amarre)...\n")
    modelar_cimentacion(doc, geo, cfg, grupos)

    # ── M-11: Pasarela ───────────────────────────────────────────────────────
    App.Console.PrintMessage("M-11: Modelando pasarela metálica de mantenimiento...\n")
    modelar_pasarela(doc, geo, cfg, grupos)

    # ── M-14: Asignar grupos ─────────────────────────────────────────────────
    App.Console.PrintMessage("M-14: Asignando objetos a grupos BIM...\n")
    asignar_grupos(doc, grupos)

    # ── Metadatos proyecto ───────────────────────────────────────────────────
    App.Console.PrintMessage("Agregando metadatos del proyecto...\n")
    agregar_metadatos_proyecto(doc, cfg)

    # ── M-15/16/17: Análisis FEM ─────────────────────────────────────────────
    App.Console.PrintMessage("M-15/16/17: Configurando análisis FEM...\n")
    analysis = configurar_fem(doc, cfg, grupos)
    ejecutar_fem(doc, analysis, cfg)

    # ── M-18: Planos TechDraw ────────────────────────────────────────────────
    App.Console.PrintMessage("M-18: Generando hojas de planos (TechDraw)...\n")
    generar_planos(doc, cfg)

    # ── Recompute ────────────────────────────────────────────────────────────
    App.Console.PrintMessage("Recomputando documento...\n")
    doc.recompute()

    # ── M-12: BOM ────────────────────────────────────────────────────────────
    App.Console.PrintMessage("M-12: Generando BOM LOD 400...\n")
    bom_txt = generar_bom_texto(cfg)

    # ── M-13: Tornillería ────────────────────────────────────────────────────
    App.Console.PrintMessage("M-13: Generando despiece tornillería...\n")
    tornilleria_txt = TornilleriaEstructural.generar_despiece_texto()

    # ── Reportes de cálculo ───────────────────────────────────────────────────
    App.Console.PrintMessage("Generando reportes de cálculo estructural...\n")
    reporte_txt  = calc.generar_reporte_texto()
    reporte_cargas = cargas.generar_reporte_cargas()
    reporte_completo = reporte_txt + "\n\n" + reporte_cargas

    # ── M-19: Exportación ────────────────────────────────────────────────────
    directorio = os.path.dirname(doc.FileName) if doc.FileName else os.path.expanduser("~")
    App.Console.PrintMessage(f"M-19: Exportando archivos a: {directorio}\n")
    exportar_archivos(doc, cfg, reporte_completo, bom_txt, tornilleria_txt)

    # ── M-20: Informe HTML ───────────────────────────────────────────────────
    App.Console.PrintMessage("M-20: Generando informe HTML completo...\n")
    ruta_html = generar_html(directorio, cfg, calc, cargas)

    # ── Ajuste de vista 3D ───────────────────────────────────────────────────
    try:
        Gui.activeDocument().activeView().viewIsometric()
        Gui.SendMsgToActiveView("ViewFit")
    except Exception:
        pass

    # ── Resumen final ─────────────────────────────────────────────────────────
    App.Console.PrintMessage("\n")
    App.Console.PrintMessage("=" * 70 + "\n")
    App.Console.PrintMessage("  ✅ MACRO COMPLETADA EXITOSAMENTE\n")
    App.Console.PrintMessage(f"  Documento: {doc.Name}\n")
    App.Console.PrintMessage(f"  Objetos BIM creados: {len(doc.Objects)}\n")
    App.Console.PrintMessage(f"  Informe HTML: {ruta_html}\n")
    App.Console.PrintMessage("=" * 70 + "\n")
    App.Console.PrintMessage(
        "\n  ⚠ RECORDATORIO LEGAL:\n"
        "  Este modelo es un BOSQUEJO paramétrico de referencia.\n"
        "  NO constituye un documento oficial de ingeniería.\n"
        "  Debe ser revisado, verificado y firmado por un\n"
        "  Ingeniero Estructural certificado antes de su uso en obra.\n"
        "  – Ing. Angel Torres –\n\n"
    )


# ─────────────────────────────────────────────────────────────────────────────
# PUNTO DE ENTRADA DEL MACRO FREECAD
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__" or True:
    main()

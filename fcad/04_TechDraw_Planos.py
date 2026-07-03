# -*- coding: utf-8 -*-
# type: ignore  # noqa: F401 E402
# pyrefly: ignore
# flake8: noqa
#
# ================================================================================
#   BODEGA INDUSTRIAL TIPO SHED CON MONITOR CENTRAL
#   Modulo 4 de 5: 04_TechDraw_Planos.py
#   Cuadernillo de Planos Multipagina A2 (594x420mm) — 6 paginas
#
#   Autor:      Ing. Angel Torres
#   Sistema:    FreeCAD 1.x / TechDraw / pypdf
#   Normativa:  NSR-10 / AISC 360
#
#   AVISO LEGAL: Este documento presenta un bosquejo parametrico y no un
#   documento oficial. Requiere verificacion de un ingeniero estructural.
# ================================================================================
#
# NOTA PARA EL LINTER (Pyrefly / Pylance / Flake8):
#   Los modulos TechDraw, TechDrawGui y FreeCAD SOLO existen dentro del
#   interprete Python interno de FreeCAD (Flatpak org.freecad.FreeCAD >= 1.0).
#   Todos los errores 'Cannot find module' son FALSOS POSITIVOS del linter.
#
# ARQUITECTURA MULTIPAGINA (Cuadernillo de Planos - A2 / Medio Pliego):
#   Pag. 1 - Planta de Cubiertas (vista top, correas + pasarela, sin cimientos)
#   Pag. 2 - Planta Estructural  (vista top SIN techo, vigas + cerchas + col)
#   Pag. 3 - Elevaciones y Seccion (elevacion frontal + seccion transversal)
#   Pag. 4 - Detalle Nudos de Cercha + Gussets y Pernos (escala grande)
#   Pag. 5 - Detalle Zapatas con Despiece de Rebar
#   Pag. 6 - Detalle Pasarela y Mensulas (LOD 500)
#
# GESTION RAM:
#   Pags. 1-3: EXCLUYEN grp_rebar y grp_placas.
#   Pags. 4-6: Solo sub-grupos de detalle relevantes.
# ================================================================================

import os
import sys
import math
import tempfile

# -------------------------------------------------------------------------
# CONSTANTES DEL PROYECTO
# -------------------------------------------------------------------------
PROYECTO_NOMBRE  = "BODEGA INDUSTRIAL SHED 23.01 x 23.00 m"
AUTOR            = "Ing. Angel Torres"
NORMA            = "NSR-10 / AISC 360 / AISI S100"
ESTADO           = "BOSQUEJO DE PRE-DISENO - Requiere verificacion estructural"
DIR_SALIDA       = "/home/brahian/Escritorio/bodega juan/fcad"
PDF_FINAL        = os.path.join(DIR_SALIDA, "BODEGA_SHED_Planos_Detalle.pdf")

# Formato A2 en mm: 594 x 420 mm = 594000 x 420000 FreeCAD units (1 unit = 1mm)
A2_W_MM = 594.0
A2_H_MM = 420.0

# -------------------------------------------------------------------------
# GENERADOR DE PLANTILLA SVG A2 PERSONALIZADA
# -------------------------------------------------------------------------
def crear_plantilla_a2_svg(ruta_svg: str, titulo_pagina: str, num_pagina: int, total_paginas: int):
    """
    Genera un archivo SVG de formato A2 (594x420mm) con cajetin tecnico.
    """
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     width="594mm" height="420mm"
     viewBox="0 0 594 420">
  <!-- Marco exterior -->
  <rect x="5" y="5" width="584" height="410"
        fill="none" stroke="#000000" stroke-width="0.8"/>
  <!-- Marco interior (area de dibujo) -->
  <rect x="15" y="15" width="564" height="380"
        fill="none" stroke="#000000" stroke-width="0.35"/>

  <!-- Cajetin inferior -->
  <rect x="15" y="370" width="564" height="25"
        fill="#F0F4F8" stroke="#000000" stroke-width="0.35"/>

  <!-- Nombre del proyecto -->
  <text x="20" y="379"
        font-family="Arial, sans-serif" font-size="4" font-weight="bold"
        fill="#1A365D">{PROYECTO_NOMBRE}</text>

  <!-- Titulo de la pagina -->
  <text x="20" y="386"
        font-family="Arial, sans-serif" font-size="5" font-weight="bold"
        fill="#2C5282">{titulo_pagina}</text>

  <!-- Autor y Norma -->
  <text x="300" y="379"
        font-family="Arial, sans-serif" font-size="3.5"
        fill="#4A5568">Autor: {AUTOR} | Norma: {NORMA}</text>

  <!-- Aviso legal -->
  <text x="300" y="386"
        font-family="Arial, sans-serif" font-size="3" font-style="italic"
        fill="#C53030">{ESTADO}</text>

  <!-- Numero de pagina -->
  <text x="555" y="382"
        font-family="Arial, sans-serif" font-size="5" font-weight="bold"
        fill="#1A365D" text-anchor="middle">Pag. {num_pagina}/{total_paginas}</text>

  <!-- Escudo de revision -->
  <rect x="540" y="371" width="38" height="24"
        fill="none" stroke="#000000" stroke-width="0.35"/>
  <text x="559" y="376"
        font-family="Arial, sans-serif" font-size="3"
        fill="#718096" text-anchor="middle">REV: A</text>

  <!-- Campos de plantilla TechDraw (EditableText compatibles) -->
  <text freecad:editable="PROYECTO" x="20" y="379"
        font-family="Arial, sans-serif" font-size="4" font-weight="bold"
        fill="#1A365D" xmlns:freecad="http://www.freecadweb.org/wiki/index.php?title=Svg_Namespace">{PROYECTO_NOMBRE}</text>
</svg>
"""
    with open(ruta_svg, "w", encoding="utf-8") as f:
        f.write(svg)
    return ruta_svg


# -------------------------------------------------------------------------
# HELPERS DE RECOLECCION DE OBJETOS POR GRUPO
# -------------------------------------------------------------------------
def collect_group(doc, group_name: str):
    """Devuelve lista de Part::Feature del grupo dado."""
    grp = doc.getObject(group_name)
    if grp and hasattr(grp, "Group"):
        return [obj for obj in grp.Group if obj.isDerivedFrom("Part::Feature")]
    return []


def collect_groups(doc, group_names):
    """Recolecta features de multiples grupos."""
    feats = []
    for gn in group_names:
        feats.extend(collect_group(doc, gn))
    return feats


# -------------------------------------------------------------------------
# CREADOR DE PAGINA TECHDRAW
# -------------------------------------------------------------------------
def crear_pagina(doc, grp_planos, nombre_pagina: str, plantilla_svg: str):
    """Crea (o reutiliza) una TechDraw::DrawPage con su plantilla SVG."""
    import TechDraw

    page = doc.getObject(nombre_pagina)
    if not page:
        page = doc.addObject("TechDraw::DrawPage", nombre_pagina)
        grp_planos.addObject(page)

    tpl_name = f"Tpl_{nombre_pagina}"
    tpl = doc.getObject(tpl_name)
    if not tpl:
        tpl = doc.addObject("TechDraw::DrawSVGTemplate", tpl_name)
    tpl.Template = plantilla_svg
    page.Template = tpl

    return page


# -------------------------------------------------------------------------
# AGREGAR VISTA A PAGINA
# -------------------------------------------------------------------------
def agregar_vista(doc, page, nombre_vista: str, source_objs, direction,
                  escala: float, x_pos: float, y_pos: float,
                  is_detail: bool = False):
    """Crea una DrawViewPart en la pagina dada."""
    import FreeCAD as App

    if not source_objs:
        print(f"  [WARN] Vista '{nombre_vista}': sin objetos fuente. Se omite.")
        return None

    vista = doc.getObject(nombre_vista)
    if not vista:
        vista = doc.addObject("TechDraw::DrawViewPart", nombre_vista)
        page.addView(vista)

    vista.Source    = source_objs
    vista.Direction = App.Vector(*direction)
    vista.ScaleType = "Custom"
    vista.Scale     = escala
    vista.X         = x_pos
    vista.Y         = y_pos

    print(f"  [OK ] Vista '{nombre_vista}': {len(source_objs)} objs, "
          f"dir={direction}, escala=1:{1.0/escala:.0f}")
    return vista


# -------------------------------------------------------------------------
# AGREGAR ROTULO DE TEXTO
# -------------------------------------------------------------------------
def agregar_rotulo(doc, page, nombre, texto_lineas, x, y):
    """Agrega un DrawViewAnnotation con texto de titulo de plano."""
    rotulo = doc.getObject(nombre)
    if not rotulo:
        rotulo = doc.addObject("TechDraw::DrawViewAnnotation", nombre)
        page.addView(rotulo)
    rotulo.Text = texto_lineas
    rotulo.X = x
    rotulo.Y = y
    rotulo.TextSize = 4.0


# -------------------------------------------------------------------------
# EXPORTAR UNA PAGINA A PDF INDIVIDUAL
# -------------------------------------------------------------------------
def exportar_pagina_pdf(doc, page, ruta_pdf: str) -> bool:
    """Exporta una TechDraw::DrawPage a un PDF individual."""
    try:
        import TechDrawGui
        TechDrawGui.exportPageAsPdf(page, ruta_pdf)
        print(f"  [PDF] Exportado: {ruta_pdf}")
        return True
    except Exception as e:
        print(f"  [WARN] exportPageAsPdf fallido: {e}")
        try:
            import TechDrawGui
            ruta_svg = ruta_pdf.replace(".pdf", ".svg")
            TechDrawGui.exportPageAsSvg(page, ruta_svg)
            print(f"  [SVG] Exportado como SVG fallback: {ruta_svg}")
        except Exception as e2:
            print(f"  [ERR ] No se pudo exportar la pagina '{page.Name}': {e2}")
        return False


# -------------------------------------------------------------------------
# COMBINAR PDFS EN UN ARCHIVO FINAL
# -------------------------------------------------------------------------
def combinar_pdfs(lista_pdfs, ruta_final: str) -> bool:
    """Combina una lista de PDFs en un unico archivo usando pypdf o PyPDF2."""
    # Filtrar solo los que existen
    existentes = [p for p in lista_pdfs if os.path.exists(p)]
    if not existentes:
        print("  [WARN] No hay PDFs individuales para combinar.")
        return False

    # Intentar con pypdf (moderno) o PyPDF2 (legacy)
    merger = None
    try:
        from pypdf import PdfMerger
        merger = PdfMerger()
        for pdf in existentes:
            merger.append(pdf)
        with open(ruta_final, "wb") as f:
            merger.write(f)
        merger.close()
        print(f"  [OK ] PDF combinado con pypdf: {ruta_final}")
        return True
    except ImportError:
        pass

    try:
        from PyPDF2 import PdfMerger as PyPDF2Merger
        merger = PyPDF2Merger()
        for pdf in existentes:
            merger.append(pdf)
        with open(ruta_final, "wb") as f:
            merger.write(f)
        merger.close()
        print(f"  [OK ] PDF combinado con PyPDF2: {ruta_final}")
        return True
    except ImportError:
        pass

    # Ultimo recurso: copiar el primer pdf disponible
    import shutil
    shutil.copy(existentes[0], ruta_final)
    print(f"  [WARN] pypdf/PyPDF2 no disponibles. Se copio solo la primera pagina: {ruta_final}")
    return False


# -------------------------------------------------------------------------
# FUNCION PRINCIPAL
# -------------------------------------------------------------------------
def generar_planos_techdraw(doc_name="Bodega_Shed_BIM_LOD500"):
    import FreeCAD as App

    if not App.GuiUp:
        print("INFO: Modo headless activo (sin GUI). Omitiendo TechDraw "
              "para evitar bloqueos del motor grafico Qt.")
        return

    try:
        import TechDraw
    except ImportError:
        print("WARN: Modulo TechDraw no disponible en este entorno.")
        return

    # Obtener el documento
    doc = App.getDocument(doc_name)
    if not doc:
        doc = App.activeDocument()
    if not doc:
        print("ERROR: No se encontro ningun documento activo en FreeCAD.")
        return

    print(f"\n{'='*60}")
    print(f"GENERANDO CUADERNILLO DE PLANOS - {PROYECTO_NOMBRE}")
    print(f"Documento: {doc.Name} | Paginas: 6 | Formato: A2 (594x420mm)")
    print(f"{'='*60}")

    os.makedirs(DIR_SALIDA, exist_ok=True)

    # Grupo contenedor de planos
    grp_planos = doc.getObject("TechDraw_Drawings")
    if not grp_planos:
        grp_planos = doc.addObject("App::DocumentObjectGroup", "TechDraw_Drawings")

    # -------------------------------------------------------------------
    # RECOLECTAR GRUPOS DE GEOMETRIA (con fallback si el grupo no existe)
    # -------------------------------------------------------------------
    g_cim       = collect_group(doc, "01_Cimentacion")
    g_rebar     = collect_group(doc, "01b_Refuerzo_Cimentacion")
    g_col       = collect_group(doc, "02_Columnas")
    g_cerchas   = collect_group(doc, "03_Cerchas_Metalicas")
    g_vigas     = collect_group(doc, "04_Vigas_Amarre_Metalicas")
    g_correas   = collect_group(doc, "05_Correas_Cubierta")
    g_arriostr  = collect_group(doc, "06_Arriostramientos")
    g_muros     = collect_group(doc, "07_Muros_Mamposteria")
    g_coletas   = collect_group(doc, "07b_Columnetas_Dinteles")
    g_placas    = collect_group(doc, "08_Placas_y_Pernos")
    g_pasarela  = collect_group(doc, "10_Pasarela_Mantenimiento")

    # Subconjuntos utiles
    g_gussets   = [o for o in g_cerchas if "Gusset" in o.Name or "Perno" in o.Name]
    g_estruc_sin_techo = g_col + g_cerchas + g_vigas + g_arriostr + g_cim

    # Fallback global si los grupos no tienen la nomenclatura esperada
    if not (g_col or g_cerchas or g_correas):
        todos = [o for o in doc.Objects if o.isDerivedFrom("Part::Feature")]
        g_col = g_cerchas = g_correas = g_muros = g_cim = todos
        print("  [WARN] Grupos BIM no encontrados: usando todos los objetos como fallback.")

    TOTAL_PAGS = 6

    # -------------------------------------------------------------------
    # PAGINA 1 — PLANTA DE CUBIERTAS
    # -------------------------------------------------------------------
    print("\n[1/6] Planta de Cubiertas...")
    tpl1 = os.path.join(DIR_SALIDA, "tpl_A2_pag1.svg")
    crear_plantilla_a2_svg(tpl1, "PLANTA DE CUBIERTAS — Vista Superior (Techo + Pasarela)", 1, TOTAL_PAGS)
    pg1 = crear_pagina(doc, grp_planos, "Pag1_Planta_Cubiertas", tpl1)
    agregar_rotulo(doc, pg1, "Rot1_Planta_Cubiertas",
                   ["PLANTA DE CUBIERTAS", "Escala 1:100", "Vista Superior (Z+)",
                    "Incluye: Correas, Muros, Pasarela | Excluye: Rebar, Cimentacion"],
                   40.0, 360.0)
    src1 = g_correas + g_muros + g_coletas + g_pasarela  # RAM: sin rebar ni placas
    agregar_vista(doc, pg1, "V1_Cubiertas_Top", src1,
                  direction=(0.0, 0.0, 1.0), escala=0.01,
                  x_pos=280.0, y_pos=185.0)

    # -------------------------------------------------------------------
    # PAGINA 2 — PLANTA ESTRUCTURAL (sin techo)
    # -------------------------------------------------------------------
    print("\n[2/6] Planta Estructural...")
    tpl2 = os.path.join(DIR_SALIDA, "tpl_A2_pag2.svg")
    crear_plantilla_a2_svg(tpl2, "PLANTA ESTRUCTURAL — Vista Superior sin Cubierta", 2, TOTAL_PAGS)
    pg2 = crear_pagina(doc, grp_planos, "Pag2_Planta_Estructural", tpl2)
    agregar_rotulo(doc, pg2, "Rot2_Planta_Estructural",
                   ["PLANTA ESTRUCTURAL", "Escala 1:100", "Vista Superior (Z+)",
                    "Incluye: Columnas, Cerchas, Vigas de Amarre, Zapatas",
                    "Excluye: Correas, Rebar, Muros, Pernos"],
                   40.0, 360.0)
    src2 = g_col + g_cerchas + g_vigas + g_cim  # RAM: sin rebar ni placas
    agregar_vista(doc, pg2, "V2_Estructural_Top", src2,
                  direction=(0.0, 0.0, 1.0), escala=0.010,
                  x_pos=280.0, y_pos=185.0)

    # -------------------------------------------------------------------
    # PAGINA 3 — ELEVACIONES Y SECCION TRANSVERSAL
    # -------------------------------------------------------------------
    print("\n[3/6] Elevaciones y Seccion Transversal...")
    tpl3 = os.path.join(DIR_SALIDA, "tpl_A2_pag3.svg")
    crear_plantilla_a2_svg(tpl3, "ELEVACIONES Y SECCION TRANSVERSAL", 3, TOTAL_PAGS)
    pg3 = crear_pagina(doc, grp_planos, "Pag3_Elevaciones_Seccion", tpl3)
    agregar_rotulo(doc, pg3, "Rot3_Elevaciones",
                   ["ELEVACION FRONTAL (Y=0)", "ELEVACION LATERAL (X=0)",
                    "SECCION TRANSVERSAL (Corte por Eje 1 — X=11.50m)",
                    "Escala 1:75 | Excluye Rebar y Pernos"],
                   40.0, 355.0)
    src3 = g_col + g_cerchas + g_vigas + g_muros + g_pasarela  # RAM: sin rebar ni placas
    # Elevacion frontal (Y-)
    agregar_vista(doc, pg3, "V3a_Elevacion_Frontal", src3,
                  direction=(0.0, -1.0, 0.0), escala=0.013,
                  x_pos=150.0, y_pos=200.0)
    # Elevacion lateral (X-)
    agregar_vista(doc, pg3, "V3b_Elevacion_Lateral", src3,
                  direction=(-1.0, 0.0, 0.0), escala=0.013,
                  x_pos=430.0, y_pos=200.0)
    # Seccion transversal (X+)
    src3c = g_cim + g_col + g_cerchas + g_muros
    agregar_vista(doc, pg3, "V3c_Seccion_Transv", src3c,
                  direction=(1.0, 0.0, 0.0), escala=0.013,
                  x_pos=280.0, y_pos=95.0)

    # -------------------------------------------------------------------
    # PAGINA 4 — DETALLE NUDOS DE CERCHA (LOD 500, con Gussets + Pernos)
    # -------------------------------------------------------------------
    print("\n[4/6] Detalle Nudos de Cercha...")
    tpl4 = os.path.join(DIR_SALIDA, "tpl_A2_pag4.svg")
    crear_plantilla_a2_svg(tpl4, "DETALLE LOD 500 — Nudos de Cercha (Gussets + Pernos A325M)", 4, TOTAL_PAGS)
    pg4 = crear_pagina(doc, grp_planos, "Pag4_Detalle_Nudos", tpl4)
    agregar_rotulo(doc, pg4, "Rot4_Nudos",
                   ["DETALLE LOD 500 — NUDO CENTRAL CERCHA",
                    "Gusset 300x300x12mm + 4 Pernos A325M 3/4\"",
                    "Escala 1:20 | Vista Frontal (Y-) y Lateral (X-)"],
                   40.0, 355.0)
    # Detalle: solo el primer pórtico (Eje Y=0) con gussets y pernos
    src4 = [o for o in g_cerchas if "_1_" in o.Name or "B_1" in o.Name] + g_gussets
    if not src4:
        src4 = g_cerchas[:min(30, len(g_cerchas))] + g_gussets  # fallback: primeros 30
    # Incluir placas en detalle
    src4 += g_placas[:min(20, len(g_placas))]
    agregar_vista(doc, pg4, "V4a_Nudo_Frontal", src4,
                  direction=(0.0, -1.0, 0.0), escala=0.05,
                  x_pos=150.0, y_pos=185.0,
                  is_detail=True)
    agregar_vista(doc, pg4, "V4b_Nudo_Lateral", src4,
                  direction=(1.0, 0.0, 0.0), escala=0.05,
                  x_pos=420.0, y_pos=185.0,
                  is_detail=True)

    # -------------------------------------------------------------------
    # PAGINA 5 — DETALLE ZAPATAS CON REBAR (LOD 500)
    # -------------------------------------------------------------------
    print("\n[5/6] Detalle Zapatas con Despiece de Rebar...")
    tpl5 = os.path.join(DIR_SALIDA, "tpl_A2_pag5.svg")
    crear_plantilla_a2_svg(tpl5, "DETALLE LOD 500 — Zapata Central + Pedestal + Rebar", 5, TOTAL_PAGS)
    pg5 = crear_pagina(doc, grp_planos, "Pag5_Detalle_Zapata", tpl5)
    agregar_rotulo(doc, pg5, "Rot5_Zapata",
                   ["DETALLE LOD 500 — ZAPATA CENTRAL (B1)",
                    "2.40x2.40x0.60m, Parrilla #5@150mm",
                    "Pedestal 60x60cm, Estribos #3@150mm",
                    "Escala 1:25 | Incluye despiece de rebar"],
                   40.0, 355.0)
    # Zoom en la primera zapata central (B1, en Y=0)
    src5 = g_cim[:min(6, len(g_cim))]  # Zapata1, Pedestal1
    src5 += g_rebar[:min(50, len(g_rebar))]  # Rebar de la primera zapata
    agregar_vista(doc, pg5, "V5a_Zapata_Top", src5,
                  direction=(0.0, 0.0, 1.0), escala=0.04,
                  x_pos=150.0, y_pos=250.0,
                  is_detail=True)
    agregar_vista(doc, pg5, "V5b_Zapata_Frontal", src5,
                  direction=(0.0, -1.0, 0.0), escala=0.04,
                  x_pos=380.0, y_pos=200.0,
                  is_detail=True)
    agregar_vista(doc, pg5, "V5c_Zapata_Lateral", src5,
                  direction=(1.0, 0.0, 0.0), escala=0.04,
                  x_pos=500.0, y_pos=200.0,
                  is_detail=True)

    # -------------------------------------------------------------------
    # PAGINA 6 — DETALLE PASARELA Y MENSULAS (LOD 500)
    # -------------------------------------------------------------------
    print("\n[6/6] Detalle Pasarela y Mensulas...")
    tpl6 = os.path.join(DIR_SALIDA, "tpl_A2_pag6.svg")
    crear_plantilla_a2_svg(tpl6, "DETALLE LOD 500 — Pasarela de Mantenimiento y Mensulas", 6, TOTAL_PAGS)
    pg6 = crear_pagina(doc, grp_planos, "Pag6_Detalle_Pasarela", tpl6)
    agregar_rotulo(doc, pg6, "Rot6_Pasarela",
                   ["DETALLE LOD 500 — PASARELA DE MANTENIMIENTO (EJE B)",
                    "Grating Tramex 800mm ancho, extrusión solida 40mm esp.",
                    "Mensulas PTE 100x50x4mm, vuelo 400mm",
                    "Pasamanos tubo Ø48mm a h=1.05m | Escala 1:20"],
                   40.0, 355.0)
    src6 = g_pasarela + [o for o in g_col if "B1" in o.Name or "B2" in o.Name]
    if not src6:
        src6 = g_pasarela
    agregar_vista(doc, pg6, "V6a_Pasarela_Frontal", src6,
                  direction=(0.0, -1.0, 0.0), escala=0.05,
                  x_pos=150.0, y_pos=200.0,
                  is_detail=True)
    agregar_vista(doc, pg6, "V6b_Pasarela_Lateral", src6,
                  direction=(1.0, 0.0, 0.0), escala=0.05,
                  x_pos=380.0, y_pos=200.0,
                  is_detail=True)
    agregar_vista(doc, pg6, "V6c_Pasarela_Top", src6,
                  direction=(0.0, 0.0, 1.0), escala=0.05,
                  x_pos=500.0, y_pos=320.0,
                  is_detail=True)

    # -------------------------------------------------------------------
    # RECOMPUTAR ANTES DE EXPORTAR
    # -------------------------------------------------------------------
    print("\nRecomputando documento...")
    doc.recompute()

    # -------------------------------------------------------------------
    # EXPORTACION INDIVIDUAL Y COMBINACION EN PDF UNICO
    # -------------------------------------------------------------------
    paginas  = [pg1, pg2, pg3, pg4, pg5, pg6]
    pdfs_ind = []
    for i, pg in enumerate(paginas, start=1):
        ruta_ind = os.path.join(DIR_SALIDA, f"_plano_pag{i:02d}_temp.pdf")
        exito = exportar_pagina_pdf(doc, pg, ruta_ind)
        if exito:
            pdfs_ind.append(ruta_ind)

    print(f"\nCombinando {len(pdfs_ind)} PDF(s) en: {PDF_FINAL}")
    ok = combinar_pdfs(pdfs_ind, PDF_FINAL)

    # Limpiar temporales
    for tmp in pdfs_ind:
        try:
            os.remove(tmp)
        except Exception:
            pass

    # Limpiar plantillas SVG temporales
    for tpl in [tpl1, tpl2, tpl3, tpl4, tpl5, tpl6]:
        try:
            os.remove(tpl)
        except Exception:
            pass

    if ok and os.path.exists(PDF_FINAL):
        tam = os.path.getsize(PDF_FINAL)
        print(f"\n{'='*60}")
        print(f"CUADERNILLO DE PLANOS GENERADO:")
        print(f"  {PDF_FINAL}")
        print(f"  Tamano: {tam/1024:.1f} KB | Paginas: {TOTAL_PAGS}")
        print(f"{'='*60}\n")
    else:
        print(f"\nWARN: El PDF final no se genero correctamente. "
              f"Revisa los SVGs individuales en {DIR_SALIDA}")


# -------------------------------------------------------------------------
# PUNTO DE ENTRADA
# -------------------------------------------------------------------------
if __name__ == "__main__":
    generar_planos_techdraw("Bodega_Shed_BIM_LOD500")

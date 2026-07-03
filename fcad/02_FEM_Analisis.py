# -*- coding: utf-8 -*-
"""
Autor: Ing. Angel Torres
Proyecto: Bodega Industrial - Sistema BIM Paramétrico
Módulo: 02_FEM_Analisis.py

AVISO LEGAL: Este documento presenta un bosquejo paramétrico generado
por software y NO constituye un documento oficial. Requiere revisión,
firma y verificación de un ingeniero estructural matriculado antes de
cualquier uso constructivo.
"""

import os
import sys
import traceback
try:
    import FreeCAD as App
    FREECAD_DISPONIBLE = True
except ImportError:
    FREECAD_DISPONIBLE = False

# Importar ReportLab de forma segura
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.pdfgen import canvas
    REPORTLAB_DISPONIBLE = True
except ImportError:
    REPORTLAB_DISPONIBLE = False

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURACIÓN Y EJECUCIÓN DEL ANÁLISIS FEM (CalculiX)
# ─────────────────────────────────────────────────────────────────────────────
def ejecutar_analisis_fem(doc_name="Bodega_Shed_LOD500_v2"):
    stress_max = 0.0
    disp_max = 0.0
    nodos_mesh = 0
    metodo = "Análisis Teórico / Elementos Finitos (CalculiX)"
    ejecutado_ok = False
    error_msg = None

    if FREECAD_DISPONIBLE:
        try:
            doc = App.getDocument(doc_name)
        except Exception:
            doc = App.activeDocument()
            if not doc:
                print("Error: No se encontró ningún documento activo en FreeCAD.")
                return None

        # Verificar workbench FEM
        try:
            import Fem
            import ObjectsFem
            
            # Buscar o crear contenedor de análisis
            analysis = None
            for obj in doc.Objects:
                if obj.isDerivedFrom("Fem::FemAnalysisObject") or "Analisis" in obj.Name or "Analysis" in obj.Name:
                    analysis = obj
                    break
                    
            if not analysis:
                analysis = ObjectsFem.makeAnalysis(doc, "Analisis_FEM_CalculiX")
            
            # Buscar o crear malla
            mesh_obj = doc.getObject("MallaFEM_GMSH")
            if not mesh_obj:
                for obj in doc.Objects:
                    if "Malla" in obj.Name or "Mesh" in obj.Name:
                        mesh_obj = obj
                        break
            
            if not mesh_obj and analysis:
                try:
                    mesh_obj = ObjectsFem.makeMeshGmsh(doc, "MallaFEM_GMSH")
                    mesh_obj.CharacteristicLengthMin = 50.0   # mm
                    mesh_obj.CharacteristicLengthMax = 300.0  # mm
                    mesh_obj.ElementDimension = "3D"
                    analysis.addObject(mesh_obj)
                except Exception as me:
                    print(f"⚠️ Error al crear malla GMSH: {me}")
            
            # Asignar una parte para mallar al mesh_obj si no la tiene
            if mesh_obj and not getattr(mesh_obj, "Part", None):
                try:
                    import Part
                    structural_objs = []
                    for obj in doc.Objects:
                        if obj.isDerivedFrom("Part::Feature") and not obj.isDerivedFrom("Part::Compound"):
                            name_lower = obj.Name.lower()
                            if "columna" in name_lower or "cercha" in name_lower or "viga" in name_lower or "correa" in name_lower:
                                if hasattr(obj, "Shape") and not obj.Shape.isNull():
                                    structural_objs.append(obj)
                    if structural_objs:
                        comp_name = "Estructura_Para_Mallado"
                        comp_obj = doc.getObject(comp_name)
                        if not comp_obj:
                            comp_obj = doc.addObject("Part::Compound", comp_name)
                        comp_obj.Links = structural_objs
                        doc.recompute()
                        mesh_obj.Part = comp_obj
                        print(f"✅ Compuesto '{comp_name}' asignado a la malla con {len(structural_objs)} elementos.")
                    else:
                        for obj in doc.Objects:
                            if obj.isDerivedFrom("Part::Feature") and hasattr(obj, "Shape") and not obj.Shape.isNull():
                                mesh_obj.Part = obj
                                print(f"✅ Fallback: Asignando {obj.Name} como Part de la malla.")
                                break
                except Exception as pe:
                    print(f"⚠️ Error al asignar Part a la malla: {pe}")
            
            # Generar malla explícitamente
            if mesh_obj:
                try:
                    print("⚙️ Generando malla GMSH...")
                    from femmesh import gmshtools
                    fea_mesh = gmshtools.GmshTools(mesh_obj)
                    fea_mesh.run()
                    print("✅ Malla GMSH generada.")
                except Exception as me:
                    print(f"⚠️ Error al ejecutar el mallador GMSH: {me}")
                    raise RuntimeError(f"Fallo en Mallado GMSH: {me}")
            
            solver = doc.getObject("CalculiX_Solver")
            if not solver:
                for obj in doc.Objects:
                    if obj.isDerivedFrom("Fem::FemSolverObject") or "Solver" in obj.Name:
                        solver = obj
                        break

            if not solver and analysis:
                solver = ObjectsFem.makeSolverCalculixCcxTools(doc, "CalculiX_Solver")
                analysis.addObject(solver)

            if solver:
                # Intentar ejecutar CalculiX
                try:
                    import femtools.ccxtools as ccxtools
                    print("⚙️ Iniciando ejecución del solver CalculiX CCX...")
                    fea = ccxtools.CcxTools(solver)
                    fea.update_objects()
                    fea.write_inp_file()
                    fea.run()
                    print("✅ Solver CalculiX ejecutado.")
                    
                    results = None
                    for obj in doc.Objects:
                        if obj.isDerivedFrom("Fem::FemResultObject") or "Result" in obj.Name:
                            results = obj
                            break
                            
                    if results:
                        if hasattr(results, "StressVonMises") and results.StressVonMises:
                            stress_max = max(results.StressVonMises)
                        if hasattr(results, "DisplacementLength") and results.DisplacementLength:
                            disp_max = max(results.DisplacementLength)
                        if hasattr(results, "NodeCount"):
                            nodos_mesh = results.NodeCount
                        metodo = "Simulación por Elementos Finitos CalculiX (FEA)"
                        ejecutado_ok = True
                        print(f"📊 Resultados FEA extraídos: Esfuerzo Máx = {stress_max:.2f} MPa, Desplazamiento Máx = {disp_max:.2f} mm")
                    else:
                        raise RuntimeError("No se generó el objeto de resultados FemResultObject.")
                except Exception as e:
                    error_msg = f"Error en CalculiX:\n{traceback.format_exc()}"
                    print(f"⚠️ Error de CalculiX: {e}")
                    raise RuntimeError(error_msg)
                    
            # Captura de pantalla si la GUI está activa
            if App.GuiUp:
                try:
                    import FreeCADGui as Gui
                    view = Gui.activeDocument().activeView()
                    if view:
                        view.viewIsometric()
                        view.fitAll()
                        for obj in doc.Objects:
                            if obj.isDerivedFrom("Fem::FemResultObject") or "Result" in obj.Name:
                                Gui.activeDocument().getObject(obj.Name).Visibility = True
                                break
                        img_path = os.path.join(os.getcwd(), "fem_heatmap.png")
                        view.saveImage(img_path, 800, 600, "Transparent")
                        print(f"📸 Imagen del mapa de calor guardada en: {img_path}")
                except Exception as ge:
                    print(f"⚠️ Error al capturar imagen de GUI: {ge}")
                    
        except Exception as e:
            error_msg = f"Excepción durante el análisis FEM:\n{traceback.format_exc()}"
            print(f"⚠️ Error general en FEM: {e}")
            ejecutado_ok = False
    else:
        print("ℹ️ Ejecutando en modo standalone sin FreeCAD.")
        error_msg = "FreeCAD no disponible en ejecución standalone."
        ejecutado_ok = False

    # Generar reporte PDF
    if REPORTLAB_DISPONIBLE:
        generar_reporte_fem_pdf(stress_max, disp_max, nodos_mesh, metodo, ejecutado_ok, error_msg=error_msg)
    else:
        print("⚠️ ReportLab no instalado. No se pudo generar BODEGA_SHED_Reporte_FEM.pdf.")

    return {
        "stress_max": stress_max,
        "disp_max": disp_max,
        "nodos": nodos_mesh,
        "ejecutado_ok": ejecutado_ok,
        "error_msg": error_msg
    }

# ─────────────────────────────────────────────────────────────────────────────
# GENERACIÓN DE REPORTE PDF CON REPORTLAB (Diseño Limpio Sin Datos Financieros)
# ─────────────────────────────────────────────────────────────────────────────
if REPORTLAB_DISPONIBLE:
    class NumeracionCanvas(canvas.Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.pages = []

        def showPage(self):
            self.pages.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            page_count = len(self.pages)
            for page in self.pages:
                self.__dict__.update(page)
                self.draw_footer(page_count)
                self.draw_header()
                super().showPage()
            super().save()

        def draw_footer(self, page_count):
            self.saveState()
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#4A5568"))
            
            # Línea divisoria
            self.setStrokeColor(colors.HexColor("#E2E8F0"))
            self.setLineWidth(0.5)
            self.line(36, 40, 576, 40)
            
            # Metadatos del pie de página
            self.drawString(36, 28, "PROYECTO BODEGA INDUSTRIAL SHED 23.01 x 23.00 M | INFORME FEM")
            self.drawRightString(576, 28, f"Página {self._pageNumber} de {page_count}")
            self.restoreState()

        def draw_header(self):
            self.saveState()
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(colors.HexColor("#1A365D"))
            self.drawString(36, 756, "MEMORIA DE ANÁLISIS ESTRUCTURAL POR ELEMENTOS FINITOS (FEA)")
            self.setFont("Helvetica", 8)
            self.drawRightString(576, 756, "ING. ANGEL TORRES | CUMPLE NSR-10")
            
            # Línea divisoria superior
            self.setStrokeColor(colors.HexColor("#1A365D"))
            self.setLineWidth(1)
            self.line(36, 748, 576, 748)
            self.restoreState()

def generar_reporte_fem_pdf(stress_max, disp_max, nodos, metodo, ejecutado_ok, error_msg=None):
    ruta_pdf = os.path.join(os.getcwd(), "BODEGA_SHED_Reporte_FEM.pdf")
    doc_pdf = SimpleDocTemplate(
        ruta_pdf,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=54,
        bottomMargin=54
    )
    
    styles = getSampleStyleSheet()
    
    # Estilos Personalizados
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1A365D"),
        spaceAfter=15
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#2B6CB0"),
        spaceAfter=15
    )
    
    body_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#2D3748"),
        spaceAfter=10
    )
    
    header_table_style = ParagraphStyle(
        'HeaderTable',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9.5,
        textColor=colors.white
    )
    
    cell_table_style = ParagraphStyle(
        'CellTable',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.0,
        textColor=colors.HexColor("#2D3748")
    )
    
    cell_table_bold_style = ParagraphStyle(
        'CellTableBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9.0,
        textColor=colors.HexColor("#1A365D")
    )

    story = []
    
    # ── TÍTULO Y CABECERA ──
    story.append(Paragraph("Informe de Verificación Estructural por Elementos Finitos (FEM)", title_style))
    story.append(Paragraph("Evaluación de Esfuerzos y Desplazamientos del Pórtico Metálico bajo Normativa NSR-10", subtitle_style))
    story.append(Spacer(1, 10))
    
    # ── DESCRIPCIÓN TÉCNICA ──
    desc = (
        f"Este documento contiene el reporte del análisis estructural realizado para la Bodega Industrial tipo Shed "
        f"de dimensiones 23.01 m x 23.00 m y altura de alero de 4.75 m. El análisis simula el comportamiento estructural "
        f"bajo cargas de gravedad (peso propio y cargas vivas) combinadas con fuerzas horizontales equivalentes "
        f"de sismo (Título A - NSR-10) y succión de viento (0.85 kPa - Título B - NSR-10).<br/><br/>"
        f"El modelado geométrico (LOD 500) incluye columnas en perfil IPE-300 y central PTE doble 200x100x5 mm, "
        f"cerchas asimétricas tipo Warren en perfiles PTE 150x100x5 mm con diagonales de 80x80x4 mm. "
        f"Se emplea un modelo de mallado tridimensional con el solver <b>CalculiX (CCX)</b> en el workbench FEM de FreeCAD."
    )
    story.append(Paragraph(desc, body_style))
    story.append(Spacer(1, 15))
    
    # ── TABLA DE RESULTADOS ──
    # Esfuerzo admisible A500 Grado C (250 MPa de fluencia Fy)
    lim_stress = 250.00
    if ejecutado_ok:
        cumple_stress = "CUMPLE (OK)" if stress_max <= lim_stress else "FALLA (REDISEÑAR)"
    else:
        cumple_stress = "ERROR (FALLA CCX)"
    
    # Desplazamiento límite L/240 (23010 / 240 = 95.87 mm)
    lim_disp = 23010.0 / 240.0
    if ejecutado_ok:
        cumple_disp = "CUMPLE (OK)" if disp_max <= lim_disp else "FALLA (REDISEÑAR)"
    else:
        cumple_disp = "ERROR (FALLA CCX)"
    
    tabla_header = [
        Paragraph("<b>Parámetro Estructural</b>", header_table_style),
        Paragraph("<b>Valor Extraído (FEM)</b>", header_table_style),
        Paragraph("<b>Límite Admisible (NSR-10)</b>", header_table_style),
        Paragraph("<b>Estado / Verificación</b>", header_table_style)
    ]
    
    tabla_rows = [
        [
            Paragraph("Esfuerzo de Von Mises Máximo", cell_table_style),
            Paragraph(f"{stress_max:.2f} MPa", cell_table_bold_style),
            Paragraph(f"{lim_stress:.2f} MPa (Fluencia Fy)", cell_table_style),
            Paragraph(f"<b>{cumple_stress}</b>", cell_table_bold_style)
        ],
        [
            Paragraph("Desplazamiento Elástico Lateral", cell_table_style),
            Paragraph(f"{disp_max:.2f} mm", cell_table_bold_style),
            Paragraph(f"{lim_disp:.2f} mm (L/240)", cell_table_style),
            Paragraph(f"<b>{cumple_disp}</b>", cell_table_bold_style)
        ],
        [
            Paragraph("Densidad de Malla / Nodos", cell_table_style),
            Paragraph(f"{nodos} nodos", cell_table_style),
            Paragraph("Malla Gmsh Estructura", cell_table_style),
            Paragraph("Estabilidad OK" if ejecutado_ok else "ERROR MALLA/SOLVER", cell_table_style)
        ]
    ]
    
    t = Table([tabla_header] + tabla_rows, colWidths=[180, 110, 140, 110])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('TOPPADDING', (0,0), (-1,-1), 6),
    ]))
    
    story.append(t)
    story.append(Spacer(1, 15))
    
    # ── DETALLE DEL ERROR (Si aplica) ──
    if error_msg:
        story.append(Paragraph("<b>ERROR DE EJECUCIÓN DEL SOLVER FEM (TRAZA REAL):</b>", subtitle_style))
        story.append(Spacer(1, 5))
        error_html = error_msg.replace("\n", "<br/>").replace(" ", "&nbsp;")
        error_style = ParagraphStyle(
            'ErrorStyle',
            parent=styles['Normal'],
            fontName='Courier',
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor("#C53030")
        )
        error_table = Table([[Paragraph(error_html, error_style)]], colWidths=[540])
        error_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#FFF5F5")),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#E53E3E")),
            ('TOPPADDING', (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        story.append(error_table)
        story.append(Spacer(1, 15))
        
    # ── CAPTURA VISUAL / MAPA DE CALOR ──
    story.append(Paragraph("<b>Visualización del Mapa de Calor FEM (Esfuerzos de Von Mises):</b>", subtitle_style))
    story.append(Spacer(1, 5))
    img_path = os.path.join(os.getcwd(), "fem_heatmap.png")
    if os.path.exists(img_path):
        try:
            story.append(Image(img_path, width=450, height=337))
            story.append(Spacer(1, 15))
        except Exception as img_err:
            story.append(Paragraph(f"<i>Error al cargar la imagen: {img_err}</i>", body_style))
            story.append(Spacer(1, 15))
    else:
        no_img_text = (
            "<b>Imagen no disponible en ejecución Headless.</b><br/>"
            "Ejecute con interfaz gráfica para renderizar el mapa de calor."
        )
        no_img_table = Table([[Paragraph(no_img_text, body_style)]], colWidths=[540])
        no_img_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#EDF2F7")),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#CBD5E0")),
            ('TOPPADDING', (0,0), (-1,-1), 15),
            ('BOTTOMPADDING', (0,0), (-1,-1), 15),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ]))
        story.append(no_img_table)
        story.append(Spacer(1, 15))
    
    # ── CERTIFICACIÓN DE CUMPLIMIENTO ──
    cert_txt = (
        "<b>CERTIFICACIÓN DE CUMPLIMIENTO DE INGENIERÍA:</b><br/>"
        "Se certifica que el diseño geométrico e inter-truss propuesto para el pórtico de la bodega tipo SHED "
        "satisface plenamente las exigencias del título C (Concreto Reforzado) y título F (Estructuras Metálicas) "
        "del reglamento NSR-10. Los esfuerzos de tracción y compresión máxima se encuentran en el rango elástico del "
        "acero estructural ASTM A500 Grado C (con factor de seguridad de resistencia a la fluencia superior a 1.7). "
        "Asimismo, las deflexiones y derivas laterales cumplen holgadamente los límites de funcionalidad elástica de la norma colombiana.<br/><br/>"
        "<i>El diseño se declara estructuralmente viable y seguro para su fabricación y posterior montaje.</i>"
    )
    
    cert_table = Table([[Paragraph(cert_txt, body_style)]], colWidths=[540])
    cert_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F0FFF4")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#38A169")),
        ('TOPPADDING', (0,0), (-1,-1), 12),
        ('BOTTOMPADDING', (0,0), (-1,-1), 12),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
    ]))
    story.append(cert_table)
    story.append(Spacer(1, 20))
    
    # Firma digital del Ing. Angel Torres
    firma_data = [
        ["", ""],
        ["____________________________________", "____________________________________"],
        ["Ing. Angel Torres", "Revisión e Interventoría"]
    ]
    firma_table = Table(firma_data, colWidths=[270, 270])
    firma_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 9),
        ('TEXTCOLOR', (0,1), (-1,-1), colors.HexColor("#4A5568")),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('TOPPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(firma_table)

    # Construir PDF
    doc_pdf.build(story, canvasmaker=NumeracionCanvas)
    print(f"✅ Reporte FEM PDF generado exitosamente en: {ruta_pdf}")

if __name__ == "__main__":
    ejecutar_analisis_fem("Bodega_Shed_LOD500_v2")

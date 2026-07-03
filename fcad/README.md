# BODEGA SHED 23×23 m — BIM LOD 400 + FEM + PLANOS
## Macro FreeCAD v1.1.1 — Autor: Ing. Angel Torres

> ⚠️ **ADVERTENCIA LEGAL:** Este conjunto de archivos es un **BOSQUEJO** de
> modelado paramétrico. **NO constituye un documento oficial de ingeniería.**
> Requiere verificación, ajuste de parámetros locales y firma de un
> **Ingeniero Estructural certificado** antes de ser utilizado en obra.
> Normas: NSR-10 (Colombia) · AISC 360 · AWS D1.1/D1.8

---

## 📁 Estructura de archivos

```
fcad/
├── BODEGA_SHED_BIM_FEM_v1_1_1.py       ← MACRO PRINCIPAL (FreeCAD)
├── BODEGA_SHED_Modulos_Avanzados.py    ← CÁLCULOS AVANZADOS (standalone)
├── README.md                           ← Este archivo
└── reportes/                           ← Reportes generados
    ├── MA01_Memoria_Calculo_Secciones.txt
    ├── MA02_Cuadro_Soldaduras.txt
    ├── MA03_Esbeltez_KL_r.txt
    ├── MA04_Placa_Base_Thornton.txt
    ├── MA05_Pernos_A325M.txt
    ├── MA06_Analisis_Sismico.txt
    ├── MA07_Verificacion_PDelta.txt
    ├── MA08_Presupuesto_Materiales.txt
    ├── MA09_Plan_Fases_Montaje.txt
    ├── MA10_Protocolo_END_QC.txt
    ├── MA11_Ponding_Check.txt
    ├── MA12_Diseno_Correa_CZ.txt
    ├── MA14_Nodo_T_PTE.txt
    └── BODEGA_SHED_Modulos_Avanzados_COMPLETO.txt
```

---

## 🚀 Cómo ejecutar en FreeCAD

### Requisitos
- **FreeCAD ≥ 0.20** (recomendado FreeCAD 1.0)
- Workbenches activos: `Part`, `Arch`, `FEM`, `TechDraw`
- Solver CalculiX (ccx) instalado para análisis FEM

### Pasos

1. Abrir FreeCAD
2. Menú → **Macro → Macros...**
3. Click en **"Importar"** → seleccionar `BODEGA_SHED_BIM_FEM_v1_1_1.py`
4. Click en **"Ejecutar"**
5. Esperar ~2–5 min según la potencia del equipo
6. El modelo 3D aparecerá en vista isométrica automáticamente

### Archivos generados por FreeCAD
| Archivo | Descripción |
|---------|-------------|
| `BODEGA_SHED_BIM_LOD400.ifc` | Modelo BIM exportado (Open BIM) |
| `BODEGA_SHED_BIM_LOD400.step` | Geometría 3D (CAD/CAM) |
| `BODEGA_SHED_Reporte_Estructural.txt` | Memoria de cálculo LRFD |
| `BODEGA_SHED_BOM_LOD400.txt` | Tabla de materiales LOD 400 |
| `BODEGA_SHED_Tornilleria.txt` | Despiece tornillería |
| `BODEGA_SHED_Informe_BIM_FEM.html` | Informe completo (abrir en navegador) |

---

## 🧮 Módulos del Macro Principal (`v1.1.1`)

| Módulo | Contenido |
|--------|-----------|
| M-01 | Parámetros globales del proyecto y materiales |
| M-02 | Geometría nodal (ejes, cotas altimétricas) |
| M-03/04 | Columnas BIM — PTE Doble 200×100×5 mm |
| M-05 | Cerchas Shed tipo Pratt (11.5 m) |
| M-06 | Vigas de amarre longitudinales (160×40×4) |
| M-07 | Correas de cubierta (sep. 1500 mm) |
| M-08 | Arriostramientos — Cruces de San Andrés |
| M-09 | Placas base y pernos de anclaje |
| M-10 | Cimentación (zapatas + pedestales + vigas) |
| M-11 | Pasarela metálica de mantenimiento |
| M-12 | BOM — Tabla de materiales LOD 400 (22 ítems) |
| M-13 | Tornillería estructural (6 tipos de pernos) |
| M-14 | Grupos BIM, metadatos IFC, hoja de proyecto |
| M-15/16 | Análisis FEM — malla GMSH, materiales, cargas |
| M-17 | Solver CalculiX — ejecución y post-proceso |
| M-18 | Planos TechDraw (P-01 a P-05) |
| M-19 | Exportación IFC, STEP, TXT |
| M-20 | Informe HTML interactivo completo |

---

## 📐 Módulos Avanzados (`BODEGA_SHED_Modulos_Avanzados.py`)

Ejecutable **sin FreeCAD** desde terminal:
```bash
python3 BODEGA_SHED_Modulos_Avanzados.py ./reportes
```

| Módulo | Contenido |
|--------|-----------|
| MA-01 | Memoria de cálculo extendida — propiedades secciones |
| MA-02 | Cuadro de soldaduras AWS D1.1 por unión (10 tipos) |
| MA-03 | Verificación esbeltez KL/r — todos los miembros |
| MA-04 | Diseño placa base método Thornton (AISC DG1) |
| MA-05 | Verificación pernos A325M (cortante, aplastamiento, tracción) |
| MA-06 | Análisis sísmico FLE — NSR-10 Título A |
| MA-07 | Verificación efectos P-Δ por pórtico |
| MA-08 | Presupuesto estimado de materiales (COP) |
| MA-09 | Plan de fases de montaje — 11 fases, ~31 días |
| MA-10 | Protocolo QA/QC — Ensayos No Destructivos |
| MA-11 | Verificación empozamiento (ponding) NSR-10 F.2.11.2 |
| MA-12 | Diseño correa C/Z (AISI S100) |
| MA-14 | Verificación nodo T-PTE (punzonamiento, fluencia local) |

---

## 🏗️ Descripción del Proyecto

### Geometría
| Parámetro | Valor |
|-----------|-------|
| Área total | 23.0 × 23.0 m = 529 m² |
| Sistema cubierta | Shed (diente de sierra) |
| Luz fraccionada | 2 × 11.5 m (columna central Eje B) |
| Pórticos | 5 und. separados 5.75 m |
| Z Alero | 5.00 m |
| Z Valle Shed | 7.75 m |
| Z Cumbrera Monitor | 9.75 m |
| Pendiente cubierta | 10% (> mín. 2% NSR-10) |

### Materiales principales
| Elemento | Material | Fy (MPa) |
|----------|---------|----------|
| Columnas PTE Doble | ASTM A500 Gr. C | 315 |
| Cuerdas/Celosía cerchas | ASTM A500 Gr. C | 315 |
| Platinas/Gussets | ASTM A572 Gr. 50 | 345 |
| Pernos nodos | ASTM A325M | 635 |
| Anclajes pedestal | ASTM F1554 Gr. 55 | 380 |
| Concreto cimentación | f'c = 21 MPa | — |
| Refuerzo concreto | ASTM A706 | 420 |

### Verificaciones LRFD realizadas
- ✅ Compacidad b/t → Sección **No Esbelta** (Q=1.0)
- ✅ Pandeo flexional KL/r ≤ 200 → φPn calculado
- ✅ Resistencia a tracción (fluencia + fractura)
- ✅ Block Shear gussets ASTM A572 Gr. 50
- ✅ Placa base (aplastamiento, flexión, Thornton)
- ✅ Pernos A325M (DC Clase B μ=0.50, Turn-of-Nut)
- ✅ Análisis sísmico FLE NSR-10 Título A
- ✅ Efectos P-Δ (Qi ≤ 0.30)
- ✅ Deflexión L/240 — NSR-10 F.2.12
- ✅ Ponding (empozamiento) — NSR-10 F.2.11.2
- ✅ Irregularidad Tipo 3P — Diafragma flexible Eje B

---

## 📋 Planos requeridos

| # | Plano | Escala |
|---|-------|--------|
| P-01 | Planta de cimentación y ejes | 1:75 |
| P-02 | Pórtico tipo transversal Shed | 1:50 |
| P-03 | Elevación longitudinal | 1:75 |
| P-04 | Detalle nodo maestro central Eje B | 1:10 |
| P-05 | Detalles tornillería y soldaduras | 1:5 |
| P-06 | Planta cubierta — correas y arriostramientos | 1:75 |
| P-07 | Pasarela metálica de mantenimiento | 1:25 |

---

## ⚠️ Alertas normativas (NSR-10)

| Condición | Estado |
|-----------|--------|
| Irregularidad Planta Tipo 3P | ⚠️ **PRESENTE** — Diafragma flexible/semi-rígido |
| Viga colectora (strut) Eje B | 🔴 **REQUERIDA** — recoge cortante sísmico |
| Clasificación viento | ⚠️ **Edificio Parcialmente Cerrado** — GCpi=±0.55 |
| Empozamiento (ponding) | ✅ Pendiente 10% > 2% mín. |
| Efectos P-Δ | Verificar Qi ≤ 0.30 con cargas reales |

---

## 🔩 Soldaduras críticas (AWS D1.1/D1.8)

| ID | Unión | Tipo | NDT |
|----|-------|------|-----|
| SW-01 | Columna doble longitudinal | Flare-Bevel continua E70XX | UT 100% + MT 100% |
| SW-02 | Cuerda inferior — empalme taller | CJP Ranura-V | UT 100% |
| SW-03 | Gussets a columna | Filete perimetral 6 mm | MT 100% zona k |
| SW-07 | Placa base a columna | CJP Ranura-K | UT 100% + MT 100% |

---

## 📞 Contacto y responsabilidad

**Modelo generado por:** Ing. Angel Torres  
**Versión macro:** 1.1.1  
**Fecha:** 2026-07-01  
**Normas:** NSR-10 · AISC 360 · AWS D1.1 · AWS D1.8 · ASTM A500/A572/A325M/F1554

> Este documento y los archivos adjuntos representan un **bosquejo técnico de
> referencia** elaborado con parámetros típicos colombianos. Los valores de
> aceleraciones sísmicas (Aa, Av), velocidad de viento (V), capacidad portante
> del suelo (σ_adm) y otros parámetros locales **DEBEN ser actualizados** según
> el estudio de microzonificación sísmica, el estudio de suelos y las
> condiciones específicas del predio antes de su uso en ingeniería de detalle.

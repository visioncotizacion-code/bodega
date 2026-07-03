# -*- coding: utf-8 -*-
# =============================================================================
#  MÓDULOS AVANZADOS – BODEGA SHED 23×23 m – COMPLEMENTO MACRO v1.1.1
#  Autor   : Ing. Angel Torres
#  Fecha   : 2026-07-01
#  Versión : 1.1.1 – Extensión: cálculo detallado, soldaduras, sismo, fases
#
#  ADVERTENCIA LEGAL:
#  BOSQUEJO – NO ES UN DOCUMENTO OFICIAL DE INGENIERÍA.
#  Requiere verificación y firma de Ingeniero Estructural certificado.
# =============================================================================

"""
MÓDULOS AVANZADOS – EXTENSIÓN DEL MACRO BIM/FEM
================================================
  MA-01  Memoria de cálculo extendida por elemento
  MA-02  Cuadro de soldaduras AWS D1.1 por unión
  MA-03  Verificación de esbeltez KL/r por cada miembro
  MA-04  Diseño de placa base (método de Thornton)
  MA-05  Verificación de pernos A325M (cortante + aplastamiento)
  MA-06  Análisis sísmico simplificado (Fuerza Equivalente NSR-10)
  MA-07  Verificación P-Delta por pórtico
  MA-08  Presupuesto estimado de materiales (peso → costo)
  MA-09  Fases de montaje (secuencia constructiva)
  MA-10  Log de calidad QA/QC (END – UT/MT/LP)
  MA-11  Verificación de empozamiento (ponding check NSR-10 F.2.11.2)
  MA-12  Diseño correa C/Z (flexión simple, deflexión, pandeo LT)
  MA-13  Exportación CSV completa BOM + soldaduras + pernos
  MA-14  Verificación nodo T-PTE (punzonamiento, fluencia local)
"""

import math
import csv
import io
import os
import datetime

# ─────────────────────────────────────────────────────────────────────────────
# CONSTANTES GLOBALES (compatibles con ProyectoConfig del macro principal)
# ─────────────────────────────────────────────────────────────────────────────
E_ACERO   = 200_000.0   # MPa
FY_A500C  =     315.0   # MPa – PTE columnas/cerchas
FU_A500C  =     427.0   # MPa
FY_A572   =     345.0   # MPa – platinas/gussets
FU_A572   =     450.0   # MPa
FC_CONC   =      21.0   # MPa
PHI_C     =       0.90
PHI_T     =       0.90
PHI_T_F   =       0.75
PHI_V     =       0.75
PHI_BEAR  =       0.75
RHO_ACERO =    7850.0   # kg/m³

AUTOR           = "Ing. Angel Torres"
VERSION         = "1.1.1"
ADVERTENCIA     = (
    "BOSQUEJO – NO ES DOCUMENTO OFICIAL. "
    "Requiere verificación de Ingeniero Estructural certificado."
)

# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-01  MEMORIA DE CÁLCULO EXTENDIDA POR ELEMENTO
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class MemoriaCalculo:
    """
    Genera la memoria de cálculo detallada para cada tipo de elemento
    estructural de la Bodega Shed 23×23 m.
    NSR-10 Título F + AISC 360.
    """

    # ── Secciones transversales (propiedades analíticas) ──────────────────────

    @staticmethod
    def pte_rect_props(H, B, t_nom):
        """
        Propiedades de un PTE rectangular con t_diseño = 0.93×t_nom.
        H = dimensión mayor (mm), B = dimensión menor (mm).
        Retorna dict con todas las propiedades.
        """
        t  = 0.93 * t_nom
        A  = H * B - (H - 2*t) * (B - 2*t)
        # Inercias
        Ix = (B * H**3 - (B - 2*t) * (H - 2*t)**3) / 12
        Iy = (H * B**3 - (H - 2*t) * (B - 2*t)**3) / 12
        # Módulos elásticos
        Sx = Ix / (H / 2)
        Sy = Iy / (B / 2)
        # Módulos plásticos (aproximados para tubo rectangular)
        Zx = (B*H**2/4) - ((B-2*t)*(H-2*t)**2/4)
        Zy = (H*B**2/4) - ((H-2*t)*(B-2*t)**2/4)
        # Radios de giro
        rx = math.sqrt(Ix / A)
        ry = math.sqrt(Iy / A)
        # Constante de torsión (aproximada St. Venant)
        Am  = (H - t) * (B - t)       # Área media
        Pm  = 2 * ((H - t) + (B - t)) # Perímetro medio
        J   = 4 * Am**2 * t / Pm
        # Constante de alabeo (PTE → Cw ≈ 0 tubo cerrado)
        Cw  = 0.0
        # Relaciones b/t
        b_libre_H = H - 3*t
        b_libre_B = B - 3*t
        bt_H = b_libre_H / t
        bt_B = b_libre_B / t
        lambda_r = 1.40 * math.sqrt(E_ACERO / FY_A500C)
        compacto_H = bt_H <= lambda_r
        compacto_B = bt_B <= lambda_r

        return {
            "H_mm": H, "B_mm": B, "t_nom_mm": t_nom, "t_dis_mm": round(t, 3),
            "A_mm2"  : round(A, 1),
            "Ix_mm4" : round(Ix, 0),  "Iy_mm4" : round(Iy, 0),
            "Sx_mm3" : round(Sx, 1),  "Sy_mm3" : round(Sy, 1),
            "Zx_mm3" : round(Zx, 1),  "Zy_mm3" : round(Zy, 1),
            "rx_mm"  : round(rx, 2),  "ry_mm"  : round(ry, 2),
            "r_min"  : round(min(rx, ry), 2),
            "J_mm4"  : round(J, 0),   "Cw_mm6" : Cw,
            "bt_cara_H": round(bt_H, 2), "bt_cara_B": round(bt_B, 2),
            "lambda_r" : round(lambda_r, 2),
            "compacto_H": compacto_H, "compacto_B": compacto_B,
        }

    @staticmethod
    def doble_pte_props(H, B, t_nom):
        """
        Propiedades sección compuesta doble PTE (H×B×t), unidas por cara H.
        Sección resultante: H × 2B (con tabique central al unir por cara H).
        """
        t   = 0.93 * t_nom
        # Área individual
        A1  = H*B - (H - 2*t)*(B - 2*t)
        Ag  = 2 * A1
        # Inercia individual respecto a su propio centroide
        Ix1 = (B*H**3 - (B-2*t)*(H-2*t)**3) / 12
        Iy1 = (H*B**3 - (H-2*t)*(B-2*t)**3) / 12
        # Al unir por cara H, los tubos quedan separados d=B en centros
        d   = B / 2    # distancia centroide-individual a centroide-global
        Ix  = 2 * Ix1
        Iy  = 2 * (Iy1 + A1 * d**2)
        rx  = math.sqrt(Ix / Ag)
        ry  = math.sqrt(Iy / Ag)
        # Módulos
        Sx  = Ix / (H / 2)
        Sy  = Iy / B           # distancia extrema = B
        Zx  = 2 * (B*H**2/4 - (B-2*t)*(H-2*t)**2/4)
        Zy  = 2 * (H*B**2/4 - (H-2*t)*(B-2*t)**2/4 + A1*d)
        return {
            "seccion"  : f"PTE Doble {H}×{B}×{t_nom} mm → {H}×{2*B} mm (tabique)",
            "Ag_mm2"   : round(Ag, 1),
            "Ix_mm4"   : round(Ix, 0),   "Iy_mm4"   : round(Iy, 0),
            "Sx_mm3"   : round(Sx, 1),   "Sy_mm3"   : round(Sy, 1),
            "Zx_mm3"   : round(Zx, 1),   "Zy_mm3"   : round(Zy, 1),
            "rx_mm"    : round(rx, 2),    "ry_mm"    : round(ry, 2),
            "r_min_mm" : round(min(rx, ry), 2),
            "d_cent_mm": d,
        }

    @staticmethod
    def pandeo_compresion(A_mm2, r_min, KL_mm, Fy=FY_A500C, Q=1.0):
        """
        Verificación pandeo flexional AISC 360 / NSR-10 F.2.5.
        Retorna dict con todos los valores intermedios y la capacidad φPn.
        """
        KL_r  = KL_mm / r_min
        Fe    = math.pi**2 * E_ACERO / KL_r**2
        lim   = 4.71 * math.sqrt(E_ACERO / (Q * Fy))
        if KL_r <= lim:
            Fcr = Q * (0.658 ** (Q * Fy / Fe)) * Fy
            modo = "Inelástico"
        else:
            Fcr = 0.877 * Fe
            modo = "Elástico"
        Pn     = Fcr * A_mm2
        phi_Pn = PHI_C * Pn
        DCR    = None  # Demand/Capacity Ratio – requiere Pu externo
        return {
            "KL_mm"    : KL_mm,   "r_min_mm" : round(r_min, 2),
            "KL/r"     : round(KL_r, 2),
            "Fe_MPa"   : round(Fe, 1),
            "Fcr_MPa"  : round(Fcr, 1),
            "Pn_kN"    : round(Pn / 1000, 2),
            "φPn_kN"   : round(phi_Pn / 1000, 2),
            "modo"     : modo,
            "KL/r_lim" : round(lim, 2),
            "Q_factor" : Q,
            "OK_esbeltez": KL_r <= 200,
        }

    @staticmethod
    def flexion_momento(Zx_mm3, Sx_mm3, Iy_mm4, J_mm4, A_mm2,
                        Lb_mm, Fy=FY_A500C, Cw_mm6=0.0):
        """
        Resistencia a flexión AISC 360 F7 (Tubo rectangular).
        Lb = longitud no arriostrada entre soportes laterales.
        """
        E  = E_ACERO
        Mp = Fy * Zx_mm3           # Momento plástico
        My = Fy * Sx_mm3           # Momento fluencia
        # Para PTE cerrado: pandeo lateral-torsional no es crítico si Lb pequeño
        # Simplificación conservadora: φMn = φ × Mp para secciones compactas
        phi_Mn = 0.90 * Mp
        # Verificación de pandeo lateral-torsional (aproximado)
        # Para tubos: Lp = 1.76 × ry × √(E/Fy)
        ry  = math.sqrt(Iy_mm4 / A_mm2)
        Lp  = 1.76 * ry * math.sqrt(E / Fy)
        Lr  = None   # PTE cerrado → Lr muy grande (no controla)
        if Lb_mm <= Lp:
            estado_PLT = "Sin PLT (Lb ≤ Lp)"
        else:
            estado_PLT = f"⚠ Verificar PLT (Lb={Lb_mm} > Lp={Lp:.0f} mm)"
        return {
            "Mp_kNm"    : round(Mp / 1e6, 2),
            "My_kNm"    : round(My / 1e6, 2),
            "φMn_kNm"   : round(phi_Mn / 1e6, 2),
            "Lp_mm"     : round(Lp, 1),
            "Lb_mm"     : Lb_mm,
            "estado_PLT": estado_PLT,
        }

    @staticmethod
    def traccion_pura(A_bruta_mm2, A_neta_eff_mm2=None, Fy=FY_A500C, Fu=FU_A500C):
        """
        Resistencia a tracción AISC 360 D2 / NSR-10 F.2.4.
        """
        if A_neta_eff_mm2 is None:
            A_neta_eff_mm2 = 0.85 * A_bruta_mm2   # Shear lag U ≈ 0.85 conservador
        Rn_fluencia  = PHI_T   * Fy * A_bruta_mm2
        Rn_fractura  = PHI_T_F * Fu * A_neta_eff_mm2
        phi_Pn       = min(Rn_fluencia, Rn_fractura)
        governa      = "Fluencia" if Rn_fluencia < Rn_fractura else "Fractura"
        return {
            "Ag_mm2"     : A_bruta_mm2,
            "Ae_mm2"     : round(A_neta_eff_mm2, 1),
            "φPn_fluencia_kN": round(Rn_fluencia / 1000, 2),
            "φPn_fractura_kN": round(Rn_fractura / 1000, 2),
            "φPn_diseno_kN"  : round(phi_Pn / 1000, 2),
            "governa"    : governa,
        }

    @staticmethod
    def cortante_puro(Aw_mm2, Fy=FY_A500C):
        """Resistencia al cortante directo NSR-10 F.2.6 (AISC G2)."""
        phi_Vn = 0.90 * 0.6 * Fy * Aw_mm2
        return {
            "Aw_mm2"   : Aw_mm2,
            "φVn_kN"   : round(phi_Vn / 1000, 2),
        }

    def generar_tabla_secciones(self):
        """
        Genera la tabla completa de propiedades de todas las secciones
        del proyecto.
        """
        secciones = [
            ("Col.Central/Perimetral – PTE Doble 200×100×5",
             self.doble_pte_props(200, 100, 5.0)),
            ("Cuerda Cercha – PTE 80×40×3",
             self.pte_rect_props(80, 40, 3.0)),
            ("Celosía – PTE 40×40×2.5",
             self.pte_rect_props(40, 40, 2.5)),
            ("Puntal Long. – PTE 160×40×4",
             self.pte_rect_props(160, 40, 4.0)),
            ("Paral Persiana – PTE 150×50×3",
             self.pte_rect_props(150, 50, 3.0)),
        ]
        return secciones

    def generar_reporte(self):
        lineas = []
        lineas.append("=" * 100)
        lineas.append("  MA-01  MEMORIA DE CÁLCULO EXTENDIDA – PROPIEDADES DE SECCIONES")
        lineas.append(f"  {ADVERTENCIA}")
        lineas.append("=" * 100)

        for nombre, props in self.generar_tabla_secciones():
            lineas.append(f"\n{'─'*80}")
            lineas.append(f"  SECCIÓN: {nombre}")
            lineas.append(f"{'─'*80}")
            for k, v in props.items():
                lineas.append(f"  {k:<25} = {v}")

        # Verificaciones de pandeo para columnas
        lineas.append(f"\n{'═'*80}")
        lineas.append("  VERIFICACIÓN PANDEO FLEXIONAL – NSR-10 F.2.5 / AISC 360 E3")
        lineas.append(f"{'═'*80}")

        col_double = self.doble_pte_props(200, 100, 5.0)

        casos = [
            ("Columna Perimetral – KL = 1.0×5000 mm", 5000, col_double["r_min_mm"], col_double["Ag_mm2"]),
            ("Columna Central    – KL = 1.0×7750 mm", 7750, col_double["r_min_mm"], col_double["Ag_mm2"]),
            ("Cuerda Cercha CS  – KL = 1.0×1500 mm",  1500, self.pte_rect_props(80,40,3.0)["r_min"], self.pte_rect_props(80,40,3.0)["A_mm2"]),
            ("Diagonal Celosía  – KL = 0.5×1200 mm",   600, self.pte_rect_props(40,40,2.5)["r_min"], self.pte_rect_props(40,40,2.5)["A_mm2"]),
            ("Puntal Long.      – KL = 1.0×5750 mm",  5750, self.pte_rect_props(160,40,4.0)["r_min"], self.pte_rect_props(160,40,4.0)["A_mm2"]),
        ]

        for desc, KL, r, A in casos:
            p = self.pandeo_compresion(A, r, KL)
            ok_str = "✅ OK" if p["OK_esbeltez"] else "❌ SUPERA 200"
            lineas.append(f"\n  [{desc}]")
            for k, v in p.items():
                lineas.append(f"    {k:<20} = {v}")
            lineas.append(f"    ESBELTEZ           : {ok_str}")

        # Flexión cuerdas superiores
        lineas.append(f"\n{'═'*80}")
        lineas.append("  VERIFICACIÓN FLEXIÓN – CUERDA SUPERIOR (FLEXOCOMPRESIÓN)")
        lineas.append(f"{'═'*80}")
        cs = self.pte_rect_props(80, 40, 3.0)
        fl = self.flexion_momento(
            cs["Zx_mm3"], cs["Sx_mm3"], cs["Iy_mm4"], cs["J_mm4"],
            cs["A_mm2"], Lb_mm=1500
        )
        for k, v in fl.items():
            lineas.append(f"  {k:<25} = {v}")

        # Tracción cuerdas inferiores
        lineas.append(f"\n{'═'*80}")
        lineas.append("  VERIFICACIÓN TRACCIÓN – CUERDA INFERIOR (TRACCIÓN PURA)")
        lineas.append(f"{'═'*80}")
        tr = self.traccion_pura(cs["A_mm2"])
        for k, v in tr.items():
            lineas.append(f"  {k:<30} = {v}")

        lineas.append("\n" + "=" * 100)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-02  CUADRO DE SOLDADURAS AWS D1.1 POR UNIÓN
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class CuadroSoldaduras:
    """
    Cuadro completo de soldaduras para todos los nodos y uniones de la bodega.
    Referencia: AWS D1.1 / AWS D1.8 / NSR-10 F.2.13.
    """

    SOLDADURAS = [
        # (ID, Unión, Tipo_soldadura, Proceso, Electrodo, Tamaño_mm,
        #  Longitud_ref, NDT, Clasificación, Notas_criticas)
        (
            "SW-01",
            "Columna Doble – Junta longitudinal tubo A↔B",
            "Flare-Bevel Groove (Bisel Acampanado continuo)",
            "SMAW / FCAW",
            "E7018 / E70T-1",
            "t_efectiva ≥ 5/16\" (7.9 mm)",
            "L = longitud columna: 5000 mm (peri.) / 7750 mm (cent.)",
            "UT 100% + MT 100%",
            "SDC – Demanda Crítica (AWS D1.8)",
            "Continua – PROHIBIDA intermitente. Precalentamiento T>10°C. CVN≥27J@-29°C"
        ),
        (
            "SW-02",
            "Cuerda Inferior Cercha – Empalme longitudinal de taller",
            "CJP – Complete Joint Penetration (Ranura V)",
            "SMAW / GMAW",
            "E7018 / ER70S-6",
            "Penetración completa",
            "Por proyecto – según corte de barras",
            "UT 100%",
            "SDC – Demanda Crítica",
            "Ensayo radiografía o UT antes de montaje. Limpieza de raíz."
        ),
        (
            "SW-03",
            "Gusset (Cartela) a Columna Doble – Conexión nodo maestro",
            "Filete perimetral continuo (4 lados del gusset)",
            "SMAW / FCAW",
            "E7018 / E70T-1",
            "6 mm (a ≥ 3 mm; calculado: 5–6 mm por block shear)",
            "Perímetro cartela – variable por nodo",
            "MT 100% zona k / MT 25% resto",
            "SDC – Alta demanda",
            "Bisel en esquinas de cartela r≥10 mm. Sin entalladuras."
        ),
        (
            "SW-04",
            "Cuerda Superior a Nodo (boca de pescado)",
            "Filete completo en contacto (soldadura en bisel acampanado)",
            "SMAW / FCAW",
            "E7018 / E70T-5",
            "t_pared = 3 mm → filete 3 mm mín.",
            "Perimetral en corte boca de pescado",
            "MT 25%",
            "No-SDC – Alta inspección",
            "Corte CNC/Láser para precisión ≤0.5 mm en boca de pescado"
        ),
        (
            "SW-05",
            "Diagonales/Montantes a Cuerdas (nodo Pratt)",
            "Filete perimetral boca de pescado",
            "SMAW / FCAW",
            "E7018 / E70T-1",
            "t_pared = 2.5 mm → filete 2.5–3 mm",
            "4 lados del tubo en intersección",
            "VT 100% (visual)",
            "No-SDC",
            "Ejes neutros convergentes en nudo. Tolerancia ±1 mm en boca de pescado"
        ),
        (
            "SW-06",
            "Puntal Longitudinal a Cercha (conexión T – PTE a PTE)",
            "Filete completo perimetral",
            "SMAW",
            "E7018",
            "4 mm (dimensión mayor: 160 mm → t=4 mm → filete≥4 mm)",
            "Perímetro del tubo 160×40 mm",
            "MT 25%",
            "No-SDC",
            "Conexión exacta en nudo. Verificar fluencia local pared (φ=0.95)"
        ),
        (
            "SW-07",
            "Placa Base a Columna Doble (taller)",
            "CJP – Ranura en K o V en cuatro lados",
            "SMAW",
            "E7018",
            "Penetración completa",
            "Perímetro columna 200×200 mm",
            "UT 100% + MT 100%",
            "SDC – Alta demanda (Momento + Axial)",
            "Placa base ASTM A572 Gr.50. Inspección final antes de despacho"
        ),
        (
            "SW-08",
            "Arandela de Ajuste a Placa Base (campo)",
            "Filete continuo",
            "SMAW",
            "E7018",
            "8 mm (según espesor arandela F844)",
            "Perímetro arandela 100×100 mm aprox.",
            "VT 100%",
            "No-SDC – Campo (Field Weld)",
            "Solo después de aplomar columna con Estación Total. Sin pintura 50 mm"
        ),
        (
            "SW-09",
            "Correa C/Z a Cordón Superior Cercha (clip soldado)",
            "Filete en dos lados del clip",
            "SMAW / GMAW",
            "E6013 / ER70S-6",
            "3 mm",
            "50 mm por lado del clip",
            "VT 100%",
            "Secundaria",
            "Clip galvanizado. Verificar compatibilidad metalúrgica soldadura/zinc"
        ),
        (
            "SW-10",
            "Parales pasarela a Viga de Amarre",
            "Filete en 4 lados del paral 40×40",
            "SMAW",
            "E6013",
            "3 mm",
            "Perímetro paral 40×40 mm",
            "VT 100%",
            "Secundaria",
            "Paral opcional desmontable: platina pernada si se requiere acceso"
        ),
    ]

    @staticmethod
    def calcular_filete(t_min_pieza_mm, Fu_MPa=480.0, cortante_kN=None):
        """
        Calcula tamaño mínimo y resistencia de soldadura de filete.
        AISC 360 J2 / AWS D1.1.
        t_min_pieza = espesor del elemento más delgado.
        """
        # Tamaño mínimo por tabla J2.4 AISC
        if t_min_pieza_mm <= 6.4:
            w_min = 3.0
        elif t_min_pieza_mm <= 12.7:
            w_min = 4.0
        elif t_min_pieza_mm <= 19.0:
            w_min = 5.0
        else:
            w_min = 6.0

        # Tamaño máximo (para evitar quemado de esquinas)
        w_max = max(t_min_pieza_mm - 1.6, 3.0)

        # Resistencia nominal por unidad de longitud (AISC J2.4)
        # φRn = φ × 0.60 × Fexx × te  (te = 0.707 × w)
        if cortante_kN is None:
            Fexx = Fu_MPa
            te   = 0.707 * w_min
            phi_Rn_mm = 0.75 * 0.60 * Fexx * te   # N/mm
        else:
            # Tamaño requerido para cortante dado
            Fexx = Fu_MPa
            phi_Rn_req = cortante_kN * 1000        # N
            te_req = phi_Rn_req / (0.75 * 0.60 * Fexx * 100)  # mm (L=100 mm)
            w_min  = max(w_min, te_req / 0.707)
            te     = 0.707 * w_min
            phi_Rn_mm = 0.75 * 0.60 * Fexx * te

        return {
            "w_min_mm"    : round(w_min, 1),
            "w_max_mm"    : round(w_max, 1),
            "te_mm"       : round(0.707 * w_min, 2),
            "φRn_N/mm"    : round(phi_Rn_mm, 1),
            "φRn_kN/m"    : round(phi_Rn_mm, 2),
        }

    def generar_cuadro_texto(self):
        lineas = []
        lineas.append("=" * 130)
        lineas.append("  MA-02  CUADRO DE SOLDADURAS – AWS D1.1 / D1.8 / NSR-10 F.2.13")
        lineas.append(f"  {ADVERTENCIA}")
        lineas.append("=" * 130)
        fmt = (f"{'ID':<6}  {'UNIÓN':<42}  {'TIPO':<38}  {'PROCESO':<10}  "
               f"{'ELECTRODO':<12}  {'TAMAÑO':<22}  {'NDT':<22}  CLASE")
        lineas.append(fmt)
        lineas.append("─" * 200)

        for (sid, union, tipo, proceso, electrodo, tam, long,
             ndt, clasif, notas) in self.SOLDADURAS:
            lineas.append(
                f"{sid:<6}  {union:<42}  {tipo:<38}  {proceso:<10}  "
                f"{electrodo:<12}  {tam:<22}  {ndt:<22}  {clasif}"
            )
            lineas.append(f"       NOTAS: {notas}")
            lineas.append("")

        # Tabla de cálculo de filetes típicos
        lineas.append(f"\n{'═'*80}")
        lineas.append("  CÁLCULO DE FILETES TÍPICOS (AISC 360 J2.4 – Fexx=480 MPa)")
        lineas.append(f"{'═'*80}")
        for t_pieza in [2.5, 3.0, 4.0, 5.0, 9.5, 16.0]:
            res = self.calcular_filete(t_pieza)
            lineas.append(
                f"  t_pieza={t_pieza:5.1f} mm  →  "
                f"w_min={res['w_min_mm']} mm  |  "
                f"w_max={res['w_max_mm']} mm  |  "
                f"φRn={res['φRn_N/mm']} N/mm"
            )

        lineas.append("=" * 130)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-03  VERIFICACIÓN DE ESBELTEZ KL/r POR MIEMBRO
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class VerificacionEsbeltez:
    """
    Tabla completa de verificación de esbeltez KL/r para todos los
    miembros de la estructura.
    Límites NSR-10 F.2.5: compresión KL/r ≤ 200 | tensión recomendado ≤ 300.
    """

    MIEMBROS = [
        # (Elemento, Seccion, K, L_mm, r_min_mm, tipo, lim_KLr)
        ("Columna Central",        "PTE D 200×100×5", 1.0, 7750, None, "Compresión", 200),
        ("Columna Perimetral",     "PTE D 200×100×5", 1.0, 5000, None, "Compresión", 200),
        ("Cuerda Superior Cercha", "PTE 80×40×3",     1.0, 1437, None, "Comp+Flex",  200),
        ("Cuerda Inferior Cercha", "PTE 80×40×3",     1.0, 1437, None, "Tracción",   300),
        ("Diagonal Pratt",         "PTE 40×40×2.5",   0.5,  900, None, "Comp/Trac",  200),
        ("Montante Pratt",         "PTE 40×40×2.5",   0.5,  800, None, "Comp/Trac",  200),
        ("Puntal Long.",           "PTE 160×40×4",    1.0, 5750, None, "Compresión", 200),
        ("Correa C200",            "C200 t=2mm",      0.85, 5750, None, "Flexión",    300),
        ("Paral Persiana",         "PTE 150×50×3",    2.0, 5000, None, "Flexión",    200),
        ("Varilla Arriostr.",      "Redonda ⌀25.4",   1.0, 8000, 6.35, "Tracción",   300),
    ]

    # r_min por sección (precomputados del MC)
    R_POR_SECCION = {
        "PTE D 200×100×5": None,   # Se calcula con doble_pte_props
        "PTE 80×40×3"    : None,
        "PTE 40×40×2.5"  : None,
        "PTE 160×40×4"   : None,
        "PTE 150×50×3"   : None,
    }

    def __init__(self):
        mc = MemoriaCalculo()
        self.R_POR_SECCION["PTE D 200×100×5"] = mc.doble_pte_props(200, 100, 5.0)["r_min_mm"]
        self.R_POR_SECCION["PTE 80×40×3"]     = mc.pte_rect_props(80, 40, 3.0)["r_min"]
        self.R_POR_SECCION["PTE 40×40×2.5"]   = mc.pte_rect_props(40, 40, 2.5)["r_min"]
        self.R_POR_SECCION["PTE 160×40×4"]    = mc.pte_rect_props(160, 40, 4.0)["r_min"]
        self.R_POR_SECCION["PTE 150×50×3"]    = mc.pte_rect_props(150, 50, 3.0)["r_min"]

    def verificar_todos(self):
        resultados = []
        for (elem, sec, K, L, r_ext, tipo, lim) in self.MIEMBROS:
            r = r_ext if r_ext is not None else self.R_POR_SECCION.get(sec)
            if r is None:
                continue
            KL_r = K * L / r
            ok   = KL_r <= lim
            resultados.append({
                "Elemento": elem,
                "Sección" : sec,
                "K"       : K,
                "L_mm"    : L,
                "r_min_mm": round(r, 2),
                "KL/r"    : round(KL_r, 1),
                "Límite"  : lim,
                "Estado"  : "✅ OK" if ok else "❌ SUPERA",
                "Tipo"    : tipo,
            })
        return resultados

    def generar_tabla_texto(self):
        lineas = []
        lineas.append("=" * 100)
        lineas.append("  MA-03  VERIFICACIÓN DE ESBELTEZ KL/r – TODOS LOS MIEMBROS")
        lineas.append("  NSR-10 F.2.5 | AISC 360 E1 | Compresión ≤200 | Tensión ≤300 (rec.)")
        lineas.append("=" * 100)
        hdr = (f"{'Elemento':<28}  {'Sección':<18}  {'K':>4}  {'L(mm)':>7}  "
               f"{'r(mm)':>7}  {'KL/r':>7}  {'Lím':>5}  {'Tipo':<12}  Estado")
        lineas.append(hdr)
        lineas.append("─" * 110)
        for r in self.verificar_todos():
            lineas.append(
                f"{r['Elemento']:<28}  {r['Sección']:<18}  {r['K']:>4.1f}  "
                f"{r['L_mm']:>7}  {r['r_min_mm']:>7.2f}  {r['KL/r']:>7.1f}  "
                f"{r['Límite']:>5}  {r['Tipo']:<12}  {r['Estado']}"
            )
        lineas.append("=" * 100)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-04  DISEÑO DE PLACA BASE (MÉTODO THORNTON – AISC DG1)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class PlacaBase:
    """
    Diseño de placa base para columna PTE Doble 200×100×5 mm.
    Método de Thornton (AISC Design Guide 1, 3ª edición).
    NSR-10 Título F.2.10.8 + Título C (aplastamiento).
    """

    def __init__(self,
                 Pu_kN    = 350.0,   # Carga axial mayorada de diseño
                 Mux_kNm  =  25.0,   # Momento mayorado eje X
                 Muy_kNm  =  10.0,   # Momento mayorado eje Y
                 Vu_kN    =  45.0,   # Cortante mayorado
                 fc_MPa   =  21.0,   # f'c del concreto
                 Fy_placa =  250.0,  # Fy placa ASTM A36
                 d_col    = 200.0,   # Dimensión columna d (mm)
                 b_col    = 200.0,   # Dimensión columna b (mm)
                 N_placa  = 400.0,   # Largo placa base (mm)
                 B_placa  = 400.0,   # Ancho placa base (mm)
                 t_placa  =  25.0):  # Espesor placa base (mm)

        self.Pu    = Pu_kN * 1000     # N
        self.Mux   = Mux_kNm * 1e6   # Nmm
        self.Muy   = Muy_kNm * 1e6   # Nmm
        self.Vu    = Vu_kN * 1000     # N
        self.fc    = fc_MPa
        self.Fy    = Fy_placa
        self.d     = d_col
        self.b     = b_col
        self.N     = N_placa
        self.B     = B_placa
        self.t     = t_placa

    def verificar(self):
        """
        Verificación completa de la placa base.
        """
        resultados = {}

        # ── 1. Aplastamiento en concreto ──────────────────────────────────────
        A1       = self.N * self.B    # mm²
        phi_Pp   = 0.65 * 0.85 * self.fc * A1   # N (sin A2 → conservador)
        resultados["Aplastamiento_concreto"] = {
            "A1_mm2"       : A1,
            "φPp_kN"       : round(phi_Pp / 1000, 1),
            "Pu_kN"        : round(self.Pu / 1000, 1),
            "DCR_aplast"   : round(self.Pu / phi_Pp, 3),
            "OK"           : self.Pu <= phi_Pp,
        }

        # ── 2. Presión máxima sobre concreto ─────────────────────────────────
        fp_max   = min(self.Pu / A1, 0.85 * self.fc)   # MPa

        # ── 3. Espesor mínimo por flexión (voladizo de placa) ────────────────
        # Dimensiones del voladizo (distancia del borde de la columna al borde de placa)
        delta_N = (self.N - 0.95 * self.d) / 2   # mm – voladizo mayor
        delta_B = (self.B - 0.80 * self.b) / 2   # mm – voladizo menor
        ell     = max(delta_N, delta_B)            # mm – voladizo de diseño

        # Espesor requerido (AISC DG1 Ec. 3.3.4)
        t_req = ell * math.sqrt(2 * fp_max / (0.90 * self.Fy))
        resultados["Espesor_placa"] = {
            "delta_N_mm"   : round(delta_N, 1),
            "delta_B_mm"   : round(delta_B, 1),
            "ell_mm"       : round(ell, 1),
            "fp_max_MPa"   : round(fp_max, 2),
            "t_req_mm"     : round(t_req, 1),
            "t_prov_mm"    : self.t,
            "OK_espesor"   : self.t >= t_req,
        }

        # ── 4. Verificación de cortante (pernos de anclaje) ──────────────────
        # El cortante se toma por fricción y/o pernos
        mu = 0.55   # coeficiente de fricción acero/concreto (grout)
        V_friccion = min(mu * self.Pu, self.Vu)
        V_pernos_req = max(0, self.Vu - V_friccion)
        resultados["Cortante_base"] = {
            "Vu_kN"          : round(self.Vu / 1000, 1),
            "V_friccion_kN"  : round(V_friccion / 1000, 1),
            "V_pernos_req_kN": round(V_pernos_req / 1000, 1),
            "Notas"          : "Revisar pernos ASTM F1554 Gr.55 ⌀1\" si V_pernos_req>0",
        }

        # ── 5. Excentricidad y verificación de tracción ───────────────────────
        e_N = self.Mux / self.Pu   # mm – excentricidad
        e_crit = self.N / 2 - self.Pu / (2 * 0.85 * self.fc * self.B)
        traccion_pernos = e_N > e_crit
        resultados["Excentricidad"] = {
            "e_N_mm"         : round(e_N, 1),
            "e_crit_mm"      : round(e_crit, 1),
            "pernos_traccion": traccion_pernos,
            "Notas"          : ("Diseñar pernos a tracción (pullout)" if traccion_pernos
                                else "Sin tracción en pernos bajo combinación actual"),
        }

        return resultados

    def generar_reporte(self):
        lineas = []
        lineas.append("=" * 80)
        lineas.append("  MA-04  DISEÑO PLACA BASE – MÉTODO THORNTON (AISC DG1)")
        lineas.append(f"  Columna PTE Doble 200×100×5 | Placa {self.N}×{self.B}×{self.t} mm")
        lineas.append("=" * 80)
        res = self.verificar()
        for titulo, d in res.items():
            lineas.append(f"\n  [{titulo.replace('_',' ')}]")
            for k, v in d.items():
                ok = ""
                if k == "OK" or k == "OK_espesor":
                    ok = "  ✅" if v else "  ❌"
                lineas.append(f"    {k:<25} = {v}{ok}")
        lineas.append("=" * 80)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-05  VERIFICACIÓN PERNOS A325M (CORTANTE + APLASTAMIENTO)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class VerificacionPernos:
    """
    Diseño y verificación de pernos de alta resistencia ASTM A325M.
    NSR-10 F.2.10.3 / AISC 360 J3.
    """

    TIPOS = {
        "3/4\""  : {"db_mm": 19.05, "Ab_mm2": 285.0, "Fnv_MPa": 311.0, "Fnt_MPa": 620.0,
                    "Tb_kN": 142.3, "Fnv_DC_MPa": 207.0},  # Desliz. Crítico
        "7/8\""  : {"db_mm": 22.22, "Ab_mm2": 388.0, "Fnv_MPa": 311.0, "Fnt_MPa": 620.0,
                    "Tb_kN": 192.0, "Fnv_DC_MPa": 207.0},
        "1\""    : {"db_mm": 25.40, "Ab_mm2": 507.0, "Fnv_MPa": 311.0, "Fnt_MPa": 620.0,
                    "Tb_kN": 253.0, "Fnv_DC_MPa": 207.0},
    }

    @staticmethod
    def cortante_un_perno(db_tag, n_planos=1, deslizamiento_critico=True):
        """
        Resistencia a cortante de un perno ASTM A325M.
        n_planos = número de planos de corte (normalmente 1 ó 2).
        """
        d = VerificacionPernos.TIPOS[db_tag]
        Ab   = d["Ab_mm2"]
        Fnv  = d["Fnv_DC_MPa"] if deslizamiento_critico else d["Fnv_MPa"]
        Tb   = d["Tb_kN"]
        phi  = 0.75 if not deslizamiento_critico else 1.00

        if deslizamiento_critico:
            # NSR-10 F.2.10.3.8  φRn = μ × φ × Tb × ns  (Clase B μ=0.50)
            mu = 0.50  # Clase B – superficie metal blanco
            phi_Rn = 1.0 * mu * Tb * n_planos   # kN
            modo = "Deslizamiento Crítico Clase B"
        else:
            phi_Rn = phi * Fnv * Ab * n_planos / 1000   # kN
            modo = "Aplastamiento / Cortante directo"

        return {
            "diámetro"   : db_tag,
            "Ab_mm2"     : Ab,
            "φRn_kN"     : round(phi_Rn, 1),
            "modo"       : modo,
            "n_planos"   : n_planos,
        }

    @staticmethod
    def aplastamiento_perno(db_tag, t_placa_mm, Fu_placa_MPa, Lc_mm,
                            agujero_estandar=True):
        """
        Resistencia al aplastamiento en agujero de la platina.
        NSR-10 F.2.10.3.10 / AISC J3.10.
        φ = 0.75.
        """
        d = VerificacionPernos.TIPOS[db_tag]
        db = d["db_mm"]

        # Resistencia nominal por aplastamiento
        # Rn = min(1.2*Lc*t*Fu , 2.4*db*t*Fu)
        Rn1 = 1.2 * Lc_mm * t_placa_mm * Fu_placa_MPa
        Rn2 = 2.4 * db    * t_placa_mm * Fu_placa_MPa
        Rn  = min(Rn1, Rn2)
        phi_Rn = 0.75 * Rn / 1000  # kN

        return {
            "diámetro"      : db_tag,
            "t_placa_mm"    : t_placa_mm,
            "Lc_libre_mm"   : Lc_mm,
            "Rn1_aplast_kN" : round(Rn1 / 1000, 1),
            "Rn2_yield_kN"  : round(Rn2 / 1000, 1),
            "φRn_aplast_kN" : round(phi_Rn, 1),
        }

    @staticmethod
    def traccion_perno(db_tag, Vu_por_perno_kN=0.0):
        """
        Resistencia a tracción del perno, incluyendo interacción cortante-tracción.
        NSR-10 F.2.10.3.9 / AISC J3.7.
        """
        d  = VerificacionPernos.TIPOS[db_tag]
        Ab = d["Ab_mm2"]
        Fnt = d["Fnt_MPa"]
        Fnv = d["Fnv_MPa"]
        phi = 0.75

        # Si hay cortante concurrente, reducir Fnt
        fv = Vu_por_perno_kN * 1000 / Ab  # MPa
        Fnt_red = min(Fnt, 1.3 * Fnt - (Fnt / (phi * Fnv)) * fv)
        phi_Rn_t = phi * Fnt_red * Ab / 1000  # kN

        return {
            "diámetro"     : db_tag,
            "fv_MPa"       : round(fv, 1),
            "Fnt_red_MPa"  : round(Fnt_red, 1),
            "φRn_trac_kN"  : round(phi_Rn_t, 1),
        }

    def generar_tabla_texto(self):
        lineas = []
        lineas.append("=" * 90)
        lineas.append("  MA-05  VERIFICACIÓN PERNOS A325M – CORTANTE + APLASTAMIENTO + TRACCIÓN")
        lineas.append("  NSR-10 F.2.10.3 | AISC 360 J3 | Deslizamiento Crítico Clase B (μ=0.50)")
        lineas.append("=" * 90)

        for tag in ["3/4\"", "7/8\"", "1\""]:
            lineas.append(f"\n  ── Perno A325M {tag} ──")

            c_dc = self.cortante_un_perno(tag, deslizamiento_critico=True)
            lineas.append(f"  Cortante DC 1 plano : φRn = {c_dc['φRn_kN']} kN")
            c_dc2 = self.cortante_un_perno(tag, n_planos=2, deslizamiento_critico=True)
            lineas.append(f"  Cortante DC 2 planos: φRn = {c_dc2['φRn_kN']} kN")

            c_ap = self.cortante_un_perno(tag, deslizamiento_critico=False)
            lineas.append(f"  Cortante directo    : φRn = {c_ap['φRn_kN']} kN")

            # Aplastamiento en gusset t=9.5 mm ASTM A572 Gr.50
            ap = self.aplastamiento_perno(tag, 9.5, 450.0, 25.0)
            lineas.append(
                f"  Aplastamiento (t=9.5 mm A572 Lc=25 mm): φRn = {ap['φRn_aplast_kN']} kN"
            )

            # Tracción pura
            tr = self.traccion_perno(tag, Vu_por_perno_kN=0.0)
            lineas.append(f"  Tracción pura       : φRn = {tr['φRn_trac_kN']} kN")

        lineas.append("\n  INSTRUCCIONES APRIETE:")
        lineas.append("  → Método: Giro de la Tuerca (Turn-of-Nut) o DTI")
        lineas.append("  → Pretensión mínima Tb según AISC J3.1")
        lineas.append("  → Superficies: limpieza SSPC-SP6 antes de torquear")
        lineas.append("  → Inspector CWI valida torque final en 10% de los pernos")
        lineas.append("=" * 90)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-06  ANÁLISIS SÍSMICO SIMPLIFICADO (FUERZA LATERAL EQUIVALENTE NSR-10)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class AnalisisSismico:
    """
    Cálculo del cortante basal y distribución de fuerzas sísmicas.
    Método de Fuerza Lateral Equivalente (FLE) – NSR-10 Título A.
    """

    def __init__(self,
                 # Parámetros sísmicos (zona moderada colombiana – ajustar por localidad)
                 Aa=0.25, Av=0.25, Fa=1.20, Fv=1.70,
                 # Sistema estructural
                 R=5.0, Cd=4.5, Omega_0=2.5,
                 # Peso sísmico (masa)
                 W_total_kN=850.0,
                 # Masas por nivel (simplificado – 1 nivel = cubierta)
                 niveles=None):

        self.Aa = Aa; self.Av = Av; self.Fa = Fa; self.Fv = Fv
        self.R  = R; self.Cd = Cd; self.Omega_0 = Omega_0
        self.W  = W_total_kN

        if niveles is None:
            # Por defecto: dos niveles (cubierta baja y cubierta alta del monitor)
            self.niveles = [
                {"nombre": "Cubierta baja (Z=5.0m)",  "h_m": 5.0,  "wi_kN": 320.0},
                {"nombre": "Cubierta alta (Z=7.75m)", "h_m": 7.75, "wi_kN": 280.0},
                {"nombre": "Monitor Shed (Z=9.75m)",  "h_m": 9.75, "wi_kN": 120.0},
                {"nombre": "Pasarela+Equipos",        "h_m": 5.5,  "wi_kN": 130.0},
            ]
        else:
            self.niveles = niveles

    def periodo_fundamental(self, hn_m=9.75):
        """
        Período fundamental T = Ct × hn^x (NSR-10 A.4.2.1).
        Para estructuras de acero con pórticos resistentes a momento: Ct=0.0724, x=0.80.
        Para arriostradas: Ct=0.0731, x=0.75.
        """
        Ct = 0.0724
        x  = 0.80
        T  = Ct * hn_m**x
        # Límite superior T_max = Cu × Ta (Cu según Av/Fv)
        # Cu ≈ 1.4 para Av=0.25
        Cu   = 1.4
        T_max = Cu * T
        return {"T_s"  : round(T, 3),
                "T_max": round(T_max, 3),
                "hn_m" : hn_m}

    def sa_diseno(self, T_s):
        """
        Aceleración espectral de diseño para período T.
        NSR-10 A.2.6.
        """
        Aa = self.Aa; Av = self.Av; Fa = self.Fa; Fv = self.Fv
        Sa_ds = Aa * Fa * 2.5              # Sa en meseta corta
        Sa_d1 = Av * Fv                   # Sa para T=1s
        Ts    = Sa_d1 / Sa_ds              # Período de transición
        T0    = 0.2 * Ts
        if T_s < T0:
            Sa = Sa_ds * (0.4 + 0.6 * T_s / T0)
        elif T_s <= Ts:
            Sa = Sa_ds
        else:
            Sa = Sa_d1 / T_s
        return {
            "T_s"  : T_s,
            "Sa_ds": round(Sa_ds, 4),
            "Sa_d1": round(Sa_d1, 4),
            "Ts_s" : round(Ts, 3),
            "Sa_T" : round(Sa, 4),
        }

    def cortante_basal(self):
        """
        Cortante basal Vs = (Sa / R) × W.
        Límites NSR-10 A.4.2.2.
        """
        T_info = self.periodo_fundamental()
        T      = T_info["T_s"]
        sa_info = self.sa_diseno(T)
        Sa     = sa_info["Sa_T"]

        Cs     = Sa / self.R
        # Límites NSR-10
        Cs_min = max(0.044 * self.Aa * self.Fa, 0.01)
        Cs_max = 0.15 * self.Aa * self.Fa / (self.R * T) if T > 0 else Cs
        Cs_dis = max(Cs_min, min(Cs, Cs_max))

        Vs = Cs_dis * self.W

        return {
            "T_s"     : T,
            "Sa_T"    : Sa,
            "Cs_calc" : round(Cs, 4),
            "Cs_min"  : round(Cs_min, 4),
            "Cs_max"  : round(Cs_max, 4),
            "Cs_dis"  : round(Cs_dis, 4),
            "W_kN"    : self.W,
            "Vs_kN"   : round(Vs, 1),
            "R"       : self.R,
        }

    def distribucion_fuerzas(self):
        """
        Distribución vertical de la fuerza sísmica Fx por nivel.
        NSR-10 A.4.3.2.
        """
        Vs_info = self.cortante_basal()
        Vs      = Vs_info["Vs_kN"]
        T       = Vs_info["T_s"]

        # Exponente k: k=1 si T≤0.5s; k=2 si T≥2.5s; interpolado
        if T <= 0.5:
            k = 1.0
        elif T >= 2.5:
            k = 2.0
        else:
            k = 0.75 + 0.5 * T

        # Suma (wi × hi^k)
        suma_wh = sum(n["wi_kN"] * n["h_m"]**k for n in self.niveles)

        fuerzas = []
        for n in self.niveles:
            Cvx = (n["wi_kN"] * n["h_m"]**k) / suma_wh
            Fx  = Cvx * Vs
            fuerzas.append({
                "Nivel"   : n["nombre"],
                "h_m"     : n["h_m"],
                "wi_kN"   : n["wi_kN"],
                "Cvx"     : round(Cvx, 4),
                "Fx_kN"   : round(Fx, 1),
            })
        return fuerzas, Vs_info

    def generar_reporte(self):
        fuerzas, Vs_info = self.distribucion_fuerzas()
        lineas = []
        lineas.append("=" * 80)
        lineas.append("  MA-06  ANÁLISIS SÍSMICO – FUERZA LATERAL EQUIVALENTE NSR-10")
        lineas.append("=" * 80)

        T_i = self.periodo_fundamental()
        lineas.append("\n  ── Período Fundamental ──")
        for k, v in T_i.items():
            lineas.append(f"  {k:<12} = {v}")

        lineas.append("\n  ── Espectro de Diseño ──")
        sa = self.sa_diseno(T_i["T_s"])
        for k, v in sa.items():
            lineas.append(f"  {k:<12} = {v}")

        lineas.append("\n  ── Cortante Basal ──")
        for k, v in Vs_info.items():
            lineas.append(f"  {k:<12} = {v}")

        lineas.append(f"\n  ── Distribución de Fuerzas Sísmicas (k={1.0:.1f}) ──")
        hdr = f"  {'Nivel':<30}  {'h(m)':>6}  {'wi(kN)':>9}  {'Cvx':>7}  {'Fx(kN)':>8}"
        lineas.append(hdr)
        lineas.append("  " + "─" * 70)
        for f in fuerzas:
            lineas.append(
                f"  {f['Nivel']:<30}  {f['h_m']:>6.2f}  {f['wi_kN']:>9.1f}  "
                f"{f['Cvx']:>7.4f}  {f['Fx_kN']:>8.1f}"
            )
        Vs_total = sum(f["Fx_kN"] for f in fuerzas)
        lineas.append(f"  {'TOTAL (Vs)':<30}  {'':>6}  {self.W:>9.1f}  {'':>7}  {Vs_total:>8.1f}")
        lineas.append("=" * 80)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-07  VERIFICACIÓN P-DELTA POR PÓRTICO
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class VerificacionPDelta:
    """
    Índice de estabilidad P-Δ por nivel de pórtico.
    NSR-10 A.3.7 | AISC 360 C2.
    """

    def __init__(self, porticos=None):
        if porticos is None:
            self.porticos = [
                {"nivel": "Alero (h=5.0m)",
                 "Pu_kN": 500.0, "Vu_kN": 80.0,
                 "Delta_u_mm": 12.0, "hs_mm": 5000.0},
                {"nivel": "Valle Shed (h=7.75m)",
                 "Pu_kN": 250.0, "Vu_kN": 45.0,
                 "Delta_u_mm": 18.0, "hs_mm": 2750.0},
            ]
        else:
            self.porticos = porticos

    def verificar(self):
        resultados = []
        for p in self.porticos:
            Qi = (p["Pu_kN"] * p["Delta_u_mm"]) / (p["Vu_kN"] * p["hs_mm"])
            ok = Qi <= 0.30
            if Qi > 0.10:
                factor_amp = 1 / (1 - Qi)
            else:
                factor_amp = 1.0
            resultados.append({
                "Nivel"       : p["nivel"],
                "Pu_kN"       : p["Pu_kN"],
                "Vu_kN"       : p["Vu_kN"],
                "Delta_u_mm"  : p["Delta_u_mm"],
                "hs_mm"       : p["hs_mm"],
                "Qi"          : round(Qi, 4),
                "Qi_lim"      : 0.30,
                "OK"          : ok,
                "factor_amp"  : round(factor_amp, 3),
                "Estado"      : ("✅ OK" if ok
                                 else "❌ REDIMENSIONAR"),
                "Amplif_req"  : Qi > 0.10,
            })
        return resultados

    def generar_tabla_texto(self):
        lineas = []
        lineas.append("=" * 90)
        lineas.append("  MA-07  VERIFICACIÓN EFECTOS SEGUNDO ORDEN P-Δ – NSR-10 A.3.7")
        lineas.append("=" * 90)
        for r in self.verificar():
            lineas.append(f"\n  [{r['Nivel']}]")
            for k, v in r.items():
                if k == "Estado":
                    lineas.append(f"    {k:<20} : {v}")
                else:
                    lineas.append(f"    {k:<20} = {v}")
        lineas.append("=" * 90)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-08  PRESUPUESTO ESTIMADO DE MATERIALES (PESO → COSTO)
# ██████████████████████████████████████████────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────

class PresupuestoMateriales:
    """
    Estimación del presupuesto de materiales estructurales.
    Precios de referencia en COP/kg – actualizar con precios de mercado local.
    """

    # Precio referencia COP/kg (ajustar periódicamente)
    PRECIOS_COP_KG = {
        "PTE ASTM A500 Gr.C (perfilería)"        : 4_200,
        "Acero Laminado ASTM A572 Gr.50 (platinas)": 4_500,
        "Pernos ASTM A325M (tornillería)"         : 12_000,
        "Pernos Anclaje ASTM F1554 Gr.55"         : 14_000,
        "Varilla arriostramiento ASTM A36"        : 3_800,
        "Concreto f'c=21 MPa (m³ ≈ 2400 kg)"     : 450_000,  # COP/m³
        "Acero Refuerzo ASTM A706"                : 3_900,
        "Correas C/Z galvanizadas"                : 5_200,
        "Electrodos E7018 (mano de obra soldadura)": 0,       # Incluido M.O.
        "Anticorrosivo + pintura (por kg acero)"  : 350,
    }

    def calcular(self):
        """
        Cálculo de peso estimado y costo por categoría.
        Dimensiones geométricas básicas del proyecto.
        """
        mc  = MemoriaCalculo()
        sec_col    = mc.doble_pte_props(200, 100, 5.0)
        sec_cuerda = mc.pte_rect_props(80, 40, 3.0)
        sec_cel    = mc.pte_rect_props(40, 40, 2.5)
        sec_punt   = mc.pte_rect_props(160, 40, 4.0)

        items = []

        # ── Columnas: 15 ud × L promedio ─────────────────────────────────────
        n_col_peri  = 10
        n_col_cent  = 5
        L_col_peri  = 5000   # mm
        L_col_cent  = 7750   # mm
        A_col = sec_col["Ag_mm2"]   # mm²
        Vol_col = ((n_col_peri * L_col_peri + n_col_cent * L_col_cent)
                   * A_col * 1e-9)   # m³
        kg_col = Vol_col * RHO_ACERO
        items.append(("Columnas PTE Doble", "PTE ASTM A500 Gr.C (perfilería)", kg_col))

        # ── Cerchas: 10 módulos × 2 cuerdas × 11.5 m ─────────────────────────
        n_modulos  = 10
        L_cuerda   = 11437   # mm (inclinada aprox.)
        A_cuerda   = sec_cuerda["A_mm2"]
        # Cuerdas × 2 (sup + inf)
        Vol_cuerdas = 2 * n_modulos * L_cuerda * A_cuerda * 1e-9
        kg_cuerdas  = Vol_cuerdas * RHO_ACERO
        items.append(("Cuerdas Cerchas", "PTE ASTM A500 Gr.C (perfilería)", kg_cuerdas))

        # ── Celosía: 10 módulos × 15 miembros × ~1000 mm ─────────────────────
        n_cel = 10 * 15
        L_cel = 1000   # mm promedio
        A_cel = sec_cel["A_mm2"]
        Vol_cel  = n_cel * L_cel * A_cel * 1e-9
        kg_cel   = Vol_cel * RHO_ACERO
        items.append(("Celosía (diag+mont)", "PTE ASTM A500 Gr.C (perfilería)", kg_cel))

        # ── Puntales longitudinales: 24 ud × 5750 mm ─────────────────────────
        n_punt = 24
        L_punt = 5750
        A_punt = sec_punt["A_mm2"]
        Vol_punt = n_punt * L_punt * A_punt * 1e-9
        kg_punt  = Vol_punt * RHO_ACERO
        items.append(("Puntales Long.", "PTE ASTM A500 Gr.C (perfilería)", kg_punt))

        # ── Platinas + gussets (estimado 15% del peso de acero estructural) ───
        kg_estr = kg_col + kg_cuerdas + kg_cel + kg_punt
        kg_plat = 0.15 * kg_estr
        items.append(("Platinas/Gussets A572", "Acero Laminado ASTM A572 Gr.50 (platinas)", kg_plat))

        # ── Pernos A325M: ~120 ud × ~0.25 kg/ud ──────────────────────────────
        kg_pernos_est = 120 * 0.25
        items.append(("Pernos A325M", "Pernos ASTM A325M (tornillería)", kg_pernos_est))

        # ── Pernos anclaje: ~75 ud × ~0.75 kg/ud ─────────────────────────────
        kg_anclajes = 75 * 0.75
        items.append(("Anclajes F1554", "Pernos Anclaje ASTM F1554 Gr.55", kg_anclajes))

        # ── Varillas arriostramiento: ~32 varillas × ~3 kg ────────────────────
        kg_varillas = 32 * 3.0
        items.append(("Arriostramientos varilla", "Varilla arriostramiento ASTM A36", kg_varillas))

        # ── Concreto: 2 volúmenes ─────────────────────────────────────────────
        # Zapatas (10 peri + 5 cent) + vigas amarre
        vol_zap_peri  = 10 * (1.8 * 1.8 * 0.4)
        vol_zap_cent  =  5 * (2.5 * 2.5 * 0.5)
        vol_ped       = 15 * (0.5 * 0.5 * 0.5)
        vol_va_pri    = 10 * (0.3 * 0.6 * 11.5)
        vol_va_sec    = 12 * (0.3 * 0.4 *  5.75)
        vol_conc      = vol_zap_peri + vol_zap_cent + vol_ped + vol_va_pri + vol_va_sec
        items.append(("Concreto cimentación", "Concreto f'c=21 MPa (m³ ≈ 2400 kg)", vol_conc))

        # ── Acero refuerzo ≈ 80 kg/m³ concreto ───────────────────────────────
        kg_refuerzo = vol_conc * 80
        items.append(("Acero refuerzo A706", "Acero Refuerzo ASTM A706", kg_refuerzo))

        # ── Correas ──────────────────────────────────────────────────────────
        # ~30 correas × 23 m × 5 kg/m (C200 aprox.)
        kg_correas = 30 * 23 * 5
        items.append(("Correas C/Z Galv.", "Correas C/Z galvanizadas", kg_correas))

        return items

    def generar_presupuesto_texto(self):
        items = self.calcular()
        lineas = []
        lineas.append("=" * 100)
        lineas.append("  MA-08  PRESUPUESTO ESTIMADO DE MATERIALES")
        lineas.append(f"  Precios referencia en COP. Actualizar con cotizaciones de mercado.")
        lineas.append(f"  {ADVERTENCIA}")
        lineas.append("=" * 100)
        hdr = (f"{'#':>2}  {'Descripción':<35}  {'Categoría':<45}  "
               f"{'Cant.(kg/m³)':>12}  {'Precio COP':>12}  {'Total COP':>14}")
        lineas.append(hdr)
        lineas.append("─" * 130)

        total_cop = 0.0
        for i, (desc, cat, cant) in enumerate(items, 1):
            precio_ref = self.PRECIOS_COP_KG.get(cat, 0)
            total_item = cant * precio_ref
            total_cop  += total_item
            lineas.append(
                f"{i:>2}  {desc:<35}  {cat:<45}  "
                f"{cant:>12,.1f}  {precio_ref:>12,}  {total_item:>14,.0f}"
            )

        lineas.append("─" * 130)
        lineas.append(
            f"{'TOTAL MATERIALES (COP)':<95}"
            f"{total_cop:>14,.0f}"
        )
        lineas.append(
            f"{'TOTAL MATERIALES (USD ≈ COP/4200)':<95}"
            f"{total_cop/4200:>14,.0f}"
        )
        lineas.append("\n  NOTA: No incluye mano de obra, transporte, impuestos, imprevistos.")
        lineas.append("  Añadir AIU (30–35%) y IVA (19%) sobre materiales y M.O.")
        lineas.append("=" * 100)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-09  FASES DE MONTAJE (SECUENCIA CONSTRUCTIVA)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

FASES_MONTAJE = [
    {
        "id"      : "F-01",
        "nombre"  : "Replanteo topográfico y excavaciones",
        "duracion": "3 días",
        "actividades": [
            "Replanteo con Estación Total de todos los ejes (A, B, C) y pórticos (1-5)",
            "Verificación de cotas Z=0.00 m referencia",
            "Excavación zapatas perimetrales: 1.8×1.8 m Prof. 1.2+0.4=1.6 m",
            "Excavación zapatas centrales: 2.5×2.5 m Prof. 1.2+0.5=1.7 m",
            "Excavación zanjas vigas de amarre primarias (300×600) y secundarias (300×400)",
        ],
        "control" : "Verificar Df=1.2 m estrato firme. Acta geotécnica.",
    },
    {
        "id"      : "F-02",
        "nombre"  : "Armadura y vaciado de cimentación",
        "duracion": "5 días",
        "actividades": [
            "Armar parrilla inferior zapatas: barras No.5 bidirecional",
            "Instalar estribos No.3@150 mm en vigas de amarre",
            "PRE-EMBEBER pernos de anclaje ASTM F1554 con plantilla verificada",
            "Verificar posición pernos: tolerancia ±3 mm con plantilla fijada",
            "Vaciado concreto f'c=21 MPa – cimentación completa",
            "Curado mínimo 7 días (manta húmeda o compuesto de curado)",
        ],
        "control" : "CWI verifica posición pernos antes de vaciado. Ensayo cilindros concreto.",
    },
    {
        "id"      : "F-03",
        "nombre"  : "Pedestales y nivelación de placas base (Grout)",
        "duracion": "3 días",
        "actividades": [
            "Vaciado pedestales 500×500×500 mm sobre zapatas curadas",
            "Instalación de grout nivelante bajo placas base (espesor 20-30 mm)",
            "Nivelación fina de placas base con nivel de precisión",
            "Apertura de agujeros holgados en placas base para pernos embebidos",
            "Verificar nivel Z=0.000 m en toda la cuadrícula (tolerancia ±1.5 mm)",
        ],
        "control" : "Topógrafo verifica nivelación con nivel de burbuja de alta precisión.",
    },
    {
        "id"      : "F-04",
        "nombre"  : "Izaje y montaje columnas perimetrales",
        "duracion": "2 días",
        "actividades": [
            "Izado de columnas PTE Doble 200×100×5 (Ejes A y C)",
            "Apuntalado provisional con tornapuntas en dos direcciones",
            "Aplomado con teodolito: tolerancia L/500 = ±10 mm en alero",
            "Fijación provisional: pernos manuales sin torque final",
            "Soldar arandelas de ajuste F844 a placa base una vez aplomada",
        ],
        "control" : "Teodolito en dos posiciones. CWI supervisa soldadura arandelas.",
    },
    {
        "id"      : "F-05",
        "nombre"  : "Izaje y montaje columnas centrales (Eje B)",
        "duracion": "2 días",
        "actividades": [
            "Izado columnas PTE Doble 200×100×5 centrales (Eje B)",
            "CRÍTICO: aplomado eje central con Estación Total antes de soldar",
            "Tolerancia central: L/500 = ±15.5 mm en cabeza (h=7.75 m)",
            "Apuntalado provisional en dos planos",
            "Verificar perpendicularidad entre ejes A-B y B-C",
        ],
        "control" : "Estación Total con prisma. Acta de aplomado firmada por Ingeniero.",
    },
    {
        "id"      : "F-06",
        "nombre"  : "Izaje cerchas (módulos 11.5 m)",
        "duracion": "4 días",
        "actividades": [
            "PROHIBIDO izar cercha desde punto único. Usar spreader bar con 3 puntos.",
            "Eslingas ancladas exclusivamente en nudos de cercha",
            "Secuencia: Izar primero cerchas extremas (Pórticos 1 y 5)",
            "Instalar puntales provisionales inter-cerchas inmediatamente después",
            "Verificar nivelación del cordón inferior antes de pernado definitivo",
            "Torque pernos A325M: Turn-of-Nut o DTI después de nivelación final",
        ],
        "control" : "CWI controla posición nudos y torque pernos (DTI o giro tuerca).",
    },
    {
        "id"      : "F-07",
        "nombre"  : "Instalación puntales longitudinales y arriostramientos",
        "duracion": "2 días",
        "actividades": [
            "Instalar puntales PTE 160×40×4 entre pórticos (conexión exacta en nudo)",
            "Soldar gussets pre-fabricados. Perno campo en puntales",
            "Instalar Cruces de San Andrés (varillas ⌀1\") con tensores",
            "Pre-tensado de varillas con tensores mecánicos (turnbuckles)",
            "Verificar planeidad de toda la estructura después de pre-tensado",
        ],
        "control" : "Nivel óptico en toda la longitud de 23 m. Tensión mínima visible.',",
    },
    {
        "id"      : "F-08",
        "nombre"  : "Instalación correas de cubierta",
        "duracion": "2 días",
        "actividades": [
            "Instalar correas C/Z galvanizadas sep. 1500 mm sobre cordón superior",
            "Fijación con clips soldados o pernados al cordón superior",
            "Verificar alineación y pendiente de las correas (10% mínimo)",
            "Instalar correas de valle en Eje B (canaleta interna)",
        ],
        "control" : "Nivel de hilo cada 5 correas. Pendiente verificada con clinómetro.",
    },
    {
        "id"      : "F-09",
        "nombre"  : "Instalación teja y sistema de drenaje",
        "duracion": "3 días",
        "actividades": [
            "Instalar teja termoacústica sobre correas galvanizadas",
            "Fijación con tornillo autoperforante + arandela EPDM (cada 1500 mm)",
            "Instalar canaleta en valle Eje B (drenaje primario)",
            "Instalar bajantes en esquinas (caudal calculado para 60 mm/h)",
            "Verificar estanqueidad con rociado de agua antes de cierre",
        ],
        "control" : "Inspector de obra verifica superposición teja y sellado de traslapos.",
    },
    {
        "id"      : "F-10",
        "nombre"  : "Cerramientos, pasarela y acabados finales",
        "duracion": "3 días",
        "actividades": [
            "Instalar parales PTE 150×50×3 para portones persiana",
            "Instalar marcos y lamas de persiana metálica (ventilación pasiva)",
            "Montar pasarela: vigas 160×40 + parales 40×40 + tramex electrosoldado",
            "Instalar malla eslabonada como barandal perimetral pasarela",
            "Aplicar anticorrosivo final (zonas de campo no pintadas en taller)",
        ],
        "control" : "Inspección visual soldaduras campo. Prueba de carga pasarela 2.5 kPa.',",
    },
    {
        "id"      : "F-11",
        "nombre"  : "Inspección final QA/QC y entrega",
        "duracion": "2 días",
        "actividades": [
            "Ensayos No Destructivos (END): UT 100% soldaduras CJP tracción",
            "MT 25% pórticos perimetrales / MT 100% zona k y SDC",
            "Verificación torque final pernos A325M (10% muestra aleatoria)",
            "Revisión de plomada final con Estación Total (acta de aplome)",
            "Prueba de carga estática: cubierta con sacos 1.0 kPa (no sísmico)",
            "Entrega de As-Built BIM, memorias, protocolos END y certificados",
        ],
        "control" : "Ingeniero Estructural firmante revisa y aprueba toda la documentación.",
    },
]


def generar_plan_montaje_texto():
    lineas = []
    lineas.append("=" * 90)
    lineas.append("  MA-09  PLAN DE FASES DE MONTAJE – BODEGA SHED 23×23 m")
    lineas.append(f"  {ADVERTENCIA}")
    lineas.append("=" * 90)

    total_dias = 0
    for fase in FASES_MONTAJE:
        dias = int(fase["duracion"].split()[0])
        total_dias += dias
        lineas.append(f"\n  {'─'*70}")
        lineas.append(f"  {fase['id']}  {fase['nombre'].upper()}")
        lineas.append(f"  Duración estimada: {fase['duracion']}")
        lineas.append(f"  {'─'*70}")
        for act in fase["actividades"]:
            lineas.append(f"    • {act}")
        lineas.append(f"  ⚙ CONTROL: {fase['control']}")

    lineas.append(f"\n{'='*90}")
    lineas.append(f"  DURACIÓN TOTAL ESTIMADA: {total_dias} días hábiles")
    lineas.append(f"  (excluyendo esperas de materiales, lluvias y festivos)")
    lineas.append(f"{'='*90}")
    return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-10  LOG QA/QC – ENSAYOS NO DESTRUCTIVOS
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

PROTOCOLO_END = [
    # (Unión/Elemento, Método, Cobertura, Norma_ref, Criterio_Acept, Momento)
    ("Soldadura longitudinal col. doble (Flare-Bevel)",
     "UT – Ultrasonido", "100%",
     "AWS D1.1 Anexo S + D1.8",
     "Clase UT-D (trazas inaceptables = defecto)",
     "Taller – antes de despacho"),

    ("Empalmes CJP cuerda inferior cercha (tracción)",
     "UT – Ultrasonido", "100%",
     "AWS D1.1 Sección 6",
     "Discontinuidades ≤ indicación Clase B",
     "Taller – antes de montaje"),

    ("Soldadura placa base a columna doble (CJP-K)",
     "UT + MT", "100% UT | 100% MT",
     "AWS D1.1 + D1.8",
     "Sin indicaciones lineales. Sin porosidades > 1.5 mm",
     "Taller – final fabricación"),

    ("Gussets/Cartelas a columna (filete perimetral SDC)",
     "MT – Partículas Magnéticas", "100% zona k | 25% resto",
     "AWS D1.1 Sección 6.14",
     "Sin indicaciones relevantes lineales",
     "Taller + Campo (después montaje)"),

    ("CJP pórticos perimetrales (cuerdas cerchas)",
     "MT – Partículas Magnéticas", "25% mínimo",
     "AWS D1.1",
     "Clase MT-1",
     "Campo – después de montaje"),

    ("Soldaduras de campo arandelas/ajuste placa base",
     "VT – Visual", "100%",
     "AWS D1.1 Sección 6.9",
     "Sin porosidades, grietas o falta de fusión visible",
     "Campo – inmediatamente después de soldadura"),

    ("Pernos A325M – torque final",
     "Torque calibrado / DTI", "10% mínimo aleatorio",
     "AISC J3 / RCSC",
     "Pretensión mínima Tb alcanzada en todos los pernos",
     "Campo – después de apriete"),

    ("Posición pernos de anclaje pre-embebidos",
     "Medición topográfica", "100%",
     "NSR-10 F.2.10.8",
     "Tolerancia ±3 mm de la plantilla",
     "Antes del vaciado de concreto"),

    ("Aplomado de columnas (plomada y Estación Total)",
     "Medición topográfica", "100% columnas",
     "AISC Std Pract.",
     "L/500 → ±10 mm peri. | ±15.5 mm central",
     "Campo – antes de pernado definitivo"),

    ("Ensayo cilindros de concreto (resistencia f'c)",
     "Compresión axial", "3 cilindros/vaciada",
     "NTC 673 / ASTM C39",
     "f'c ≥ 21 MPa a 28 días",
     "Laboratorio – a los 7, 14 y 28 días"),
]


def generar_protocolo_end_texto():
    lineas = []
    lineas.append("=" * 130)
    lineas.append("  MA-10  PROTOCOLO QA/QC – ENSAYOS NO DESTRUCTIVOS (END/NDT)")
    lineas.append("  NSR-10 F.2.13 | AWS D1.1/D1.8 | AISC Std. Practice")
    lineas.append(f"  {ADVERTENCIA}")
    lineas.append("=" * 130)
    fmt = (f"{'UNIÓN/ELEMENTO':<50}  {'MÉTODO':<22}  {'COBERTURA':<16}  "
           f"{'NORMA':<20}  MOMENTO")
    lineas.append(fmt)
    lineas.append("─" * 150)
    for (union, metodo, cobertura, norma, criterio, momento) in PROTOCOLO_END:
        lineas.append(
            f"{union:<50}  {metodo:<22}  {cobertura:<16}  {norma:<20}  {momento}"
        )
        lineas.append(f"  → Criterio: {criterio}\n")
    lineas.append("=" * 130)
    return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-11  VERIFICACIÓN DE EMPOZAMIENTO (PONDING NSR-10 F.2.11.2)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class VerificacionPonding:
    """
    Verificación de estabilidad ante empozamiento (ponding).
    NSR-10 F.2.11.2 | AISC 360 Apéndice 2.
    """

    def __init__(self,
                 L_cercha_mm=11500, S_correa_mm=1500,
                 Iy_cercha_mm4=None, Iy_correa_mm4=None,
                 pendiente_pct=10.0,
                 gamma_agua=9810.0):   # N/m³

        self.L = L_cercha_mm   # mm luz cercha primaria
        self.S = S_correa_mm   # mm espaciamiento correas (secundarias)
        self.pendiente = pendiente_pct / 100.0
        self.gamma = gamma_agua / 1e9   # N/mm³

        mc = MemoriaCalculo()
        if Iy_cercha_mm4 is None:
            sec = mc.pte_rect_props(80, 40, 3.0)
            self.Ip = sec["Ix_mm4"]  # Cercha primaria: inercia eje fuerte × 10 (equiv.)
            # Para la cercha como unidad: Ip = momento de inercia de la cercha completa
            # Aproximación: Ip ≈ A_cuerda × h_cercha²/2 (sección transformada)
            h_cercha = 800.0   # mm – altura media cercha (valle: Z_valle - Z_alero)
            self.Ip = sec["A_mm2"] * h_cercha**2 / 2   # mm⁴ estimado
        else:
            self.Ip = Iy_cercha_mm4

        if Iy_correa_mm4 is None:
            # C200 galvanizado aproximado
            self.Is = 5.5e5   # mm⁴ estimado C200
        else:
            self.Is = Iy_correa_mm4

    def verificar(self):
        """
        AISC 360 Apéndice 2 – Criterio simplificado.
        La estructura es estable si: Cp + 0.9 Cs < 0.25
        Cp = γ × S × L⁴ / (π⁴ × E × Ip)
        Cs = γ × S⁴    / (π⁴ × E × Is)
        """
        E   = E_ACERO
        Cp  = (self.gamma * self.S * self.L**4) / (math.pi**4 * E * self.Ip)
        Cs  = (self.gamma * self.S**4)           / (math.pi**4 * E * self.Is)
        suma = Cp + 0.9 * Cs
        estable = suma < 0.25

        # Deflexión bajo carga muerta + carga viva cubierta (no mayoradas)
        # Aproximación: w = 1.0 kPa × S mm = 1.0 N/mm²×mm = N/mm
        w_serv   = 1.0 * self.S * 1e-3   # N/mm (1 kPa)
        delta_max = 5 * w_serv * self.L**4 / (384 * E * self.Ip)
        delta_adm = self.L / 240

        return {
            "L_mm"         : self.L,
            "S_mm"         : self.S,
            "pendiente_%"  : self.pendiente * 100,
            "Ip_mm4"       : round(self.Ip, 0),
            "Is_mm4"       : round(self.Is, 0),
            "Cp"           : round(Cp, 5),
            "Cs"           : round(Cs, 5),
            "Cp+0.9Cs"     : round(suma, 5),
            "Lim_0.25"     : 0.25,
            "Estable"      : estable,
            "Estado"       : "✅ ESTABLE" if estable else "❌ AMPLIFICAR / REDISEÑAR",
            "δ_serv_mm"    : round(delta_max, 1),
            "δ_adm_mm"     : round(delta_adm, 1),
            "OK_deflexion" : delta_max <= delta_adm,
        }

    def generar_reporte(self):
        res = self.verificar()
        lineas = []
        lineas.append("=" * 70)
        lineas.append("  MA-11  VERIFICACIÓN PONDING (EMPOZAMIENTO) – NSR-10 F.2.11.2")
        lineas.append("=" * 70)
        for k, v in res.items():
            ok = ""
            if k in ("Estable", "OK_deflexion"):
                ok = "  ✅" if v else "  ❌"
            lineas.append(f"  {k:<20} = {v}{ok}")
        lineas.append("=" * 70)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-12  DISEÑO CORREA C/Z (FLEXIÓN, DEFLEXIÓN, PANDEO LT)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class DisenoCorrea:
    """
    Diseño simplificado de correa conformada en frío (C200).
    AISI S100 (Especificación AISC para acero conformado en frío).
    """

    def __init__(self,
                 # Sección C200: h=200mm, b_flange=65mm, t=2.0mm
                 h_mm=200.0, b_mm=65.0, t_mm=2.0,
                 Fy_MPa=228.0,       # Fy acero galvanizado conformado frío
                 Fu_MPa=310.0,
                 L_mm=5750.0,        # Luz entre pórticos
                 sep_mm=1500.0,      # Sep. entre correas
                 pendiente_pct=10.0,
                 # Cargas nominales (kPa)
                 q_muerta=0.15, q_teja=0.10, q_viva=0.97):

        self.h    = h_mm
        self.b    = b_mm
        self.t    = t_mm
        self.Fy   = Fy_MPa
        self.Fu   = Fu_MPa
        self.L    = L_mm
        self.sep  = sep_mm
        self.pend = pendiente_pct / 100.0
        self.qD   = q_muerta   # kPa – peso propio teja + instalaciones
        self.qT   = q_teja     # kPa – peso correa
        self.qL   = q_viva     # kPa – carga viva cubierta

    def propiedades_seccion_C(self):
        """Propiedades sección C sin refuerzos (simplificado)."""
        h, b, t = self.h, self.b, self.t
        # Área aproximada
        A  = t * (h + 2*b)
        Ix = t * (h**3 / 12 + 2 * b * (h/2)**2)
        Sx = Ix / (h/2)
        Iy = t * (2 * b**3 / 3)
        ry = math.sqrt(Iy / A)
        return {"A": round(A, 1), "Ix": round(Ix, 0), "Sx": round(Sx, 1),
                "Iy": round(Iy, 0), "ry": round(ry, 2)}

    def diseñar(self):
        sec = self.propiedades_seccion_C()
        # Carga total por metro de correa
        q_total_kPa  = self.qD + self.qT + self.qL  # kPa
        q_kNm        = q_total_kPa * self.sep / 1000  # kN/m

        # Momento máximo (viga simple)
        q_Nmm = q_kNm * 1.0  # N/mm (kN/m = N/mm)
        Mmax  = q_Nmm * (self.L / 1000)**2 / 8 * 1e6  # Nmm (usando L en m)
        # Más directo:
        q_N_mm = q_kNm * 1000 / 1000  # N/mm
        Mmax_Nmm = q_N_mm * self.L**2 / 8   # Nmm

        # Resistencia a flexión (sin pandeo LT – supone arriostrado por teja)
        phi_Mn = 0.90 * self.Fy * sec["Sx"]   # Nmm

        DCR_flex = Mmax_Nmm / phi_Mn

        # Deflexión
        E = E_ACERO
        delta = 5 * q_N_mm * self.L**4 / (384 * E * sec["Ix"])
        delta_adm = self.L / 240

        return {
            "q_total_kPa"   : round(q_total_kPa, 3),
            "q_N/mm"        : round(q_N_mm, 4),
            "Mmax_kNm"      : round(Mmax_Nmm / 1e6, 2),
            "φMn_kNm"       : round(phi_Mn / 1e6, 2),
            "DCR_flexión"   : round(DCR_flex, 3),
            "OK_flexión"    : DCR_flex <= 1.0,
            "δ_mm"          : round(delta, 1),
            "δ_adm_mm"      : round(delta_adm, 1),
            "OK_deflexión"  : delta <= delta_adm,
        }

    def generar_reporte(self):
        res = self.diseñar()
        lineas = []
        lineas.append("=" * 70)
        lineas.append("  MA-12  DISEÑO CORREA C/Z – AISI S100")
        lineas.append(f"  Sección C {self.h}×{self.b}×{self.t} mm | L={self.L} mm | sep={self.sep} mm")
        lineas.append("=" * 70)
        for k, v in res.items():
            ok = ""
            if k in ("OK_flexión", "OK_deflexión"):
                ok = "  ✅" if v else "  ❌ REDISEÑAR"
            lineas.append(f"  {k:<20} = {v}{ok}")
        lineas.append("=" * 70)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-13  EXPORTACIÓN CSV COMPLETA (BOM + SOLDADURAS + PERNOS)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def exportar_csv_completo(directorio):
    """Exporta todos los cuadros en archivos CSV separados."""
    archivos = []

    # ── BOM CSV ───────────────────────────────────────────────────────────────
    from BODEGA_SHED_BIM_FEM_v1_1_1 import BOM_MASTER
    ruta_bom = os.path.join(directorio, "BOM_LOD400.csv")
    try:
        with open(ruta_bom, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["#", "Elemento", "Material/Norma", "Sección",
                         "Cantidad/Config", "Notas Técnicas"])
            for i, (e, m, s, c, n) in enumerate(BOM_MASTER, 1):
                w.writerow([i, e, m, s, c, n])
        archivos.append(ruta_bom)
    except Exception as ex:
        print(f"⚠ BOM CSV: {ex}")

    # ── Soldaduras CSV ─────────────────────────────────────────────────────────
    ruta_sold = os.path.join(directorio, "Cuadro_Soldaduras.csv")
    try:
        with open(ruta_sold, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["ID", "Unión", "Tipo Soldadura", "Proceso", "Electrodo",
                         "Tamaño", "Longitud Ref.", "NDT", "Clasificación", "Notas"])
            for row in CuadroSoldaduras.SOLDADURAS:
                w.writerow(list(row))
        archivos.append(ruta_sold)
    except Exception as ex:
        print(f"⚠ Soldaduras CSV: {ex}")

    # ── Pernos CSV ────────────────────────────────────────────────────────────
    from BODEGA_SHED_BIM_FEM_v1_1_1 import TornilleriaEstructural
    ruta_pern = os.path.join(directorio, "Despiece_Tornilleria.csv")
    try:
        with open(ruta_pern, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["#", "Descripción", "Norma", "Diám. pulg", "Diám. mm",
                         "Fu ksi", "Fu MPa", "Tb min kN", "Tipo Conexión",
                         "Ubicación", "Cant./Config", "Notas"])
            for i, p in enumerate(TornilleriaEstructural.PERNOS, 1):
                w.writerow([i] + list(p))
        archivos.append(ruta_pern)
    except Exception as ex:
        print(f"⚠ Pernos CSV: {ex}")

    # ── END/QC CSV ────────────────────────────────────────────────────────────
    ruta_end = os.path.join(directorio, "Protocolo_END_QC.csv")
    try:
        with open(ruta_end, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["Unión/Elemento", "Método END", "Cobertura", "Norma",
                         "Criterio Aceptación", "Momento"])
            for row in PROTOCOLO_END:
                w.writerow(list(row))
        archivos.append(ruta_end)
    except Exception as ex:
        print(f"⚠ END CSV: {ex}")

    return archivos


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  MA-14  VERIFICACIÓN NODO T-PTE (PUNZONAMIENTO, FLUENCIA LOCAL)
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

class NodoTPTE:
    """
    Verificación de conexión en T de PTE a PTE (rama → chord).
    NSR-10 F.2.11 Tabla F.2.11.1-2 | AISC 360 Capítulo K.
    """

    def __init__(self,
                 # Chord (columna): H × B × t
                 H_chord=200.0, B_chord=200.0, t_chord=4.65,
                 Fy_chord=315.0,
                 # Branch (puntal): h × b
                 h_branch=160.0, b_branch=40.0,
                 # Fuerza de la rama
                 Pu_branch_kN=80.0, Mu_branch_kNm=2.0):

        self.H  = H_chord; self.B = B_chord; self.t = t_chord
        self.Fy = Fy_chord
        self.hb = h_branch; self.bb = b_branch
        self.Pu = Pu_branch_kN * 1000   # N
        self.Mu = Mu_branch_kNm * 1e6   # Nmm

    def verificar(self):
        H, B, t, Fy = self.H, self.B, self.t, self.Fy
        hb, bb     = self.hb, self.bb
        E = E_ACERO

        # Parámetro de geometría
        beta = hb / H
        eta  = bb / B
        zeta = H / (2 * t)   # esbeltez cara del chord

        # ── Fluencia local de la cara del chord (AISC K2.1) ──────────────────
        # Para conexión T (fuerza transversal – compresión/tracción)
        Rn_local = Fy * t**2 * (
            (2 * eta) / (1 - eta) + 4 * math.sqrt(1 - eta)
        )
        phi_local = 1.00
        phi_Rn_local = phi_local * Rn_local / 1000  # kN

        # ── Punzonamiento en cara del chord (shear of wall) ────────────────
        # Rn = 0.6 × Fy × t × (2 × hb + 2 × be_ov)
        be_ov = min(bb, 10 * t / (B / t) * (Fy * B) / (Fy * bb) * bb, bb)
        Rn_punz = 0.6 * Fy * t * (2 * hb + be_ov)
        phi_punz = 0.95
        phi_Rn_punz = phi_punz * Rn_punz / 1000  # kN

        # ── Verificación general ──────────────────────────────────────────────
        ok_local = self.Pu <= phi_Rn_local * 1000
        ok_punz  = self.Pu <= phi_Rn_punz  * 1000

        return {
            "β = hb/H"          : round(beta, 3),
            "η = bb/B"          : round(eta, 3),
            "ζ = H/(2t) chord" : round(zeta, 1),
            "φRn_local_kN"      : round(phi_Rn_local, 1),
            "φRn_punz_kN"       : round(phi_Rn_punz, 1),
            "Pu_kN"             : round(self.Pu / 1000, 1),
            "OK_local"          : ok_local,
            "OK_punzonamiento"  : ok_punz,
            "Estado"            : "✅ OK" if (ok_local and ok_punz) else "❌ REVISAR",
        }

    def generar_reporte(self):
        res = self.verificar()
        lineas = []
        lineas.append("=" * 70)
        lineas.append("  MA-14  NODO T – PTE a PTE (Chord × Branch)")
        lineas.append("  AISC 360 Cap. K / NSR-10 Tabla F.2.11.1-2")
        lineas.append("=" * 70)
        for k, v in res.items():
            ok = ""
            if k in ("OK_local", "OK_punzonamiento"):
                ok = "  ✅" if v else "  ❌"
            lineas.append(f"  {k:<25} = {v}{ok}")
        lineas.append("=" * 70)
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────────────────────
# ██████████████████████████████████████████████████████████████████████████
#  FUNCIÓN PRINCIPAL – GENERA TODOS LOS REPORTES AVANZADOS
# ██████████████████████████████████████████████████████████████████████████
# ─────────────────────────────────────────────────────────────────────────────

def generar_todos_los_reportes(directorio=None):
    """
    Ejecuta todos los módulos avanzados y guarda los reportes en archivos TXT.
    Se puede llamar independientemente del macro principal de FreeCAD.
    """
    if directorio is None:
        directorio = os.path.expanduser("~")

    os.makedirs(directorio, exist_ok=True)

    print("=" * 70)
    print("  MÓDULOS AVANZADOS – BODEGA SHED 23×23 m")
    print(f"  Autor: {AUTOR}  |  Versión: {VERSION}")
    print(f"  {ADVERTENCIA}")
    print("=" * 70)

    archivos_generados = []

    def guardar(nombre, contenido):
        ruta = os.path.join(directorio, nombre)
        try:
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(contenido)
            print(f"  ✓ {nombre}")
            archivos_generados.append(ruta)
        except Exception as e:
            print(f"  ⚠ {nombre}: {e}")

    # MA-01
    print("\nMA-01: Memoria de cálculo extendida...")
    mc  = MemoriaCalculo()
    guardar("MA01_Memoria_Calculo_Secciones.txt", mc.generar_reporte())

    # MA-02
    print("MA-02: Cuadro de soldaduras...")
    cs = CuadroSoldaduras()
    guardar("MA02_Cuadro_Soldaduras.txt", cs.generar_cuadro_texto())

    # MA-03
    print("MA-03: Verificación esbeltez KL/r...")
    ve = VerificacionEsbeltez()
    guardar("MA03_Esbeltez_KL_r.txt", ve.generar_tabla_texto())

    # MA-04
    print("MA-04: Diseño placa base...")
    pb = PlacaBase()
    guardar("MA04_Placa_Base_Thornton.txt", pb.generar_reporte())

    # MA-05
    print("MA-05: Verificación pernos A325M...")
    vp = VerificacionPernos()
    guardar("MA05_Pernos_A325M.txt", vp.generar_tabla_texto())

    # MA-06
    print("MA-06: Análisis sísmico FLE...")
    asis = AnalisisSismico()
    guardar("MA06_Analisis_Sismico.txt", asis.generar_reporte())

    # MA-07
    print("MA-07: Verificación P-Delta...")
    pdelta = VerificacionPDelta()
    guardar("MA07_Verificacion_PDelta.txt", pdelta.generar_tabla_texto())

    # MA-08
    print("MA-08: Presupuesto de materiales...")
    pres = PresupuestoMateriales()
    guardar("MA08_Presupuesto_Materiales.txt", pres.generar_presupuesto_texto())

    # MA-09
    print("MA-09: Plan de montaje por fases...")
    guardar("MA09_Plan_Fases_Montaje.txt", generar_plan_montaje_texto())

    # MA-10
    print("MA-10: Protocolo QA/QC END...")
    guardar("MA10_Protocolo_END_QC.txt", generar_protocolo_end_texto())

    # MA-11
    print("MA-11: Verificación ponding...")
    pond = VerificacionPonding()
    guardar("MA11_Ponding_Check.txt", pond.generar_reporte())

    # MA-12
    print("MA-12: Diseño correa C/Z...")
    correa = DisenoCorrea()
    guardar("MA12_Diseno_Correa_CZ.txt", correa.generar_reporte())

    # MA-14
    print("MA-14: Verificación nodo T-PTE...")
    nodo = NodoTPTE()
    guardar("MA14_Nodo_T_PTE.txt", nodo.generar_reporte())

    # Resumen consolidado
    todos = "\n\n".join([
        mc.generar_reporte(),
        cs.generar_cuadro_texto(),
        ve.generar_tabla_texto(),
        pb.generar_reporte(),
        vp.generar_tabla_texto(),
        asis.generar_reporte(),
        pdelta.generar_tabla_texto(),
        pres.generar_presupuesto_texto(),
        generar_plan_montaje_texto(),
        generar_protocolo_end_texto(),
        pond.generar_reporte(),
        correa.generar_reporte(),
        nodo.generar_reporte(),
    ])
    guardar("BODEGA_SHED_Modulos_Avanzados_COMPLETO.txt", todos)

    print("\n" + "=" * 70)
    print(f"  ✅ {len(archivos_generados)} archivos generados en: {directorio}")
    print(f"  ⚠ {ADVERTENCIA}")
    print("=" * 70)

    return archivos_generados


# ─────────────────────────────────────────────────────────────────────────────
# PUNTO DE ENTRADA
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    directorio = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~")
    generar_todos_los_reportes(directorio)

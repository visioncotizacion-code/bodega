con base a todo lo anterior necesito que el reporte en el capitulño 19 solo hable de cantidades

en tema d eacero diga, tubo rectangular estructural tal, tantas unidades
recuerda todos los tubos viene de 6 metros entonces
si coje x, cantidad de metros /6 y se aproxima al numero entero siguiente, 

fuera del bloque tambien debe poner cantidad de metros cubicos de arena para el pañete la relacion entre arena y cemento gris es 1:3 1 de cemento por 3 de arena, 
debe especificar tambien la cantidad de varilla a usar par ael tema de palca de concreto, las zapatadas, el detalle las vigas, todo eso, debe contener mucho mas detalle mas menucioso, 
todo los macros son en formato .py cambialo, mejora

Adicional [BODEGA_SHED_LOD500_v2.FCMacro](file;file:///home/brahian/Escritorio/bodega%20juan/fcad/BODEGA_SHED_LOD500_v2.FCMacro) presenta este error
19:44:29  pyException: Traceback (most recent call last):
  File "/home/brahian/Escritorio/fcad/a.FCMacro", line 588, in <module>
    main()
  File "/home/brahian/Escritorio/fcad/a.FCMacro", line 563, in main
    construir_columnas()
  File "/home/brahian/Escritorio/fcad/a.FCMacro", line 283, in construir_columnas
    crear_columna_perimetral_h(P.EJE_A_X / M, y, 0.0, P.Z_ALERO / M, f"Columna_A{i}", grp_col)
<class 'NameError'>: name 'P' is not defined


ahora sige faltando todo en ese macro, flata todo lo que hemos diseñado, recordar poner la cantidad de teja arquitectonica para cubrir el techo Complementa tu Teja Arquitectonica Tj Rojo 1.01x6m Cal 31 0.25mm
se aprovecha 95 cm, haz el calculo
los templetes no estan


nuestros macros deben despues de crear el bim crear la funcion para analizis fem, es de suma importancia, seguido de esto

debe crear planos de todas las vistas del modelo, bim, detalle de columans vigueteria, placa de cocnreto, zapatas, murso, detalle de soldadura, palcas de acero, cubierta, cerchas, armado todo, el estudio mas compeljo posible


no se te olvide nuestor nuevo macro debe superar en todo a [create_warehouse_bim_explicit.py](file;file:///home/brahian/Escritorio/bodega%20juan/fcad/create_warehouse_bim_explicit.py) debe ser muchisimo mas extenso en codigo


entonces:


para ser claros con lo que pido:
Actúa como un Arquitecto de Software Senior y Especialista BIM/FEM en la API de FreeCAD (Python).
Tu objetivo es desarrollar un sistema modular ultra-profesional para el modelado paramétrico, análisis estructural y despiece de una bodega industrial (Cubierta tipo Shed con monitor).

El autor del código debe figurar en las cabeceras como: "Ing. Angel Torres".
Incluye obligatoriamente esta nota legal en cada archivo: "Este documento presenta un bosquejo paramétrico y no un documento oficial. Requiere verificación de un ingeniero estructural."

ARQUITECTURA DEL SISTEMA (5 MÓDULOS)

No generes un solo macro gigante. Diseña el código para que funcione como un ecosistema de 5 archivos .py interconectados. En esta primera interacción, dame la estructura del proyecto y el código completo únicamente del Módulo 1. Luego te pediré los siguientes.

Módulo 1: 01_BIM_Geometria.py -> Generación del modelo 3D LOD 500 (Zapatas, Columnas, Cerchas, Cubierta, Templetes).

Módulo 2: 02_FEM_Analisis.py -> Extracción de modelo unifilar y configuración del solver CalculiX.

Módulo 3: 03_Despiece_Cantidades.py -> Extracción de datos físicos y matemáticos del modelo.

Módulo 4: 04_TechDraw_Planos.py -> Generación de vistas 2D, detalles de nodos y cotas.

Módulo 5: 05_Reporte_PDF.py -> Generación de la Memoria de Cálculo usando la librería reportlab (tamaño Carta Horizontal).

REGLAS DE NEGOCIO Y CÁLCULOS (ESTRICTO)

Para el Módulo 3 y Módulo 5, el Capítulo 19 del reporte debe contener SOLO cantidades exactas y regirse por estas matemáticas inflexibles:

Acero Estructural: Los tubos vienen en longitudes comerciales de 6 metros. El código debe sumar las longitudes por perfil y calcular: Cantidad_Tubos = math.ceil(Longitud_Total_m / 6.0).

Cubierta: Uso de "Teja Arquitectonica Tj Rojo 1.01x6m Cal 31 0.25mm". Ancho útil = 0.95m. Área cubierta por teja = 0.95m * 6.0m = 5.7 m2. El código debe calcular el área del techo y dividir por 5.7, redondeando hacia arriba.

Mampostería (Bloque N5 12x20x30cm): Rendimiento fijo = 15.5 unidades/m2.

Mortero de Pañete/Pega: Proporción 1:3 (Cemento:Arena). El código debe arrojar los metros cúbicos de arena necesarios y la cantidad de sacos de cemento según el volumen calculado de muros.

Acero de Refuerzo: Cantidad de varillas a 6 metros para zapatas y vigas, con desglose de diámetro.

CORRECCIONES DE DISEÑO Y BUGS PREVIOS

Inversión de Fachada: El frente (donde van los portones) debe ir ahora en la parte trasera del modelo de coordenadas.

Bug de Colores: Cualquier función que asigne colores (ej. ShapeColor) DEBE estar envuelta en un bloque try/except AttributeError. No todos los objetos de FreeCAD (como los FeaturePython) tienen este atributo.

Estructura Intermedia: Conexión entre cercha y cercha con vigas metálicas de amarre. Debes incluir templetes (bracing) en la cubierta. Incluir columnetas de concreto intermedias de confinamiento para los muros de mampostería si la luz supera los 4 metros.

Prevención de NameError: NO uses variables globales sueltas. Todo debe estar empaquetado en clases o funciones pasando un objeto Parametros (ej. class ParametrosBodega:).

INSTRUCCIÓN

Confirma que entiendes la arquitectura y los requisitos. Si es así, procede a entregarme el código de 01_BIM_Geometria.py con el máximo nivel de detalle (tornillería, placas de anclaje, soldaduras lógicas) superando ampliamente a cualquier script previo.

Actúa como Arquitecto de Software Senior y Especialista BIM/FEM en la API de FreeCAD (Python 3, FreeCAD ≥0.21). Tu tarea es diseñar un sistema modular de 5 scripts interconectados para modelar, analizar y documentar una bodega industrial de cubierta tipo Shed con monitor (claristorio).
Metadatos obligatorios en cada archivo (encabezado de docstring):
python"""
Autor: Ing. Angel Torres
Proyecto: Bodega Industrial - Sistema BIM Paramétrico
Módulo: <nombre>
AVISO LEGAL: Este documento presenta un bosquejo paramétrico generado
por software y NO constituye un documento oficial. Requiere revisión,
firma y verificación de un ingeniero estructural matriculado antes de
cualquier uso constructivo.
"""
Regla anti-NameError (obligatoria): ningún parámetro suelto como variable global. Todo geométrico/material/carga vive en una dataclass central:
python@dataclass
class ParametrosBodega:
    luz_x_m: float = 20.0
    largo_y_m: float = 20.0
    num_ejes: int = 5
    altura_alero_m: float = 3.0
    pendiente_shed_pct: float = 15.0
    ancho_monitor_m: float = 2.0
    altura_monitor_m: float = 1.2
    # ... todo lo demás va aquí, sin excepción
Cada módulo recibe P: ParametrosBodega como argumento explícito de sus funciones — nunca lo lee de un scope externo.
Regla anti-bug de color (obligatoria): toda asignación de ShapeColor/LineColor debe envolverse así, porque los App::FeaturePython sin geometría no exponen ese atributo:
pythondef set_color(obj, rgb):
    try:
        obj.ViewObject.ShapeColor = rgb
    except AttributeError:
        pass
Arquitectura (5 módulos, entrega uno por interacción)
01_BIM_Geometria.py — genera el .FCStd fuente de verdad.

Orientación: el frente con portones va en Y = largo_y_m (fachada trasera del sistema de coordenadas original), no en Y=0.
LOD 500: zapatas + parrillas, columnas con estribos DES, cerchas Shed con monitor, correas, templetes/bracing en cubierta, columnetas de confinamiento en muros cuando la luz entre apoyos > 4 m, placas de anclaje + pernos, cartelas.
Debe exportar los datos crudos (longitudes de tubo, m² de muro, m² de cubierta, conteo de pernos) a un diccionario serializable (JSON) que los módulos 2-5 consuman — así no dependen de reabrir/reparsear el .FCStd con lógica duplicada.

02_FEM_Analisis.py — genera modelo unifilar (workbench FEM) a partir del .FCStd, define material, secciones, apoyos, combinaciones de carga (muerta, viva, viento según NSR-10/ASCE 7), y deja configurado el solver CalculiX (no necesariamente ejecuta el análisis).
03_Despiece_Cantidades.py — consume el JSON del módulo 1 y produce cantidades exactas. Reglas de negocio, en pseudocódigo verificable:
python# Acero estructural (tubos de 6 m comercial)
cant_tubos[perfil] = math.ceil(long_total_m[perfil] / 6.0)

# Cubierta: Teja Tj Rojo 1.01x6m Cal 31, ancho útil 0.95 m
area_teja_util_m2 = 0.95 * 6.0  # = 5.70 m2
cant_tejas = math.ceil(area_techo_m2 / area_teja_util_m2)

# Mampostería: Bloque N5 12x20x30cm, rendimiento fijo
cant_bloques = math.ceil(area_muro_m2 * 15.5)

# Mortero de pañete/pega, proporción 1:3 cemento:arena
vol_arena_m3 = vol_mortero_m3 * (3/4)
vol_cemento_m3 = vol_mortero_m3 * (1/4)
sacos_cemento = math.ceil(vol_cemento_m3 / VOL_SACO_50KG_M3)  # ~0.033 m3/saco

# Refuerzo (varilla comercial de 6 m), desglose por diámetro
cant_varillas[diam] = math.ceil(long_total_m[diam] / 6.0)
Todo con math.ceil explícito — nunca redondeo round(), que subestima material.
04_TechDraw_Planos.py — vistas 2D (planta, cortes, elevaciones), detalles de nodo (placas, soldaduras, pernos), despiece de columnas/vigas/zapatas/cerchas, cotas automáticas, cajetín con datos del proyecto.
05_Reporte_PDF.py — Memoria de cálculo en reportlab, tamaño Carta horizontal. El Capítulo 19 contiene exclusivamente cantidades (sin narrativa de cálculo estructural), organizado por categoría: acero estructural, cubierta, mampostería, mortero, refuerzo — cada ítem con unidad, cantidad calculada y fórmula de origen citada.
Instrucción de cierre
Confirma que entiendes esta arquitectura de 5 módulos y las reglas de negocio antes de generar código. Si es así, entrega primero 01_BIM_Geometria.py completo, con el máximo detalle geométrico (tornillería, placas, soldaduras lógicas, templetes, columnetas de confinamiento), superando en alcance a cualquier macro previo del proyecto.
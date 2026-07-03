# TechDraw.pyi — Stub mínimo para el módulo TechDraw de FreeCAD.
from typing import Any
import FreeCAD

class DrawPage(FreeCAD.DocumentObject):
    Template: Any
    def addView(self, view: FreeCAD.DocumentObject) -> None: ...

class DrawSVGTemplate(FreeCAD.DocumentObject):
    Template: str

class DrawViewPart(FreeCAD.DocumentObject):
    Source: Any
    Direction: FreeCAD.Vector
    ScaleType: str
    Scale: float
    X: float
    Y: float

class DrawViewAnnotation(FreeCAD.DocumentObject):
    Text: Any
    X: float
    Y: float
    TextSize: float

def __getattr__(name: str) -> Any: ...

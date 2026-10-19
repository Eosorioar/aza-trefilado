"""Prepara los reportes de cobertura para SonarQube.

Los reportes de pytest-cov (backend/coverage.xml) y de Vitest (frontend/coverage/lcov.info)
usan rutas relativas a su propia carpeta. SonarQube las resuelve desde la RAIZ del proyecto,
por lo que aqui se reescriben como  backend/src/...  y  frontend/src/... .

Uso (desde la raiz del proyecto, con ambos reportes ya generados):
    python scripts/preparar_sonar.py
Genera:  sonar-reports/backend-coverage.xml  y  sonar-reports/frontend-lcov.info
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "sonar-reports"


def backend() -> int:
    origen = RAIZ / "backend" / "coverage.xml"
    if not origen.is_file():
        sys.exit("Falta backend/coverage.xml. Ejecute en backend:  pytest --cov=src --cov-report=xml")
    arbol = ET.parse(origen)
    raiz = arbol.getroot()
    for fuentes in raiz.findall("sources"):
        raiz.remove(fuentes)
    n = 0
    for clase in raiz.iter("class"):
        ruta = "backend/src/" + clase.get("filename").replace("\\", "/")
        if not (RAIZ / ruta).is_file():
            sys.exit(f"No existe {ruta}: ejecute pytest desde la carpeta backend.")
        clase.set("filename", ruta)
        n += 1
    SALIDA.mkdir(exist_ok=True)
    arbol.write(SALIDA / "backend-coverage.xml", encoding="utf-8", xml_declaration=True)
    return n


def frontend() -> int:
    origen = RAIZ / "frontend" / "coverage" / "lcov.info"
    if not origen.is_file():
        sys.exit("Falta frontend/coverage/lcov.info. Ejecute en frontend:  npm run coverage")
    n = 0
    lineas = []
    for linea in origen.read_text(encoding="utf-8").splitlines():
        m = re.match(r"SF:(.*)", linea)
        if m:
            ruta = "frontend/" + m.group(1).replace("\\", "/")
            if not (RAIZ / ruta).is_file():
                sys.exit(f"No existe {ruta}.")
            linea = "SF:" + ruta
            n += 1
        lineas.append(linea)
    SALIDA.mkdir(exist_ok=True)
    (SALIDA / "frontend-lcov.info").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return n


if __name__ == "__main__":
    print(f"backend : {backend()} archivos -> sonar-reports/backend-coverage.xml")
    print(f"frontend: {frontend()} archivos -> sonar-reports/frontend-lcov.info")

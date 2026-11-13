"""
Simulador del Sistema de Captura de AZA (no hay acceso a datos reales).

Genera el MISMO árbol de carpetas que la máquina:
    RESULTADOS/<YYYYMMDD>/Trigger_NNNN_YYYYMMDD_HHMMSS/{metricas.json, resultado_analisis.png}
con los 14 campos reales de metricas.json, y ofrece dos rutas de carga:
  * ``cargar-local``: lee las carpetas e inserta directamente en la BD.
  * ``cargar-api``  : envía cada carpeta a POST /inspecciones (API key).

Uso:  python -m src.simulador generar --dias 3
      python -m src.simulador cargar-local
      python -m src.simulador cargar-api --url http://127.0.0.1:8000
"""
import argparse
import json
import math
import random
import struct
import zlib
from datetime import datetime, timedelta, date
from pathlib import Path
from typing import Dict, List, Optional

from src.core.config import settings
from src.schemas.schemas import InspeccionCreate, MetricasIn

ANCHO, ALTO = 192, 144


def crear_png(ruta: Path, angulo: float) -> None:
    """PNG RGB mínimo (sin dependencias): fondo oscuro, círculo de referencia y
    una línea con el ángulo de salida. Es evidencia visual simulada."""
    cx, cy = ANCHO // 2, ALTO // 2
    pix = [[(14, 30, 61)] * ANCHO for _ in range(ALTO)]
    for t in range(360):
        x = int(cx + 40 * math.cos(math.radians(t)))
        y = int(cy + 40 * math.sin(math.radians(t)))
        pix[y][x] = (200, 210, 225)
    for r in range(0, 62):
        x = int(cx + r * math.cos(math.radians(-angulo)))
        y = int(cy + r * math.sin(math.radians(-angulo)))
        if 0 <= x < ANCHO and 0 <= y < ALTO:
            pix[y][x] = (255, 176, 0)
    crudo = b"".join(b"\x00" + bytes(c for px in fila for c in px) for fila in pix)

    def chunk(tipo: bytes, datos: bytes) -> bytes:
        """Arma un bloque (chunk) del formato PNG con su largo y su CRC."""
        cuerpo = tipo + datos
        return struct.pack(">I", len(datos)) + cuerpo + struct.pack(">I", zlib.crc32(cuerpo) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", ANCHO, ALTO, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(crudo)) + chunk(b"IEND", b""))
    ruta.write_bytes(png)


def generar_metricas(rng: random.Random, angulo: float, total_frames: int = 100) -> Dict:
    """Los 14 campos reales de metricas.json."""
    primer = rng.randint(8, 25)
    return {
        "total_frames": total_frames, "scene": "salida_trefila",
        "mean_background": round(rng.uniform(40, 70), 2), "first_exit_frame": primer,
        "exit_confidence": round(rng.uniform(0.80, 0.99), 3),
        "circle_cx": round(rng.uniform(300, 340), 1), "circle_cy": round(rng.uniform(220, 260), 1),
        "circle_radius": round(rng.uniform(60, 90), 1), "circle_method": "hough",
        "circle_support_frames": rng.randint(20, 60), "angle_frame": primer + rng.randint(5, 20),
        "exit_angle_deg": round(angulo, 2), "angle_confidence": round(rng.uniform(0.75, 0.99), 3),
        "diagnostic_path": "resultado_analisis.png",
    }


def _angulo(rng: random.Random, en_racha_mala: bool) -> float:
    """Sortea un ángulo de salida: alto (fuera de límites) en una racha mala y normal en el resto."""
    if en_racha_mala:
        return rng.uniform(92, 120)
    return rng.uniform(25, 84)


def _carpeta(base: Path, fecha: datetime, numero: int) -> Path:
    """Arma la ruta RESULTADOS/<fecha>/Trigger_NNNN_YYYYMMDD_HHMMSS de una barra."""
    return base / f"{fecha:%Y%m%d}" / f"Trigger_{numero:04d}_{fecha:%Y%m%d}_{fecha:%H%M%S}"


def generar_arbol(base: Path, dias: int = 3, seed: int = 42, fin: Optional[date] = None,
                  incluir_racha_mala: bool = True) -> List[Path]:
    """Genera ``dias`` días de producción con 2-3 corridas (batches) por día
    separadas por más de 30 min, y una racha de rechazos en el último día."""
    rng = random.Random(seed)  # nosec B311
    ultimo = fin or date.today()
    carpetas: List[Path] = []
    for d in range(dias):
        dia = ultimo - timedelta(days=dias - 1 - d)
        hora = datetime(dia.year, dia.month, dia.day, 6, 0, 0)
        numero = 1
        for corrida in range(rng.randint(2, 3)):
            barras = rng.randint(8, 14)
            racha = rng.randint(3, barras - 2) if (incluir_racha_mala and d == dias - 1 and corrida == 0) else -1
            for i in range(barras):
                hora += timedelta(seconds=rng.randint(90, 240))
                mala = racha >= 0 and racha <= i < racha + 3
                ang = _angulo(rng, mala or rng.random() < 0.05)
                carpeta = _carpeta(base, hora, numero)
                carpeta.mkdir(parents=True, exist_ok=True)
                (carpeta / "metricas.json").write_text(json.dumps(generar_metricas(rng, ang)), encoding="utf-8")
                crear_png(carpeta / "resultado_analisis.png", ang)
                carpetas.append(carpeta)
                numero += 1
            hora += timedelta(minutes=rng.randint(40, 90))  # pausa > gap => nuevo batch
    return carpetas


def leer_carpeta(carpeta: Path, nombre_receta: Optional[str] = None) -> InspeccionCreate:
    """Convierte una carpeta Trigger en el payload que acepta la API."""
    metricas = json.loads((carpeta / "metricas.json").read_text(encoding="utf-8"))
    return InspeccionCreate(nombre_carpeta=carpeta.name, metricas=MetricasIn(**metricas), nombre_receta=nombre_receta)


def listar_triggers(base: Path) -> List[Path]:
    """Lista las carpetas Trigger que tienen metricas.json, en orden."""
    return sorted(p for p in base.glob("*/Trigger_*") if (p / "metricas.json").is_file())


def cargar_local(db, base: Path, nombre_receta: Optional[str] = None) -> Dict[str, int]:
    """Ingesta directa en la base de datos de todas las carpetas; devuelve el resumen de creadas, duplicadas y alarmas."""
    from src.services.ingesta import ingestar
    resumen = {"creadas": 0, "duplicadas": 0, "alarmas": 0}
    for carpeta in listar_triggers(base):
        r = ingestar(db, leer_carpeta(carpeta, nombre_receta))
        resumen["creadas" if r.creada else "duplicadas"] += 1
        resumen["alarmas"] += 1 if r.alarma else 0
    return resumen


def cargar_api(url: str, api_key: str, base: Path, nombre_receta: Optional[str] = None) -> Dict[str, int]:
    """Envía cada carpeta a POST /inspecciones con la API key; devuelve el resumen de la carga."""
    import httpx
    resumen = {"creadas": 0, "duplicadas": 0, "alarmas": 0, "errores": 0}
    with httpx.Client(base_url=url, headers={"X-API-Key": api_key}, timeout=15) as cliente:
        for carpeta in listar_triggers(base):
            resp = cliente.post("/inspecciones", json=leer_carpeta(carpeta, nombre_receta).model_dump())
            if resp.status_code != 201:
                resumen["errores"] += 1
                continue
            cuerpo = resp.json()
            resumen["creadas" if cuerpo["creada"] else "duplicadas"] += 1
            resumen["alarmas"] += 1 if cuerpo["alarma_generada"] else 0
    return resumen


def main() -> None:
    """Interfaz de línea de comandos del simulador (generar, cargar-local y cargar-api)."""
    ap = argparse.ArgumentParser(description="Simulador del Sistema de Captura AZA")
    ap.add_argument("accion", choices=["generar", "cargar-local", "cargar-api"])
    ap.add_argument("--dir", default=str(settings.evidence_dir))
    ap.add_argument("--dias", type=int, default=3)
    ap.add_argument("--receta", default="ALAMBRON-8")
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    args = ap.parse_args()
    base = Path(args.dir)
    if args.accion == "generar":
        print(f"{len(generar_arbol(base, args.dias))} carpetas Trigger generadas en {base}")
    elif args.accion == "cargar-local":
        from src.core.database import SessionLocal, init_db
        init_db()
        with SessionLocal() as db:
            print(cargar_local(db, base, args.receta))
    else:
        print(cargar_api(args.url, settings.capture_api_key, base, args.receta))


if __name__ == "__main__":
    main()

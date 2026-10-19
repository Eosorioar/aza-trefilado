"""Resume los CSV de Locust en la tabla del informe (seccion 10.5) y genera el grafico.

Uso (desde la raiz del proyecto, tras ejecutar las 4 corridas con --csv resultados\\u30, u60, u100 y u200):
    python loadtest/resumir_resultados.py
Salida: tabla en pantalla, resultados/resumen_carga.csv y resultados/grafico_carga.png
(el grafico requiere matplotlib:  pip install matplotlib).
"""
import csv
from pathlib import Path

CARPETA = Path(__file__).resolve().parents[1] / "resultados"
ESCENARIOS = [("Carga normal", 30), ("Escalon 1", 60), ("Escalon 2", 100), ("Estres", 200)]


def agregado(usuarios: int):
    ruta = CARPETA / f"u{usuarios}_stats.csv"
    if not ruta.is_file():
        return None
    for fila in csv.DictReader(ruta.open(encoding="utf-8")):
        if fila["Name"] == "Aggregated":
            return {
                "usuarios": usuarios, "peticiones": int(fila["Request Count"]), "fallos": int(fila["Failure Count"]),
                "rps": float(fila["Requests/s"]), "media": float(fila["Average Response Time"]),
                "mediana": float(fila["50%"]), "p95": float(fila["95%"]), "p99": float(fila["99%"]),
            }
    return None


def main() -> None:
    filas = []
    print(f"{'Escenario':<14}{'Usuarios':>9}{'Peticiones':>11}{'Fallos':>16}{'Req/s':>8}{'Media':>9}{'Mediana':>9}{'p95':>8}{'p99':>8}")
    for nombre, u in ESCENARIOS:
        a = agregado(u)
        if not a:
            print(f"{nombre:<14}{u:>9}   (falta resultados/u{u}_stats.csv)")
            continue
        pct = 100 * a["fallos"] / max(a["peticiones"], 1)
        fallos = f"{a['fallos']} ({pct:.0f} %)" if a["fallos"] else "0"
        print(f"{nombre:<14}{u:>9}{a['peticiones']:>11}{fallos:>16}{a['rps']:>8.1f}{a['media']:>9.0f}{a['mediana']:>9.0f}{a['p95']:>8.0f}{a['p99']:>8.0f}")
        filas.append({"escenario": nombre, **a})
    if not filas:
        return
    with (CARPETA / "resumen_carga.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("Para el grafico instale matplotlib:  pip install matplotlib")
        return
    us = [str(f["usuarios"]) for f in filas]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.8))
    ax1.plot(us, [f["mediana"] for f in filas], marker="o", label="Mediana")
    ax1.plot(us, [f["p95"] for f in filas], marker="o", label="p95")
    ax1.set_yscale("log")
    ax1.set(title="Tiempo de respuesta (ms, escala log)", xlabel="Usuarios concurrentes")
    ax1.legend()
    ax2.bar(us, [100 * f["fallos"] / max(f["peticiones"], 1) for f in filas], color="#8E1B12")
    ax2.set(title="Peticiones fallidas (%)", xlabel="Usuarios concurrentes", ylim=(0, 100))
    fig.tight_layout()
    fig.savefig(CARPETA / "grafico_carga.png", dpi=150)
    print("Grafico: resultados/grafico_carga.png")


if __name__ == "__main__":
    main()

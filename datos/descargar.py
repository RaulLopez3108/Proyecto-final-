from pathlib import Path
import os
import subprocess
import sys


SLUG = "rogii-wellbore-geology-prediction"
DESTINO = Path(__file__).resolve().parent  # Carpeta datos/


def verificar_credenciales() -> None:
    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    tiene_env = bool(
        (os.environ.get("raulleonardo3108") and os.environ.get("KAGGLE_KEY"))
        or os.environ.get("KAGGLE_API_TOKEN")
    )
    if not kaggle_json.exists() and not tiene_env:
        print(
            "Error: No se encontraron credenciales de Kaggle.\n"
            "Coloca kaggle.json en ~/.kaggle/kaggle.json o configura tus variables de entorno de Kaggle.",
            file=sys.stderr,
        )
        sys.exit(1)


def descargar() -> None:
    verificar_credenciales()
    DESTINO.mkdir(parents=True, exist_ok=True)

    comando = [
        "kaggle",
        "competitions",
        "download",
        "-c",
        SLUG,
        "-p",
        str(DESTINO),
        "--unzip",
    ]

    print(f"Descargando competencia '{SLUG}' en {DESTINO}...")
    resultado = subprocess.run(comando, check=False)
    if resultado.returncode != 0:
        print(
            "\nLa descarga falló. Revisa:\n"
            "1. Que hayas entrado a https://www.kaggle.com/competitions/rogii-wellbore-geology-prediction/rules y aceptado las reglas.\n"
            "2. Que tu archivo kaggle.json o KAGGLE_API_TOKEN sea válido.",
            file=sys.stderr,
        )
        sys.exit(resultado.returncode)

    print("\nArchivos descargados correctamente en datos/:")
    for archivo in sorted(DESTINO.iterdir()):
        if archivo.name != "descargar.py":
            print(f" - {archivo.name}")


if __name__ == "__main__":
    descargar()
"""
run_sql_file.py
===============

Pequeña utilidad para ejecutar un archivo .sql contra el servidor.
Sirve cuando no tienes sqlcmd instalado. Divide el archivo por la palabra
clave 'GO' (igual que hace SSMS) y ejecuta cada bloque por separado.

Uso:
    python scripts/run_sql_file.py sql/01_create_databases.sql
    python scripts/run_sql_file.py sql/01_create_databases.sql --database master
"""

import argparse
import re
import sys
from pathlib import Path

import pyodbc

from config import cadena_conexion


def dividir_por_go(texto_sql: str) -> list:
    """
    Divide el SQL en bloques usando 'GO' como separador (mismo comportamiento
    que SSMS y sqlcmd). 'GO' debe ir solo en su línea, no es un keyword T-SQL.
    """
    bloques = re.split(r'(?im)^\s*GO\s*$', texto_sql)
    # Quitamos bloques vacíos.
    return [b.strip() for b in bloques if b.strip()]


def ejecutar_archivo(archivo: Path, database: str = "master") -> None:
    print(f"\n--- Ejecutando {archivo} (db={database}) ---")
    sql = archivo.read_text(encoding="utf-8")
    bloques = dividir_por_go(sql)

    conexion = pyodbc.connect(cadena_conexion(database), autocommit=True)
    cursor = conexion.cursor()

    try:
        for i, bloque in enumerate(bloques, start=1):
            try:
                cursor.execute(bloque)
                # Drenamos cualquier mensaje PRINT y conjuntos de resultados.
                while True:
                    # fetchall si hay resultados, captura PRINTs via messages
                    if cursor.description:
                        rows = cursor.fetchall()
                        if rows:
                            for r in rows[:5]:
                                print(f"  -> {r}")
                            if len(rows) > 5:
                                print(f"  -> ... ({len(rows)} filas)")
                    if not cursor.nextset():
                        break
            except pyodbc.Error as e:
                print(f"  [Bloque {i}] ERROR: {e}")
                raise
        print(f"  OK ({len(bloques)} bloques ejecutados)")
    finally:
        cursor.close()
        conexion.close()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("archivo", help="Ruta del .sql a ejecutar")
    p.add_argument(
        "--database",
        default="master",
        help="Base de datos inicial de conexión (default: master)",
    )
    args = p.parse_args()

    archivo = Path(args.archivo)
    if not archivo.exists():
        print(f"Error: no existe {archivo}")
        sys.exit(1)

    try:
        ejecutar_archivo(archivo, args.database)
    except pyodbc.Error:
        sys.exit(2)


if __name__ == "__main__":
    main()

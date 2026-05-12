"""
insertar_libro.py
=================

Añade un libro nuevo a UNA biblioteca. Usa consultas parametrizadas para
evitar problemas con comillas o caracteres especiales en los títulos.

Uso por argumentos:
    python insertar_libro.py --biblioteca sur --isbn 978-84-100 \
        --titulo "El Aleph" --autor "Jorge Luis Borges" --estado LIBRE

Uso interactivo (sin argumentos):
    python insertar_libro.py
    -> el script va preguntando uno a uno.
"""

import argparse
import sys
import pyodbc

from config import BIBLIOTECAS, cadena_conexion, biblioteca_por_clave


ESTADOS_VALIDOS = ("LIBRE", "RESERVADO")


def parsear_argumentos():
    p = argparse.ArgumentParser(
        description="Inserta un libro nuevo en la biblioteca indicada."
    )
    p.add_argument(
        "--biblioteca",
        choices=[b["clave"] for b in BIBLIOTECAS],
        help="Biblioteca destino (central/norte/sur).",
    )
    p.add_argument("--isbn",   help="ISBN del libro.")
    p.add_argument("--titulo", help="Título del libro.")
    p.add_argument("--autor",  help="Autor del libro (opcional).")
    p.add_argument(
        "--estado",
        choices=ESTADOS_VALIDOS,
        default="LIBRE",
        help="Estado inicial (por defecto LIBRE).",
    )
    return p.parse_args()


def pedir_si_falta(valor, mensaje, obligatorio=True, opciones=None):
    if valor:
        return valor
    while True:
        respuesta = input(mensaje).strip()
        if not respuesta and not obligatorio:
            return None
        if not respuesta:
            print("  -> No puede estar vacío.")
            continue
        if opciones and respuesta.upper() not in [o.upper() for o in opciones]:
            print(f"  -> Opciones válidas: {', '.join(opciones)}")
            continue
        return respuesta


def insertar(biblioteca: dict, isbn: str, titulo: str, autor: str, estado: str) -> int:
    """Inserta el libro y devuelve el id generado."""
    conexion = pyodbc.connect(cadena_conexion(biblioteca["database"]))
    try:
        cursor = conexion.cursor()
        cursor.execute(
            """INSERT INTO dbo.libros (isbn, titulo, autor, estado)
               OUTPUT INSERTED.id
               VALUES (?, ?, ?, ?)""",
            isbn, titulo, autor, estado,
        )
        nuevo_id = cursor.fetchone()[0]
        conexion.commit()
        return nuevo_id
    finally:
        conexion.close()


def main() -> int:
    args = parsear_argumentos()

    biblioteca_clave = pedir_si_falta(
        args.biblioteca,
        "Biblioteca (central/norte/sur): ",
        opciones=[b["clave"] for b in BIBLIOTECAS],
    )
    isbn   = pedir_si_falta(args.isbn,   "ISBN: ")
    titulo = pedir_si_falta(args.titulo, "Título: ")
    autor  = pedir_si_falta(args.autor,  "Autor (puede dejarse vacío): ", obligatorio=False)
    estado = pedir_si_falta(args.estado, "Estado inicial (LIBRE/RESERVADO) [LIBRE]: ",
                            obligatorio=False, opciones=ESTADOS_VALIDOS) or "LIBRE"
    estado = estado.upper()

    try:
        biblioteca = biblioteca_por_clave(biblioteca_clave)
        nuevo_id = insertar(biblioteca, isbn, titulo, autor, estado)
        print(f"OK. Libro insertado en {biblioteca['nombre']} con id = {nuevo_id}.")
        print(f"  ISBN: {isbn} | Título: {titulo} | Estado: {estado}")
        return 0
    except ValueError as e:
        print(f"Error: {e}")
        return 1
    except pyodbc.Error as e:
        print(f"Error de base de datos: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

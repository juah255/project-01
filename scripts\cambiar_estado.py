"""
cambiar_estado.py
=================

Cambia el estado de un libro (LIBRE <-> RESERVADO) en UNA biblioteca y
registra el cambio en historial_estados — todo dentro de una transacción
para que las dos operaciones ocurran juntas o no ocurran en absoluto.

Uso:
    python cambiar_estado.py --biblioteca central --isbn 978-84-001 --nuevo RESERVADO
    python cambiar_estado.py --biblioteca norte   --isbn 978-84-001 --nuevo LIBRE

Si no se pasa ningún argumento, entra en modo interactivo y va preguntando.
"""

import argparse
import sys
import pyodbc

from config import BIBLIOTECAS, cadena_conexion, biblioteca_por_clave


ESTADOS_VALIDOS = ("LIBRE", "RESERVADO")


def parsear_argumentos():
    p = argparse.ArgumentParser(
        description="Cambia el estado de un libro y deja registro en historial."
    )
    p.add_argument(
        "--biblioteca",
        choices=[b["clave"] for b in BIBLIOTECAS],
        help="Biblioteca donde está el libro (central/norte/sur).",
    )
    p.add_argument("--isbn",  help="ISBN del libro a modificar.")
    p.add_argument(
        "--nuevo",
        choices=ESTADOS_VALIDOS,
        help="Nuevo estado (LIBRE o RESERVADO).",
    )
    return p.parse_args()


def pedir_si_falta(valor: str, mensaje: str, opciones=None) -> str:
    """Devuelve el valor si ya está; si no, lo pide por consola."""
    if valor:
        return valor
    while True:
        respuesta = input(mensaje).strip()
        if not respuesta:
            print("  -> No puede estar vacío.")
            continue
        if opciones and respuesta.lower() not in [o.lower() for o in opciones]:
            print(f"  -> Opciones válidas: {', '.join(opciones)}")
            continue
        return respuesta


def cambiar_estado(biblioteca: dict, isbn: str, nuevo_estado: str) -> None:
    """
    Lógica principal. Abre una transacción, hace el UPDATE y el INSERT, y
    confirma con COMMIT. Si algo falla, hace ROLLBACK y re-lanza el error.
    """
    # autocommit=False es lo importante para tener una transacción real.
    conexion = pyodbc.connect(cadena_conexion(biblioteca["database"]), autocommit=False)
    cursor = conexion.cursor()

    try:
        # 1) Buscamos el libro y su estado actual.
        cursor.execute(
            "SELECT id, estado FROM dbo.libros WHERE isbn = ?",
            isbn,
        )
        fila = cursor.fetchone()
        if fila is None:
            raise ValueError(
                f"No existe ningún libro con ISBN {isbn} en {biblioteca['nombre']}."
            )

        libro_id        = fila.id
        estado_anterior = fila.estado

        if estado_anterior == nuevo_estado:
            # No tiene sentido registrar un cambio que no cambia nada.
            print(f"El libro ya estaba en estado {estado_anterior}. No se hace nada.")
            conexion.rollback()
            return

        # 2) UPDATE del libro.
        cursor.execute(
            "UPDATE dbo.libros SET estado = ? WHERE id = ?",
            nuevo_estado, libro_id,
        )

        # 3) INSERT del registro de auditoría.
        cursor.execute(
            """INSERT INTO dbo.historial_estados
                   (libro_id, estado_anterior, estado_nuevo)
               VALUES (?, ?, ?)""",
            libro_id, estado_anterior, nuevo_estado,
        )

        # 4) Confirmamos toda la transacción.
        conexion.commit()

        print(f"OK. ISBN {isbn} en {biblioteca['nombre']}: "
              f"{estado_anterior} -> {nuevo_estado}.")
        print("Cambio registrado en historial_estados.")

    except Exception:
        # Si algo sale mal, deshacemos TODO. Ni el UPDATE ni el INSERT quedan.
        conexion.rollback()
        raise
    finally:
        conexion.close()


def main() -> int:
    args = parsear_argumentos()

    biblioteca_clave = pedir_si_falta(
        args.biblioteca,
        "Biblioteca (central/norte/sur): ",
        [b["clave"] for b in BIBLIOTECAS],
    )
    isbn = pedir_si_falta(args.isbn, "ISBN: ")
    nuevo_estado = pedir_si_falta(
        args.nuevo,
        "Nuevo estado (LIBRE/RESERVADO): ",
        ESTADOS_VALIDOS,
    ).upper()

    try:
        biblioteca = biblioteca_por_clave(biblioteca_clave)
        cambiar_estado(biblioteca, isbn, nuevo_estado)
        return 0
    except ValueError as e:
        print(f"Error: {e}")
        return 1
    except pyodbc.Error as e:
        print(f"Error de base de datos: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

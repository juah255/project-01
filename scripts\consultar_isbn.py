"""
consultar_isbn.py
=================

Script PRINCIPAL del sistema: dado un ISBN, consulta las TRES bibliotecas
y muestra en qué ubicaciones está el libro y si está LIBRE o RESERVADO.

Uso:
    python consultar_isbn.py 978-84-001

Si una biblioteca está caída (su base de datos offline o el servidor no
responde), el script no falla: simplemente reporta esa biblioteca como
"no disponible" y sigue con las demás. Eso es justo el comportamiento
que se demuestra en la simulación de fallo.
"""

import sys
import pyodbc
from tabulate import tabulate

# Importamos la configuración. Ojo: este import asume que ejecutas el
# script desde la raíz del proyecto (p.ej.  python scripts\consultar_isbn.py).
# Si lo ejecutas desde dentro de scripts\, también funciona porque scripts\
# está en el sys.path implícito de Python.
from config import BIBLIOTECAS, cadena_conexion


# -----------------------------------------------------------------------------
# Consulta SQL que se ejecuta IGUAL en las tres bases.
# Está parametrizada (el ? se sustituye por el ISBN al ejecutar).
# Eso evita inyección SQL y deja que el driver se encargue del escape.
# -----------------------------------------------------------------------------
SQL_BUSCAR_POR_ISBN = """
    SELECT titulo, autor, estado
    FROM dbo.libros
    WHERE isbn = ?
"""


def _mensaje_error_corto(exc: pyodbc.Error) -> str:
    """
    pyodbc puede devolver varios mensajes encadenados con '; '. Aquí elegimos
    el más útil para diagnosticar: si la base está offline (error 4060),
    decimos eso. Si no, devolvemos el primer mensaje sin todos los códigos
    técnicos.
    """
    texto = str(exc)
    if "4060" in texto or "Cannot open database" in texto:
        return "La base de datos está fuera de línea (offline) o no es accesible."
    if "08001" in texto or "timeout" in texto.lower() or "no such host" in texto.lower():
        return "El servidor no responde (timeout o red no disponible)."
    # Fallback: extraemos el primer mensaje legible entre corchetes [SQL Server]...
    import re
    m = re.search(r"\[SQL Server\]([^[]+?)(?:\(\d+\)|$|;)", texto)
    if m:
        return m.group(1).strip()
    # Último recurso: cortamos el texto a 120 caracteres.
    return texto[:120].rstrip("; ")


def consultar_una_biblioteca(biblioteca: dict, isbn: str) -> dict:
    """
    Consulta UNA biblioteca y devuelve un diccionario con el resultado.

    El diccionario siempre tiene la misma forma (para que el resto del
    código no tenga que diferenciar entre éxito y error):

        {
            "biblioteca":  "Biblioteca Central",
            "titulo":      "Don Quijote..."   |  None,
            "autor":       "Cervantes"        |  None,
            "estado":      "LIBRE" | "RESERVADO" | "NO ENCONTRADO" | "NO DISPONIBLE",
            "error":       None  |  "mensaje técnico del error"
        }
    """
    conexion = None
    try:
        # Abrimos la conexión (timeout corto, ver config.py).
        conexion = pyodbc.connect(cadena_conexion(biblioteca["database"]))
        cursor = conexion.cursor()
        cursor.execute(SQL_BUSCAR_POR_ISBN, isbn)
        fila = cursor.fetchone()

        if fila is None:
            # La consulta funcionó pero el libro no está en esta biblioteca.
            return {
                "biblioteca": biblioteca["nombre"],
                "titulo": "—",
                "autor": "—",
                "estado": "NO ENCONTRADO",
                "error": None,
            }

        return {
            "biblioteca": biblioteca["nombre"],
            "titulo": fila.titulo,
            "autor": fila.autor or "—",
            "estado": fila.estado,
            "error": None,
        }

    except pyodbc.Error as exc:
        # Capturamos cualquier error de conexión o de SQL.
        # En la demo se ve, por ejemplo, cuando la base está OFFLINE.
        return {
            "biblioteca": biblioteca["nombre"],
            "titulo": "—",
            "autor": "—",
            "estado": "NO DISPONIBLE",
            "error": _mensaje_error_corto(exc),
        }

    finally:
        if conexion is not None:
            conexion.close()


def imprimir_resultados(isbn: str, resultados: list) -> None:
    """Muestra los resultados en una tabla legible y un pequeño resumen."""

    print(f"\nBuscando ISBN {isbn} en {len(resultados)} bibliotecas...\n")

    # Preparamos las filas para tabulate.
    filas_tabla = [
        [r["biblioteca"], r["titulo"], r["autor"], r["estado"]]
        for r in resultados
    ]
    print(tabulate(
        filas_tabla,
        headers=["Biblioteca", "Título", "Autor", "Estado"],
        tablefmt="grid",
    ))

    # Conteos para el resumen.
    libres        = sum(1 for r in resultados if r["estado"] == "LIBRE")
    reservados    = sum(1 for r in resultados if r["estado"] == "RESERVADO")
    no_encontrado = sum(1 for r in resultados if r["estado"] == "NO ENCONTRADO")
    no_disp       = sum(1 for r in resultados if r["estado"] == "NO DISPONIBLE")

    print()
    print(f"Resumen: {libres} ejemplar(es) disponible(s), "
          f"{reservados} reservado(s), "
          f"{no_encontrado} sin ejemplar, "
          f"{no_disp} biblioteca(s) no respondieron.")

    # Detalle de errores técnicos (útil para diagnosticar caídas).
    errores = [r for r in resultados if r["error"]]
    if errores:
        print("\nDetalle de bibliotecas no disponibles:")
        for r in errores:
            print(f"  - {r['biblioteca']}: {r['error']}")


def main() -> int:
    # Validación básica del argumento.
    if len(sys.argv) != 2:
        print("Uso: python consultar_isbn.py <ISBN>")
        print("Ejemplo: python consultar_isbn.py 978-84-001")
        return 2

    isbn = sys.argv[1].strip()
    if not isbn:
        print("Error: el ISBN no puede estar vacío.")
        return 2

    # Consultamos las tres bibliotecas, una detrás de otra.
    # (Sí, podría hacerse en paralelo con threads — pero la idea es que sea
    # didáctico y se vea claramente UNA consulta por base.)
    resultados = [consultar_una_biblioteca(b, isbn) for b in BIBLIOTECAS]

    imprimir_resultados(isbn, resultados)
    return 0


if __name__ == "__main__":
    sys.exit(main())

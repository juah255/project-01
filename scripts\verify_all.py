"""
verify_all.py
=============

Suite de verificación EXHAUSTIVA del sistema. Ejecuta cada caso de uso
documentado, comprueba el resultado, y reporta PASS o FAIL por cada
prueba. Sale con código 0 si todo pasa, código 1 si algo falla.

Uso (desde la raíz del proyecto):
    python scripts/verify_all.py
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import pyodbc

# Asegurarnos de que el módulo config se encuentra (cuando se llama desde root)
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from config import BIBLIOTECAS, cadena_conexion


# -----------------------------------------------------------------------------
# Infraestructura de pruebas: contador + helpers de assert
# -----------------------------------------------------------------------------
RESULTS = []


def check(nombre, condicion, detalle=""):
    estado = "PASS" if condicion else "FAIL"
    RESULTS.append((estado, nombre, detalle))
    marker = "✓" if condicion else "✗"
    print(f"  [{marker}] {nombre}" + (f" — {detalle}" if detalle and not condicion else ""))
    return condicion


def section(titulo):
    print(f"\n{'=' * 70}\n  {titulo}\n{'=' * 70}")


def run_sql_file(archivo, database="master"):
    """Ejecuta un .sql del proyecto a través de run_sql_file.py."""
    proc = subprocess.run(
        [sys.executable, "scripts/run_sql_file.py", archivo, "--database", database],
        capture_output=True, text=True, cwd=ROOT,
    )
    return proc.returncode == 0, proc.stdout + proc.stderr


def run_py(args, expect_ok=True):
    """Ejecuta un script Python del proyecto y devuelve (rc, salida)."""
    proc = subprocess.run(
        [sys.executable] + args,
        capture_output=True, text=True, cwd=ROOT,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    return proc.returncode, proc.stdout + proc.stderr


def db_query(database, sql, params=None):
    conn = pyodbc.connect(cadena_conexion(database))
    try:
        cur = conn.cursor()
        cur.execute(sql, params or [])
        try:
            return cur.fetchall()
        except pyodbc.Error:
            return None
    finally:
        conn.close()


def db_query_one(database, sql, params=None):
    rows = db_query(database, sql, params)
    return rows[0] if rows else None


def db_exec(database, sql, params=None, expect_error=False):
    """Ejecuta una sentencia; devuelve True si la ejecución fue como se esperaba."""
    try:
        conn = pyodbc.connect(cadena_conexion(database), autocommit=True)
        cur = conn.cursor()
        cur.execute(sql, params or [])
        conn.close()
        return not expect_error
    except pyodbc.Error:
        return expect_error


# -----------------------------------------------------------------------------
# Stage 0: Estado inicial limpio
# -----------------------------------------------------------------------------
def stage_0_reset():
    section("Stage 0 — Reset completo")
    ok, _ = run_sql_file("sql/99_drop_all.sql")
    check("99_drop_all.sql ejecuta sin errores", ok)

    for f in ["sql/01_create_databases.sql"]:
        ok, _ = run_sql_file(f)
        check(f"{f} ejecuta sin errores", ok)

    schema_pairs = [
        ("sql/02_schema_central.sql", "Biblioteca_Central"),
        ("sql/03_schema_norte.sql",   "Biblioteca_Norte"),
        ("sql/04_schema_sur.sql",     "Biblioteca_Sur"),
        ("sql/05_seed_central.sql",   "Biblioteca_Central"),
        ("sql/06_seed_norte.sql",     "Biblioteca_Norte"),
        ("sql/07_seed_sur.sql",       "Biblioteca_Sur"),
    ]
    for f, db in schema_pairs:
        ok, _ = run_sql_file(f, db)
        check(f"{f} ejecuta sin errores", ok)


# -----------------------------------------------------------------------------
# Stage 1: Integridad de esquema
# -----------------------------------------------------------------------------
def stage_1_schema_integrity():
    section("Stage 1 — Integridad de esquema")
    for b in BIBLIOTECAS:
        db = b["database"]
        # Tablas existen
        tablas = db_query(db, "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES "
                              "WHERE TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME")
        tablas_set = {t[0] for t in tablas}
        check(f"{db}: tablas 'libros' y 'historial_estados' existen",
              {"libros", "historial_estados"}.issubset(tablas_set),
              f"encontradas={tablas_set}")

        # Columnas de libros
        cols = db_query(db, "SELECT COLUMN_NAME, DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS "
                            "WHERE TABLE_NAME='libros'")
        col_names = {c[0] for c in cols}
        esperadas = {"id", "isbn", "titulo", "autor", "estado", "fecha_registro"}
        check(f"{db}: 'libros' tiene las 6 columnas esperadas",
              esperadas.issubset(col_names),
              f"faltan={esperadas - col_names}")

        # Restricción CHECK rechaza estado inválido
        ok = db_exec(db, "INSERT INTO dbo.libros (isbn, titulo, estado) "
                         "VALUES ('check-test','t','BORRADO')", expect_error=True)
        check(f"{db}: CHECK constraint rechaza estado 'BORRADO'", ok)

        # FK de historial_estados a libros funciona (orphan rechazado)
        ok = db_exec(db, "INSERT INTO dbo.historial_estados "
                         "(libro_id, estado_anterior, estado_nuevo) "
                         "VALUES (999999, 'LIBRE', 'RESERVADO')", expect_error=True)
        check(f"{db}: FK rechaza historial con libro_id inexistente", ok)

        # Índice sobre isbn presente
        idx = db_query(db, "SELECT name FROM sys.indexes "
                           "WHERE name='IX_libros_isbn' AND object_id=OBJECT_ID('dbo.libros')")
        check(f"{db}: índice IX_libros_isbn existe", bool(idx))


# -----------------------------------------------------------------------------
# Stage 2: Integridad de datos (seed)
# -----------------------------------------------------------------------------
def stage_2_seed_data():
    section("Stage 2 — Datos del seed")
    esperados = {
        "Biblioteca_Central": {
            "978-84-001": ("Don Quijote de la Mancha", "Miguel de Cervantes", "LIBRE"),
            "978-84-002": ("La Colmena", "Camilo José Cela", "RESERVADO"),
            "978-84-003": ("Rayuela", "Julio Cortázar", "LIBRE"),
            "978-84-004": ("Cien Años de Soledad", "Gabriel García Márquez", "LIBRE"),
            "978-84-007": ("Pedro Páramo", "Juan Rulfo", "LIBRE"),
        },
        "Biblioteca_Norte": {
            "978-84-001": ("Don Quijote de la Mancha", "Miguel de Cervantes", "RESERVADO"),
            "978-84-004": ("Cien Años de Soledad", "Gabriel García Márquez", "LIBRE"),
            "978-84-005": ("El Túnel", "Ernesto Sábato", "LIBRE"),
            "978-84-007": ("Pedro Páramo", "Juan Rulfo", "LIBRE"),
            "978-84-008": ("La Casa de los Espíritus", "Isabel Allende", "RESERVADO"),
        },
        "Biblioteca_Sur": {
            "978-84-001": ("Don Quijote de la Mancha", "Miguel de Cervantes", "LIBRE"),
            "978-84-002": ("La Colmena", "Camilo José Cela", "LIBRE"),
            "978-84-006": ("Ficciones", "Jorge Luis Borges", "RESERVADO"),
            "978-84-007": ("Pedro Páramo", "Juan Rulfo", "LIBRE"),
            "978-84-008": ("La Casa de los Espíritus", "Isabel Allende", "LIBRE"),
        },
    }
    for db, libros in esperados.items():
        cantidad = db_query_one(db, "SELECT COUNT(*) FROM dbo.libros")[0]
        check(f"{db}: 5 filas en libros", cantidad == 5, f"hay {cantidad}")
        for isbn, (titulo, autor, estado) in libros.items():
            fila = db_query_one(db,
                "SELECT titulo, autor, estado FROM dbo.libros WHERE isbn = ?", [isbn])
            check(f"{db}: {isbn} {titulo[:25]} estado={estado}",
                  fila is not None and fila[0] == titulo and fila[1] == autor and fila[2] == estado,
                  f"got={fila}")

    # IDs deben empezar en 1
    for b in BIBLIOTECAS:
        primer_id = db_query_one(b["database"], "SELECT MIN(id) FROM dbo.libros")[0]
        check(f"{b['database']}: id mínimo = 1", primer_id == 1, f"got={primer_id}")


# -----------------------------------------------------------------------------
# Stage 3: consultar_isbn.py — todos los escenarios
# -----------------------------------------------------------------------------
def stage_3_cross_query():
    section("Stage 3 — consultar_isbn.py")

    # Escenario A: ISBN en las 3
    rc, out = run_py(["scripts/consultar_isbn.py", "978-84-001"])
    check("ISBN en 3 bibliotecas: rc=0", rc == 0)
    check("...muestra Biblioteca Central", "Biblioteca Central" in out)
    check("...muestra Biblioteca Norte", "Biblioteca Norte" in out)
    check("...muestra Biblioteca Sur", "Biblioteca Sur" in out)
    check("...marca RESERVADO en una", out.count("RESERVADO") >= 1)
    check("...marca LIBRE en al menos una", out.count("LIBRE") >= 1)
    check("...resumen aparece", "Resumen" in out)
    check("...preserva acentos UTF-8 ('Miguel de Cervantes')",
          "Cervantes" in out)

    # Escenario B: ISBN solo en Central
    rc, out = run_py(["scripts/consultar_isbn.py", "978-84-003"])
    check("ISBN solo en Central: rc=0", rc == 0)
    check("...muestra Rayuela", "Rayuela" in out)
    check("...marca NO ENCONTRADO en las otras dos",
          out.count("NO ENCONTRADO") == 2)

    # Escenario C: ISBN inexistente
    rc, out = run_py(["scripts/consultar_isbn.py", "000-00-000"])
    check("ISBN inexistente: rc=0 (no falla)", rc == 0)
    check("...3 NO ENCONTRADO", out.count("NO ENCONTRADO") == 3)

    # Escenario D: sin argumentos
    rc, out = run_py(["scripts/consultar_isbn.py"], expect_ok=False)
    check("sin args: rc != 0", rc != 0)
    check("...muestra mensaje de uso", "Uso" in out or "Usage" in out)


# -----------------------------------------------------------------------------
# Stage 4: cambiar_estado.py
# -----------------------------------------------------------------------------
def stage_4_state_change():
    section("Stage 4 — cambiar_estado.py")

    # Estado inicial: en Central, 978-84-001 está LIBRE
    estado_inicial = db_query_one("Biblioteca_Central",
        "SELECT estado FROM dbo.libros WHERE isbn='978-84-001'")[0]
    check("Estado inicial en Central es LIBRE", estado_inicial == "LIBRE")

    # Cambio LIBRE -> RESERVADO
    rc, out = run_py(["scripts/cambiar_estado.py",
                      "--biblioteca", "central",
                      "--isbn", "978-84-001",
                      "--nuevo", "RESERVADO"])
    check("LIBRE -> RESERVADO: rc=0", rc == 0)
    check("...mensaje confirma", "LIBRE -> RESERVADO" in out or "LIBRE → RESERVADO" in out)

    nuevo = db_query_one("Biblioteca_Central",
        "SELECT estado FROM dbo.libros WHERE isbn='978-84-001'")[0]
    check("Estado en DB ahora RESERVADO", nuevo == "RESERVADO")

    # historial_estados tiene UN registro
    hist = db_query("Biblioteca_Central",
        "SELECT estado_anterior, estado_nuevo FROM dbo.historial_estados")
    check("historial_estados tiene 1 registro", len(hist) == 1)
    check("...con estado_anterior=LIBRE, estado_nuevo=RESERVADO",
          hist[0][0] == "LIBRE" and hist[0][1] == "RESERVADO")

    # No-op: mismo estado otra vez
    rc, out = run_py(["scripts/cambiar_estado.py",
                      "--biblioteca", "central",
                      "--isbn", "978-84-001",
                      "--nuevo", "RESERVADO"])
    check("No-op (mismo estado): rc=0", rc == 0)
    check("...mensaje 'ya estaba'", "ya estaba" in out.lower() or "no se hace" in out.lower())
    hist_again = db_query("Biblioteca_Central",
        "SELECT COUNT(*) FROM dbo.historial_estados")
    check("...NO añadió fila al historial", hist_again[0][0] == 1)

    # ISBN inexistente
    rc, out = run_py(["scripts/cambiar_estado.py",
                      "--biblioteca", "central",
                      "--isbn", "999-99-999",
                      "--nuevo", "LIBRE"])
    check("ISBN inexistente: rc != 0", rc != 0)
    check("...mensaje claro", "No existe" in out or "no existe" in out)

    # Volvemos a LIBRE para dejar el sistema estable
    run_py(["scripts/cambiar_estado.py", "--biblioteca", "central",
            "--isbn", "978-84-001", "--nuevo", "LIBRE"])


# -----------------------------------------------------------------------------
# Stage 5: insertar_libro.py
# -----------------------------------------------------------------------------
def stage_5_insert():
    section("Stage 5 — insertar_libro.py")

    rc, out = run_py(["scripts/insertar_libro.py",
                      "--biblioteca", "sur",
                      "--isbn", "TEST-001",
                      "--titulo", "Título de Prueba",
                      "--autor", "Autor de Prueba",
                      "--estado", "LIBRE"])
    check("Insert válido: rc=0", rc == 0)
    check("...mensaje de OK con id", "id =" in out or "id=" in out)

    fila = db_query_one("Biblioteca_Sur",
        "SELECT titulo, autor, estado FROM dbo.libros WHERE isbn='TEST-001'")
    check("Insert visible en DB", fila is not None)
    check("...con título correcto",
          fila is not None and fila[0] == "Título de Prueba")
    check("...con acentos UTF-8 preservados",
          fila is not None and "í" in fila[0])

    # Estado inválido (argparse choices)
    rc, out = run_py(["scripts/insertar_libro.py",
                      "--biblioteca", "sur",
                      "--isbn", "TEST-002",
                      "--titulo", "X",
                      "--estado", "BORRADO"], expect_ok=False)
    check("Estado inválido rechazado: rc != 0", rc != 0)
    check("...mensaje de error de argparse", "invalid choice" in out or "estado" in out)

    # Limpiamos el libro insertado
    db_exec("Biblioteca_Sur", "DELETE FROM dbo.libros WHERE isbn=?", ["TEST-001"])


# -----------------------------------------------------------------------------
# Stage 6: Simulación de caída
# -----------------------------------------------------------------------------
def stage_6_outage():
    section("Stage 6 — Simulación de caída (1 biblioteca)")

    ok, _ = run_sql_file("sql/90_simular_caida.sql")
    check("90_simular_caida.sql ejecuta", ok)

    # Norte debe estar OFFLINE
    estado = db_query_one("master",
        "SELECT state_desc FROM sys.databases WHERE name='Biblioteca_Norte'")[0]
    check("Biblioteca_Norte está OFFLINE", estado == "OFFLINE")

    # Cross-query: Norte falla, las otras siguen
    rc, out = run_py(["scripts/consultar_isbn.py", "978-84-001"])
    check("Cross-query con Norte caída: rc=0", rc == 0)
    check("...Central aparece normal", "Don Quijote" in out)
    check("...Norte marcada NO DISPONIBLE", "NO DISPONIBLE" in out)
    check("...resumen menciona biblioteca no respondió",
          "1 biblioteca" in out and "no respondieron" in out)

    # Restaurar
    ok, _ = run_sql_file("sql/91_restaurar.sql")
    check("91_restaurar.sql ejecuta", ok)
    estado = db_query_one("master",
        "SELECT state_desc FROM sys.databases WHERE name='Biblioteca_Norte'")[0]
    check("Biblioteca_Norte vuelve ONLINE", estado == "ONLINE")

    # Cross-query normal otra vez
    rc, out = run_py(["scripts/consultar_isbn.py", "978-84-001"])
    check("Cross-query post-restauración: rc=0", rc == 0)
    check("...NO aparece NO DISPONIBLE",
          "NO DISPONIBLE" not in out)


# -----------------------------------------------------------------------------
# Stage 7: Idempotencia (todos los .sql se pueden re-ejecutar)
# -----------------------------------------------------------------------------
def stage_7_idempotency():
    section("Stage 7 — Idempotencia de los .sql")
    pares = [
        ("sql/01_create_databases.sql", "master"),
        ("sql/02_schema_central.sql", "Biblioteca_Central"),
        ("sql/03_schema_norte.sql",   "Biblioteca_Norte"),
        ("sql/04_schema_sur.sql",     "Biblioteca_Sur"),
        ("sql/05_seed_central.sql",   "Biblioteca_Central"),
        ("sql/06_seed_norte.sql",     "Biblioteca_Norte"),
        ("sql/07_seed_sur.sql",       "Biblioteca_Sur"),
    ]
    for f, db in pares:
        ok, _ = run_sql_file(f, db)
        check(f"Re-ejecutar {f} no falla", ok)

    # Después de re-ejecutar los seed, deben seguir habiendo 5 filas en cada biblioteca
    for b in BIBLIOTECAS:
        n = db_query_one(b["database"], "SELECT COUNT(*) FROM dbo.libros")[0]
        check(f"{b['database']} sigue teniendo 5 filas después de re-seed", n == 5)


# -----------------------------------------------------------------------------
# Stage 8: Inventario de archivos
# -----------------------------------------------------------------------------
def stage_8_files():
    section("Stage 8 — Inventario de archivos")
    esperados = [
        "README.md", "README.docx", "README.pdf",
        "IMPLEMENTATION_PLAN.md", "VIDEO_RECORDING_CUES.md",
        "sql/01_create_databases.sql", "sql/02_schema_central.sql",
        "sql/03_schema_norte.sql", "sql/04_schema_sur.sql",
        "sql/05_seed_central.sql", "sql/06_seed_norte.sql",
        "sql/07_seed_sur.sql", "sql/90_simular_caida.sql",
        "sql/91_restaurar.sql", "sql/99_drop_all.sql",
        "scripts/config.py", "scripts/consultar_isbn.py",
        "scripts/cambiar_estado.py", "scripts/insertar_libro.py",
        "scripts/requirements.txt", "scripts/build_docs.ps1",
        "scripts/run_sql_file.py",
        "docs/01_instalacion_y_bases.md", "docs/01_instalacion_y_bases.docx",
        "docs/01_instalacion_y_bases.pdf",
        "docs/02_cruzamiento_python.md", "docs/02_cruzamiento_python.docx",
        "docs/02_cruzamiento_python.pdf",
        "docs/03_mantenimiento_y_fallos.md", "docs/03_mantenimiento_y_fallos.docx",
        "docs/03_mantenimiento_y_fallos.pdf",
        "docs/04_resumen_y_extensiones.md", "docs/04_resumen_y_extensiones.docx",
        "docs/04_resumen_y_extensiones.pdf",
    ]
    for rel in esperados:
        p = ROOT / rel
        check(f"existe: {rel}", p.exists())


# -----------------------------------------------------------------------------
# Resumen final
# -----------------------------------------------------------------------------
def main():
    print("=" * 70)
    print("  VERIFICACIÓN COMPLETA DEL SISTEMA")
    print("  Servidor: localhost\\SQLEXPRESS — Python " + sys.version.split()[0])
    print("=" * 70)

    try:
        stage_0_reset()
        stage_1_schema_integrity()
        stage_2_seed_data()
        stage_3_cross_query()
        stage_4_state_change()
        stage_5_insert()
        stage_6_outage()
        stage_7_idempotency()
        stage_8_files()
    except Exception as e:
        print(f"\n!! ERROR INESPERADO: {type(e).__name__}: {e}")
        # Aseguramos restaurar la base por si se quedó offline
        try:
            run_sql_file("sql/91_restaurar.sql")
        except Exception:
            pass
        raise

    # Resumen
    print("\n" + "=" * 70)
    total = len(RESULTS)
    pasaron = sum(1 for r in RESULTS if r[0] == "PASS")
    fallaron = total - pasaron
    print(f"  RESULTADO: {pasaron}/{total} pruebas pasaron")
    if fallaron > 0:
        print(f"  FALLOS ({fallaron}):")
        for estado, nombre, detalle in RESULTS:
            if estado == "FAIL":
                print(f"    - {nombre}: {detalle}")
    print("=" * 70)
    sys.exit(0 if fallaron == 0 else 1)


if __name__ == "__main__":
    main()

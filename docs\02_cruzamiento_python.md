# Guía 2 — Script de Cruzamiento por ISBN

**Tiempo estimado:** 25–35 minutos de lectura + práctica
**Antes de empezar:** Haber terminado la [Guía 1](01_instalacion_y_bases.md) y haber confirmado que `python scripts\verify_all.py` da 131/131.

En esta guía:

1. Veremos cómo Python se conecta a las tres bases a la vez.
2. Leeremos línea por línea los archivos `config.py` y `consultar_isbn.py`.
3. Probaremos el cruzamiento con varios ISBNs (libro en las 3, libro en 1, libro que no existe).

Al terminar tendrás el sistema **funcionando**: introduces un ISBN y ves dónde está el libro y si está libre o reservado.

---

## Índice

1. [La idea del cruzamiento](#1-la-idea-del-cruzamiento)
2. [El archivo `config.py` línea por línea](#2-el-archivo-configpy-linea-por-linea)
3. [El archivo `consultar_isbn.py` línea por línea](#3-el-archivo-consultar_isbnpy-linea-por-linea)
4. [Probarlo: cuatro escenarios](#4-probarlo-cuatro-escenarios)
5. [Errores comunes](#5-errores-comunes)
6. [Cómo extender este paso](#6-como-extender-este-paso)

---

<a name="1-la-idea-del-cruzamiento"></a>
## 1. La idea del cruzamiento

> "Cruzamiento" suena complicado pero en la práctica son **tres conexiones SQL distintas + un poco de pegamento Python**.

El script `consultar_isbn.py` hace esto, en orden:

```
   Usuario escribe:  python consultar_isbn.py 978-84-001
                                  │
                                  ▼
            ┌──────────────────────────────────┐
            │ 1) Leer ISBN del argumento       │
            └──────────────┬───────────────────┘
                           │
            ┌──────────────▼───────────────────┐
            │ 2) Para CADA biblioteca:         │
            │     a. Abrir conexión            │
            │     b. SELECT ... WHERE isbn = ? │
            │     c. Guardar resultado         │
            │     d. Cerrar conexión           │
            └──────────────┬───────────────────┘
                           │
            ┌──────────────▼───────────────────┐
            │ 3) Imprimir tabla con resultados │
            │    + resumen (cuántos LIBRE,     │
            │    cuántos RESERVADO, etc.)      │
            └──────────────────────────────────┘
```

**Lo importante:** la **misma consulta SQL** se ejecuta en las tres bases. Por eso el esquema tiene que ser idéntico en todas — si en una biblioteca la columna se llamara `estado_libro` en vez de `estado`, el SQL no funcionaría ahí.

---

<a name="2-el-archivo-configpy-linea-por-linea"></a>
## 2. El archivo `config.py` línea por línea

Este es el **único** archivo de configuración del proyecto. Si algo cambia en tu entorno (nombre del servidor, driver…), aquí es donde tocas.

Abre `scripts\config.py` en cualquier editor (Notepad sirve). Vamos por bloques.

### Bloque 1: parámetros de conexión

```python
SERVER = r"localhost\SQLEXPRESS"
DRIVER = "{ODBC Driver 18 for SQL Server}"
TIMEOUT_SEGUNDOS = 5
```

- `SERVER` — nombre del servidor SQL. La `r` antes de las comillas significa "cadena cruda" en Python, así la barra invertida no la interpreta como carácter especial.
- `DRIVER` — nombre del driver ODBC. Las llaves `{}` son parte del formato que ODBC espera.
- `TIMEOUT_SEGUNDOS` — segundos antes de rendirse si la conexión no responde. Lo mantenemos bajo (5 s) porque hace que la demo de "caída de biblioteca" sea rápida.

### Bloque 2: la lista de bibliotecas

```python
BIBLIOTECAS = [
    {"clave": "central", "nombre": "Biblioteca Central", "database": "Biblioteca_Central"},
    {"clave": "norte",   "nombre": "Biblioteca Norte",   "database": "Biblioteca_Norte"},
    {"clave": "sur",     "nombre": "Biblioteca Sur",     "database": "Biblioteca_Sur"},
]
```

Es una **lista de diccionarios** — cada diccionario es una biblioteca con tres campos:

- `clave` — alias corto para los argumentos de los scripts (ej. `--biblioteca central`).
- `nombre` — cómo se muestra al usuario en pantalla.
- `database` — nombre real de la base de datos en SQL Server.

**¿Por qué es una lista en vez de variables sueltas?**
Porque añadir una cuarta biblioteca es **un diccionario más, una línea**. Sin tocar el resto del código. Esto es lo que hace al sistema **fácil de extender**.

### Bloque 3: la función `cadena_conexion`

```python
def cadena_conexion(database: str) -> str:
    return (
        f"DRIVER={DRIVER};"
        f"SERVER={SERVER};"
        f"DATABASE={database};"
        f"Trusted_Connection=yes;"
        f"TrustServerCertificate=yes;"
        f"Connection Timeout={TIMEOUT_SEGUNDOS};"
    )
```

Construye la cadena de conexión ODBC con el formato que pyodbc espera. Las dos líneas a destacar:

- `Trusted_Connection=yes` — usa tu credencial Windows actual. **No hay contraseña guardada en ningún sitio del proyecto.** Es lo más seguro para una máquina local.
- `TrustServerCertificate=yes` — el ODBC Driver 18 exige cifrado por defecto, y en local SQL Server usa un certificado autofirmado que Windows no reconoce. Aceptarlo manualmente es perfectamente seguro en este contexto (todo ocurre dentro del PC).

---

<a name="3-el-archivo-consultar_isbnpy-linea-por-linea"></a>
## 3. El archivo `consultar_isbn.py` línea por línea

Abre `scripts\consultar_isbn.py`. Lo dividimos en cuatro partes.

### 3.1 La consulta SQL

```python
SQL_BUSCAR_POR_ISBN = """
    SELECT titulo, autor, estado
    FROM dbo.libros
    WHERE isbn = ?
"""
```

El `?` es un **parámetro**. Cuando ejecutamos `cursor.execute(SQL_BUSCAR_POR_ISBN, isbn)`, pyodbc pone el valor de `isbn` en el lugar del `?` **de forma segura**. Esto es una **consulta parametrizada** y es la única manera correcta de meter un valor del usuario en SQL.

**¿Por qué es importante?**
Si lo hiciéramos así:

```python
# ❌ NUNCA hagas esto.
cursor.execute(f"SELECT ... WHERE isbn = '{isbn}'")
```

…un usuario malicioso podría escribir como ISBN algo como:

```
'; DROP TABLE libros; --
```

y borrar tu tabla. Eso se llama **SQL injection**. Con `?` no puede pasar porque pyodbc trata el valor como datos puros, nunca como SQL.

### 3.2 La función `consultar_una_biblioteca`

Hace una sola cosa pero la hace bien:

1. Abre conexión (con timeout de 5 segundos).
2. Ejecuta el `SELECT` con el ISBN como parámetro.
3. Devuelve **siempre** un diccionario con la misma forma, sea cual sea el resultado:

| Caso | Estado devuelto |
|---|---|
| Libro encontrado | `LIBRE` o `RESERVADO` (lo que diga la base) |
| Libro no encontrado | `NO ENCONTRADO` |
| Error de conexión / base offline | `NO DISPONIBLE` + mensaje técnico |

**¿Por qué un formato uniforme?**
Porque luego, para imprimir la tabla, no quieres tener que tratar cada caso por separado. Si todos los resultados tienen las mismas claves, los puedes meter directamente en `tabulate`.

El script tiene una función auxiliar `_mensaje_error_corto(exc)` que convierte los mensajes de error técnicos de pyodbc en explicaciones legibles. Por ejemplo:

- Error 4060 → "La base de datos está fuera de línea (offline) o no es accesible."
- Error 08001 / timeout → "El servidor no responde (timeout o red no disponible)."

Eso hace que cuando una biblioteca esté caída veas un mensaje claro en lugar de un volcado de error críptico.

### 3.3 La función `imprimir_resultados`

Usa la librería `tabulate` para mostrar una tabla ASCII bonita en la consola. Después calcula los conteos del resumen:

```python
libres        = sum(1 for r in resultados if r["estado"] == "LIBRE")
reservados    = sum(1 for r in resultados if r["estado"] == "RESERVADO")
no_encontrado = sum(1 for r in resultados if r["estado"] == "NO ENCONTRADO")
no_disp       = sum(1 for r in resultados if r["estado"] == "NO DISPONIBLE")
```

Es un patrón muy común en Python: en vez de un bucle con contadores, usas `sum(1 for ... if ...)`. Cuenta cuántos elementos cumplen una condición.

### 3.4 El bucle principal en `main`

```python
resultados = [consultar_una_biblioteca(b, isbn) for b in BIBLIOTECAS]
```

**Esto es el cruzamiento. Una sola línea.** Para cada biblioteca de la lista, llama a la función, y guarda el resultado.

> ¿Podría ir en paralelo con threads? Sí. Pero eso oculta lo que está pasando y para 3 bibliotecas el ahorro es de milisegundos. Para una práctica didáctica prefiero que se vea **una consulta detrás de otra**.

---

<a name="4-probarlo-cuatro-escenarios"></a>
## 4. Probarlo: cuatro escenarios

Antes de probar, asegúrate de tener instaladas las dependencias (ya lo hicimos en la Guía 1):

```powershell
pip install -r scripts\requirements.txt
```

### Escenario A: ISBN que está en las tres bibliotecas

```powershell
python scripts\consultar_isbn.py 978-84-001
```

Salida esperada:

```
Buscando ISBN 978-84-001 en 3 bibliotecas...

+--------------------+----------------------------+---------------------+-----------+
| Biblioteca         | Título                     | Autor               | Estado    |
+====================+============================+=====================+===========+
| Biblioteca Central | Don Quijote de la Mancha   | Miguel de Cervantes | LIBRE     |
+--------------------+----------------------------+---------------------+-----------+
| Biblioteca Norte   | Don Quijote de la Mancha   | Miguel de Cervantes | RESERVADO |
+--------------------+----------------------------+---------------------+-----------+
| Biblioteca Sur     | Don Quijote de la Mancha   | Miguel de Cervantes | LIBRE     |
+--------------------+----------------------------+---------------------+-----------+

Resumen: 2 ejemplar(es) disponible(s), 1 reservado(s), 0 sin ejemplar, 0 biblioteca(s) no respondieron.
```

**Lo que pasó:**
- El script abrió 3 conexiones (una por base).
- En cada una ejecutó `SELECT ... WHERE isbn = '978-84-001'`.
- Las tres devolvieron una fila — en Central y Sur con estado `LIBRE`, en Norte con `RESERVADO`.
- El resumen contó 2 libres y 1 reservado.

### Escenario B: ISBN solo en una biblioteca

```powershell
python scripts\consultar_isbn.py 978-84-003
```

Salida esperada (Rayuela solo está en Central):

```
+--------------------+----------+----------------+----------------+
| Biblioteca Central | Rayuela  | Julio Cortázar | LIBRE          |
| Biblioteca Norte   | —        | —              | NO ENCONTRADO  |
| Biblioteca Sur     | —        | —              | NO ENCONTRADO  |
+--------------------+----------+----------------+----------------+

Resumen: 1 ejemplar(es) disponible(s), 0 reservado(s), 2 sin ejemplar, 0 biblioteca(s) no respondieron.
```

**Lo que pasó:**
- Las tres conexiones funcionaron.
- Solo Central encontró el libro (Rayuela).
- Las otras dos devolvieron 0 filas, lo que en nuestro código se marca como `NO ENCONTRADO`.

### Escenario C: ISBN que no existe en ninguna

```powershell
python scripts\consultar_isbn.py 000-00-000
```

Salida esperada: las tres con `NO ENCONTRADO`. **El script no se cae**, solo informa.

### Escenario D: sin argumentos

```powershell
python scripts\consultar_isbn.py
```

Salida esperada:

```
Uso: python consultar_isbn.py <ISBN>
Ejemplo: python consultar_isbn.py 978-84-001
```

Sale con código de error (`echo $LASTEXITCODE` lo muestra como `2`).

---

<a name="5-errores-comunes"></a>
## 5. Errores comunes

### `ImportError: No module named 'pyodbc'`

→ No se instalaron las dependencias. Ejecuta `pip install -r scripts\requirements.txt`.

### `('IM002', '... Data source name not found ...')`

→ Falta el ODBC Driver 18. Reinstálalo (Guía 1, paso 3.5).

### `Login timeout expired` o `('08001', ...)`

→ El servidor no responde. Verifica que el servicio `SQL Server (SQLEXPRESS)` esté corriendo en Services. O ajusta `SERVER` en `config.py` si tu instancia tiene otro nombre.

### Las tablas aparecen sin acentos o con `?`

→ La consola no está en UTF-8. En PowerShell, antes de ejecutar:
```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```

### Todas las bibliotecas dicen `NO ENCONTRADO`

→ Faltó ejecutar los archivos seed. Vuelve a la Guía 1, sección 4, y ejecuta `05_seed_central.sql`, `06_seed_norte.sql`, `07_seed_sur.sql`.

### El script tarda mucho en responder

→ Probablemente una de las bases está caída o lenta. El timeout son 5 s — espera. Si una está realmente caída la verás como `NO DISPONIBLE` en el resultado (ver Guía 3).

---

<a name="6-como-extender-este-paso"></a>
## 6. Cómo extender este paso

### Buscar por título en lugar de por ISBN

En `consultar_isbn.py`, cambia el SELECT:

```python
SQL_BUSCAR_POR_ISBN = """
    SELECT titulo, autor, estado, isbn
    FROM dbo.libros
    WHERE titulo LIKE ?
"""
```

Y al llamarlo:

```python
cursor.execute(SQL_BUSCAR_POR_ISBN, f"%{texto}%")
```

El `%` es el comodín de SQL para "cualquier cosa antes/después". Así si buscas "quijote" encuentras "Don Quijote de la Mancha".

### Mostrar solo bibliotecas donde el libro está LIBRE

Filtra los resultados después de consultar:

```python
resultados = [r for r in resultados if r["estado"] == "LIBRE"]
```

### Hacer las consultas en paralelo (si tienes muchas bibliotecas)

Si en el futuro tienes 20 bibliotecas, esto importa. La forma estándar:

```python
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=len(BIBLIOTECAS)) as pool:
    resultados = list(pool.map(lambda b: consultar_una_biblioteca(b, isbn), BIBLIOTECAS))
```

---

## ✅ Estado al terminar esta guía

- [x] Conoces qué hace cada línea de `config.py` y `consultar_isbn.py`
- [x] Has probado el cruzamiento con un ISBN en 3 bibliotecas
- [x] Has probado con un ISBN en solo una
- [x] Has probado con un ISBN inexistente
- [x] El sistema responde en menos de 2 segundos

**Siguiente paso:** [Guía 3 — Mantenimiento y simulación de fallo](03_mantenimiento_y_fallos.md)

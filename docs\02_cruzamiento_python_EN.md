# Guide 2 — ISBN Cross-Query Script

**Estimated time:** 25–35 minutes of reading + practice
**Before you start:** You should have finished [Guide 1](01_instalacion_y_bases_EN.md) and confirmed that `python scripts\verify_all.py` returns 131/131.

In this guide:

1. We'll see how Python connects to all three databases at once.
2. We'll read `config.py` and `consultar_isbn.py` line by line.
3. We'll test the cross-query with several ISBNs (a book in all 3, in 1, and one that does not exist).

When you finish you will have the system **working**: you enter an ISBN and see where the book is and whether it is available or reserved.

---

## Table of Contents

1. [The idea of the cross-query](#1-the-idea-of-the-cross-query)
2. [The `config.py` file line by line](#2-the-configpy-file-line-by-line)
3. [The `consultar_isbn.py` file line by line](#3-the-consultar_isbnpy-file-line-by-line)
4. [Try it out: four scenarios](#4-try-it-out-four-scenarios)
5. [Common errors](#5-common-errors)
6. [How to extend this step](#6-how-to-extend-this-step)

---

<a name="1-the-idea-of-the-cross-query"></a>
## 1. The idea of the cross-query

> "Cross-query" sounds complicated, but in practice it's **three different SQL connections + a bit of Python glue**.

The `consultar_isbn.py` script does this, in order:

```
   User types:   python consultar_isbn.py 978-84-001
                                  │
                                  ▼
            ┌──────────────────────────────────┐
            │ 1) Read ISBN from the argument   │
            └──────────────┬───────────────────┘
                           │
            ┌──────────────▼───────────────────┐
            │ 2) For EACH library:             │
            │     a. Open the connection       │
            │     b. SELECT ... WHERE isbn = ? │
            │     c. Save the result           │
            │     d. Close the connection      │
            └──────────────┬───────────────────┘
                           │
            ┌──────────────▼───────────────────┐
            │ 3) Print results table           │
            │    + summary (how many AVAILABLE,│
            │    how many RESERVED, etc.)      │
            └──────────────────────────────────┘
```

**The key point:** the **same SQL query** runs against the three databases. That's why the schema has to be identical in all of them — if in one library the column were called `estado_libro` instead of `estado`, the SQL would not work there.

---

<a name="2-the-configpy-file-line-by-line"></a>
## 2. The `config.py` file line by line

This is the **only** configuration file in the project. If something changes in your environment (server name, driver, etc.), this is where you touch it.

Open `scripts\config.py` in any editor (Notepad works). Let's go through it block by block.

### Block 1: connection parameters

```python
SERVER = r"localhost\SQLEXPRESS"
DRIVER = "{ODBC Driver 18 for SQL Server}"
TIMEOUT_SEGUNDOS = 5
```

- `SERVER` — name of the SQL server. The `r` before the quotes means "raw string" in Python, so the backslash isn't interpreted as a special character.
- `DRIVER` — name of the ODBC driver. The curly braces `{}` are part of the format ODBC expects.
- `TIMEOUT_SEGUNDOS` — seconds before giving up if the connection doesn't respond. We keep it low (5 s) because it makes the "library down" demo fast.

### Block 2: the list of libraries

```python
BIBLIOTECAS = [
    {"clave": "central", "nombre": "Biblioteca Central", "database": "Biblioteca_Central"},
    {"clave": "norte",   "nombre": "Biblioteca Norte",   "database": "Biblioteca_Norte"},
    {"clave": "sur",     "nombre": "Biblioteca Sur",     "database": "Biblioteca_Sur"},
]
```

It's a **list of dictionaries** — each dictionary is one library with three fields:

- `clave` — short alias for script arguments (e.g. `--biblioteca central`).
- `nombre` — how it's shown to the user on screen.
- `database` — actual database name in SQL Server.

**Why a list instead of separate variables?**
Because adding a fourth library is **one more dictionary, one line**. Without touching the rest of the code. This is what makes the system **easy to extend**.

### Block 3: the `cadena_conexion` function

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

Builds the ODBC connection string in the format pyodbc expects. The two lines worth calling out:

- `Trusted_Connection=yes` — uses your current Windows credentials. **No password is stored anywhere in the project.** This is the safest option for a local machine.
- `TrustServerCertificate=yes` — ODBC Driver 18 requires encryption by default, and locally SQL Server uses a self-signed certificate that Windows does not recognize. Accepting it manually is perfectly safe in this context (everything happens inside the PC).

---

<a name="3-the-consultar_isbnpy-file-line-by-line"></a>
## 3. The `consultar_isbn.py` file line by line

Open `scripts\consultar_isbn.py`. We split it into four parts.

### 3.1 The SQL query

```python
SQL_BUSCAR_POR_ISBN = """
    SELECT titulo, autor, estado
    FROM dbo.libros
    WHERE isbn = ?
"""
```

The `?` is a **parameter**. When we run `cursor.execute(SQL_BUSCAR_POR_ISBN, isbn)`, pyodbc puts the value of `isbn` in place of the `?` **safely**. This is a **parameterized query** and is the only correct way to put a user-supplied value into SQL.

**Why is this important?**
If we did this:

```python
# ❌ NEVER do this.
cursor.execute(f"SELECT ... WHERE isbn = '{isbn}'")
```

…a malicious user could enter an ISBN like:

```
'; DROP TABLE libros; --
```

and wipe out your table. That's called **SQL injection**. With `?` it cannot happen because pyodbc treats the value as pure data, never as SQL.

### 3.2 The `consultar_una_biblioteca` function

It does one thing but does it well:

1. Opens a connection (with a 5-second timeout).
2. Runs the `SELECT` with the ISBN as a parameter.
3. **Always** returns a dictionary with the same shape, whatever the result:

| Case | Returned status |
|---|---|
| Book found | `LIBRE` or `RESERVADO` (whatever the database says) |
| Book not found | `NO ENCONTRADO` |
| Connection error / database offline | `NO DISPONIBLE` + technical message |

**Why a uniform format?**
Because later, to print the table, you don't want to handle each case separately. If all results share the same keys, you can drop them straight into `tabulate`.

The script has a helper function `_mensaje_error_corto(exc)` that turns pyodbc's technical error messages into readable explanations. For example:

- Error 4060 → "The database is offline or not accessible."
- Error 08001 / timeout → "The server does not respond (timeout or network unreachable)."

This means that when a library is down you see a clear message instead of a cryptic error dump.

### 3.3 The `imprimir_resultados` function

It uses the `tabulate` library to render a nice ASCII table in the console. Then it computes the summary counts:

```python
libres        = sum(1 for r in resultados if r["estado"] == "LIBRE")
reservados    = sum(1 for r in resultados if r["estado"] == "RESERVADO")
no_encontrado = sum(1 for r in resultados if r["estado"] == "NO ENCONTRADO")
no_disp       = sum(1 for r in resultados if r["estado"] == "NO DISPONIBLE")
```

This is a very common pattern in Python: instead of a loop with counters, you use `sum(1 for ... if ...)`. It counts how many elements meet a condition.

### 3.4 The main loop in `main`

```python
resultados = [consultar_una_biblioteca(b, isbn) for b in BIBLIOTECAS]
```

**This is the cross-query. A single line.** For each library in the list, it calls the function and stores the result.

> Could this run in parallel with threads? Yes. But that hides what is happening, and for 3 libraries the saving is milliseconds. For a teaching exercise, I'd rather **see one query after another**.

---

<a name="4-try-it-out-four-scenarios"></a>
## 4. Try it out: four scenarios

Before testing, make sure you have the dependencies installed (we did this in Guide 1):

```powershell
pip install -r scripts\requirements.txt
```

### Scenario A: ISBN that exists in all three libraries

```powershell
python scripts\consultar_isbn.py 978-84-001
```

Expected output:

```
Searching ISBN 978-84-001 across 3 libraries...

+--------------------+----------------------------+---------------------+-----------+
| Library            | Title                      | Author              | Status    |
+====================+============================+=====================+===========+
| Central Library    | Don Quijote de la Mancha   | Miguel de Cervantes | AVAILABLE |
+--------------------+----------------------------+---------------------+-----------+
| North Library      | Don Quijote de la Mancha   | Miguel de Cervantes | RESERVED  |
+--------------------+----------------------------+---------------------+-----------+
| South Library      | Don Quijote de la Mancha   | Miguel de Cervantes | AVAILABLE |
+--------------------+----------------------------+---------------------+-----------+

Summary: 2 copy(ies) available, 1 reserved, 0 without a copy, 0 library(ies) did not respond.
```

**What happened:**
- The script opened 3 connections (one per database).
- In each one it ran `SELECT ... WHERE isbn = '978-84-001'`.
- All three returned one row — Central and South with status `AVAILABLE`, North with `RESERVED`.
- The summary counted 2 available and 1 reserved.

### Scenario B: ISBN only in one library

```powershell
python scripts\consultar_isbn.py 978-84-003
```

Expected output (Rayuela is only in Central):

```
+--------------------+----------+----------------+----------------+
| Central Library    | Rayuela  | Julio Cortázar | AVAILABLE      |
| North Library      | —        | —              | NOT FOUND      |
| South Library      | —        | —              | NOT FOUND      |
+--------------------+----------+----------------+----------------+

Summary: 1 copy(ies) available, 0 reserved, 2 without a copy, 0 library(ies) did not respond.
```

**What happened:**
- All three connections worked.
- Only Central found the book (Rayuela).
- The other two returned 0 rows, which in our code is marked as `NOT FOUND`.

### Scenario C: ISBN that exists in none of them

```powershell
python scripts\consultar_isbn.py 000-00-000
```

Expected output: all three with `NOT FOUND`. **The script does not crash**, it just reports.

### Scenario D: no arguments

```powershell
python scripts\consultar_isbn.py
```

Expected output:

```
Usage: python consultar_isbn.py <ISBN>
Example: python consultar_isbn.py 978-84-001
```

Exits with an error code (`echo $LASTEXITCODE` shows `2`).

---

<a name="5-common-errors"></a>
## 5. Common errors

### `ImportError: No module named 'pyodbc'`

→ The dependencies were not installed. Run `pip install -r scripts\requirements.txt`.

### `('IM002', '... Data source name not found ...')`

→ ODBC Driver 18 is missing. Reinstall it (Guide 1, step 3.5).

### `Login timeout expired` or `('08001', ...)`

→ The server is not responding. Check that the `SQL Server (SQLEXPRESS)` service is running in Services. Or adjust `SERVER` in `config.py` if your instance has a different name.

### Tables show up without accents or with `?`

→ The console is not in UTF-8. In PowerShell, before running:
```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```

### All libraries say `NOT FOUND`

→ You forgot to run the seed files. Go back to Guide 1, section 4, and run `05_seed_central.sql`, `06_seed_norte.sql`, `07_seed_sur.sql`.

### The script takes too long to respond

→ Probably one of the databases is down or slow. The timeout is 5 s — wait. If one is truly down you'll see it as `NOT AVAILABLE` in the result (see Guide 3).

---

<a name="6-how-to-extend-this-step"></a>
## 6. How to extend this step

### Search by title instead of ISBN

In `consultar_isbn.py`, change the SELECT:

```python
SQL_BUSCAR_POR_ISBN = """
    SELECT titulo, autor, estado, isbn
    FROM dbo.libros
    WHERE titulo LIKE ?
"""
```

And when calling it:

```python
cursor.execute(SQL_BUSCAR_POR_ISBN, f"%{texto}%")
```

The `%` is SQL's wildcard for "anything before/after". So if you search for "quijote" you'll find "Don Quijote de la Mancha".

### Show only libraries where the book is AVAILABLE

Filter the results after querying:

```python
resultados = [r for r in resultados if r["estado"] == "LIBRE"]
```

### Run the queries in parallel (if you have many libraries)

If in the future you have 20 libraries, this matters. The standard way:

```python
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=len(BIBLIOTECAS)) as pool:
    resultados = list(pool.map(lambda b: consultar_una_biblioteca(b, isbn), BIBLIOTECAS))
```

---

## ✅ Status when this guide is finished

- [x] You know what each line of `config.py` and `consultar_isbn.py` does
- [x] You have tested the cross-query with an ISBN present in all 3 libraries
- [x] You have tested with an ISBN present in only one
- [x] You have tested with a non-existent ISBN
- [x] The system responds in under 2 seconds

**Next step:** [Guide 3 — Maintenance and failure simulation](03_mantenimiento_y_fallos_EN.md)

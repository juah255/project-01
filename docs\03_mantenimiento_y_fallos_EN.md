# Guide 3 — System Maintenance and Failure Simulation

**Estimated time:** 25–30 minutes
**Before you start:** You should have completed [Guide 1](01_instalacion_y_bases_EN.md) and [Guide 2](02_cruzamiento_python_EN.md).

In this guide we cover two things:

1. **Normal maintenance**: change a book's status and add new books. We'll see how every status change leaves a trace in the history table.
2. **Failure simulation**: we shut down ONE library and confirm the system keeps working with the other two, clearly reporting the one that went down.

---

## Table of Contents

1. [Change a book's status](#1-change-a-books-status)
2. [Insert a new book](#2-insert-a-new-book)
3. [Simulating a library going down](#3-simulating-a-library-going-down)
4. [Common errors](#4-common-errors)
5. [How to extend this step](#5-how-to-extend-this-step)

---

<a name="1-change-a-books-status"></a>
## 1. Change a book's status

### 1.1 Why a transaction is needed

Changing a book's status implies **two** operations in the database:

1. `UPDATE libros SET estado = 'RESERVADO' WHERE id = X`
2. `INSERT INTO historial_estados (...) VALUES (...)`

Both must happen **together** or not at all. Imagine the UPDATE works but the INSERT into history fails — you'd be left with the book changed but **no record** of who or when. That's exactly what we want to avoid.

The solution is to wrap them in a **transaction**. If anything inside fails, a `ROLLBACK` is issued and the database goes back to how it was.

### 1.2 How `cambiar_estado.py` does it

The key parts of `scripts\cambiar_estado.py`:

```python
conexion = pyodbc.connect(cadena_conexion(...), autocommit=False)
# autocommit=False = "nothing I do is saved until I say COMMIT"

try:
    cursor.execute("SELECT id, estado FROM dbo.libros WHERE isbn = ?", isbn)
    cursor.execute("UPDATE dbo.libros SET estado = ? WHERE id = ?", ...)
    cursor.execute("INSERT INTO dbo.historial_estados ... VALUES (?, ?, ?)", ...)
    conexion.commit()      # ← This is where EVERYTHING is applied at once.
except Exception:
    conexion.rollback()    # ← If anything fails, NOTHING is applied.
    raise
```

### 1.3 Try it out

#### Normal change: AVAILABLE → RESERVED

```powershell
python scripts\cambiar_estado.py --biblioteca central --isbn 978-84-001 --nuevo RESERVADO
```

Expected output:

```
OK. ISBN 978-84-001 in Central Library: AVAILABLE -> RESERVED.
Change recorded in historial_estados.
```

#### Verify in the database

In SSMS, run:

```sql
USE Biblioteca_Central;

SELECT id, isbn, titulo, estado
FROM dbo.libros
WHERE isbn = '978-84-001';

SELECT *
FROM dbo.historial_estados
ORDER BY fecha_cambio DESC;
```

Expected result:
- The row in `libros` now shows `estado = RESERVADO`.
- In `historial_estados` a new row appears with `estado_anterior = LIBRE`, `estado_nuevo = RESERVADO`, and `fecha_cambio` with the exact time of the change.

#### Special case: changing to the same status

If you try to change from RESERVED to RESERVED, the script detects it and does nothing:

```powershell
python scripts\cambiar_estado.py --biblioteca central --isbn 978-84-001 --nuevo RESERVADO
```

Output:

```
The book was already in status RESERVED. Nothing to do.
```

**No** row is added to the history. This avoids junk records.

#### ISBN that does not exist

```powershell
python scripts\cambiar_estado.py --biblioteca central --isbn 000-00-000 --nuevo LIBRE
```

Output:

```
Error: No book with ISBN 000-00-000 exists in Central Library.
```

Exits with code `1`. The transaction is cancelled automatically — there is no partial change.

#### Interactive mode

If you launch the script with no arguments, it prompts you one by one:

```powershell
python scripts\cambiar_estado.py
```

Output:

```
Library (central/norte/sur): central
ISBN: 978-84-001
New status (LIBRE/RESERVADO): LIBRE
OK. ISBN 978-84-001 in Central Library: RESERVED -> AVAILABLE.
Change recorded in historial_estados.
```

Useful when you can't remember the exact syntax or want to test quickly.

---

<a name="2-insert-a-new-book"></a>
## 2. Insert a new book

### 2.1 How `insertar_libro.py` does it

Simpler than the previous one — a single parameterized `INSERT`. What's interesting is the `OUTPUT INSERTED.id` clause:

```python
cursor.execute(
    """INSERT INTO dbo.libros (isbn, titulo, autor, estado)
       OUTPUT INSERTED.id
       VALUES (?, ?, ?, ?)""",
    isbn, titulo, autor, estado,
)
nuevo_id = cursor.fetchone()[0]
```

`OUTPUT INSERTED.id` is a SQL Server–specific clause: it does the INSERT **and** returns the auto-generated `id` in one operation. Cleaner than `INSERT` + `SELECT @@IDENTITY` separately.

### 2.2 Try it out

#### Valid insertion

```powershell
python scripts\insertar_libro.py --biblioteca sur --isbn 978-84-100 --titulo "El Aleph" --autor "Jorge Luis Borges" --estado LIBRE
```

Expected output:

```
OK. Book inserted into South Library with id = 6.
  ISBN: 978-84-100 | Title: El Aleph | Status: AVAILABLE
```

Verify with the cross-query:

```powershell
python scripts\consultar_isbn.py 978-84-100
```

It should appear only in South Library with status `AVAILABLE`.

#### Invalid status (argparse blocks it)

```powershell
python scripts\insertar_libro.py --biblioteca sur --isbn 978-84-101 --titulo "X" --estado BORRADO
```

Output (argparse error, exits with a non-zero code):

```
usage: insertar_libro.py [-h] [--biblioteca {central,norte,sur}] ...
insertar_libro.py: error: argument --estado: invalid choice: 'BORRADO' (choose from 'LIBRE', 'RESERVADO')
```

This is the first line of defense. If an invalid status somehow slipped through, the **second** line of defense is the `CHECK` constraint in the database, which would also reject it.

#### Interactive mode

As with `cambiar_estado.py`, if you launch the script with no arguments it prompts you one by one. Useful for day-to-day use.

---

<a name="3-simulating-a-library-going-down"></a>
## 3. Simulating a library going down

### 3.1 Why do we simulate this?

In real life, networks fail. A PC can lose internet. A database can be down for maintenance. **A well-built system does not fall over when one of its components falls over** — it keeps working with what's left and signals which one failed.

That's exactly what we'll test here.

### 3.2 How to shut down ONLY one library

> ⚠️ If we shut down the Windows **service** `SQL Server (SQLEXPRESS)`, **all three databases would go down at once**, because they share a single instance. That's not what we want.

What we do is mark **one** database as OFFLINE. The service keeps running, the other databases stay alive, but that one specifically no longer accepts connections.

#### Option A — from SSMS

Open `sql\90_simular_caida.sql` and press **F5**. Contents:

```sql
USE master;
ALTER DATABASE Biblioteca_Norte SET OFFLINE WITH ROLLBACK IMMEDIATE;
```

#### Option B — from PowerShell

```powershell
python scripts\run_sql_file.py sql\90_simular_caida.sql
```

> `WITH ROLLBACK IMMEDIATE` is important: if someone had a connection open to `Biblioteca_Norte`, it gets cut and the database goes offline instantly. Without that clause, the ALTER DATABASE could hang indefinitely.

### 3.3 Test the cross-query with a library down

```powershell
python scripts\consultar_isbn.py 978-84-001
```

Expected output (with North down):

```
+--------------------+----------------------------+---------------------+----------------+
| Library            | Title                      | Author              | Status         |
+====================+============================+=====================+================+
| Central Library    | Don Quijote de la Mancha   | Miguel de Cervantes | AVAILABLE      |
+--------------------+----------------------------+---------------------+----------------+
| North Library      | —                          | —                   | NOT AVAILABLE  |
+--------------------+----------------------------+---------------------+----------------+
| South Library      | Don Quijote de la Mancha   | Miguel de Cervantes | AVAILABLE      |
+--------------------+----------------------------+---------------------+----------------+

Summary: 2 copy(ies) available, 0 reserved, 0 without a copy, 1 library(ies) did not respond.

Details for unavailable libraries:
  - North Library: The database is offline or not accessible.
```

**What happened:**

- ✅ The script **did NOT crash**.
- ✅ The two live libraries were queried normally.
- ✅ North appears marked as `NOT AVAILABLE` with a readable message.
- ✅ The final summary counts correctly: 2 copies available + 1 library did not respond.

### 3.4 Restore the library

#### Option A — SSMS

Open `sql\91_restaurar.sql` and press **F5**:

```sql
USE master;
ALTER DATABASE Biblioteca_Norte SET ONLINE;
```

#### Option B — PowerShell

```powershell
python scripts\run_sql_file.py sql\91_restaurar.sql
```

Verify:

```powershell
python scripts\consultar_isbn.py 978-84-001
```

The three libraries should appear normal again (`NOT AVAILABLE` no longer shows up).

### 3.5 How does the script detect the failure?

In `consultar_isbn.py`, inside `consultar_una_biblioteca`:

```python
try:
    conexion = pyodbc.connect(cadena_conexion(...))
    # ... normal query
except pyodbc.Error as exc:
    return {
        "biblioteca": ...,
        "estado": "NO DISPONIBLE",
        "error": _mensaje_error_corto(exc),
        ...
    }
```

When pyodbc can't open the connection (or the query fails), it raises an exception. We catch it and turn it into a uniform result with `estado="NO DISPONIBLE"`. **We do not re-raise it** — that means the main loop keeps trying the other libraries. **Each library is attempted independently.**

Also, in `config.py`:

```python
TIMEOUT_SEGUNDOS = 5
```

If a database takes more than 5 seconds to respond, it is considered down. Without that timeout, a slow database would hang the whole script.

---

<a name="4-common-errors"></a>
## 4. Common errors

### Running `90_simular_caida.sql` gives `Cannot set ... OFFLINE`

→ There's an open connection. Make sure you do NOT have an SSMS tab with `USE Biblioteca_Norte`. Our script already includes `WITH ROLLBACK IMMEDIATE`, which should force-close them, but if you have a long-running transaction it can take a moment.

### After `91_restaurar.sql` it still says NOT AVAILABLE

→ `ALTER DATABASE ... SET ONLINE` can take 1–2 seconds. Wait and try again. In SSMS, refresh the database tree (right-click on **Databases** → Refresh) and verify that `Biblioteca_Norte` no longer appears as `(Offline)`.

### `cambiar_estado.py` says "No book with ISBN X exists"

→ You're changing an ISBN that this library doesn't carry. Each library has its own catalog; a book may exist in one and not in another. Check with `python scripts\consultar_isbn.py X` to see where it is.

### `insertar_libro.py` fails with "violation of CHECK constraint"

→ You're inserting a status that isn't `LIBRE` or `RESERVADO`. The CHECK constraint in the database protects you from bad data. Use only the two allowed values.

### The history shows the wrong times

→ The `fecha_cambio` field uses `SYSDATETIME()`, which is the SQL server's time. If your PC is in a different timezone from the server (unlikely locally), check the Windows time settings.

---

<a name="5-how-to-extend-this-step"></a>
## 5. How to extend this step

### List the full history of a book

```sql
USE Biblioteca_Central;
SELECT he.fecha_cambio, l.titulo, he.estado_anterior, he.estado_nuevo
FROM dbo.historial_estados he
JOIN dbo.libros l ON l.id = he.libro_id
WHERE l.isbn = '978-84-001'
ORDER BY he.fecha_cambio DESC;
```

### Find out how many times each book has been reserved

```sql
SELECT l.titulo, COUNT(*) AS veces_reservado
FROM dbo.historial_estados he
JOIN dbo.libros l ON l.id = he.libro_id
WHERE he.estado_nuevo = 'RESERVADO'
GROUP BY l.titulo
ORDER BY veces_reservado DESC;
```

### Detect books that have been reserved for a long time

```sql
USE Biblioteca_Central;
SELECT l.titulo, l.estado, MAX(he.fecha_cambio) AS ultimo_cambio
FROM dbo.libros l
LEFT JOIN dbo.historial_estados he ON he.libro_id = l.id
WHERE l.estado = 'RESERVADO'
GROUP BY l.id, l.titulo, l.estado
ORDER BY ultimo_cambio ASC;
```

### Simulate TWO libraries going down at once

```sql
USE master;
ALTER DATABASE Biblioteca_Norte SET OFFLINE WITH ROLLBACK IMMEDIATE;
ALTER DATABASE Biblioteca_Sur   SET OFFLINE WITH ROLLBACK IMMEDIATE;
```

The script will keep working with the only one left, showing two as `NOT AVAILABLE`. To restore them:

```sql
ALTER DATABASE Biblioteca_Norte SET ONLINE;
ALTER DATABASE Biblioteca_Sur   SET ONLINE;
```

---

## ✅ Status when this guide is finished

- [x] You know how to change a book's status and understand the transaction behind it
- [x] You know how to insert new books
- [x] You have seen how the system reacts when a library goes down
- [x] You know how to restore a downed library
- [x] The `historial_estados` table is correctly populated on every change

**Next step:** [Guide 4 — Summary, daily operation and how to extend](04_resumen_y_extensiones_EN.md)

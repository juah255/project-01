# Guide 4 — Summary, Daily Operation and How to Extend

**Estimated time:** 15 minutes of reading
**Before you start:** You should have completed Guides [1](01_instalacion_y_bases_EN.md), [2](02_cruzamiento_python_EN.md) and [3](03_mantenimiento_y_fallos_EN.md).

This last guide is a closing of the system. It reviews what you have, teaches you how to navigate the delivery, and leaves several concrete ideas on how to extend it in the future.

---

## Table of Contents

1. [What you have right now](#1-what-you-have-right-now)
2. [How to navigate the delivery](#2-how-to-navigate-the-delivery)
3. [Daily operation — essential commands](#3-daily-operation-essential-commands)
4. [Concrete extension ideas](#4-concrete-extension-ideas)
5. [Long-term system maintenance](#5-long-term-system-maintenance)
6. [When (not) to change the code](#6-when-not-to-change-the-code)

---

<a name="1-what-you-have-right-now"></a>
## 1. What you have right now

### Delivery folder

```
20260507_Library_DB/
├── README.md / .docx / .pdf       ← welcome document
├── sql/                            ← 10 SQL files, numbered in run order
├── scripts/                        ← 4 Python scripts + helpers
└── docs/                           ← these 4 guides (in MD, DOCX and PDF)
```

### What the system can do today

- Search for a book by ISBN across **3 libraries at once**.
- Change a book's status (AVAILABLE ↔ RESERVED) with **full auditing** in the `historial_estados` table.
- Insert new books.
- **Survive** one (or several) libraries going down, reporting which one failed and why.

### What it does NOT do (intentionally)

- It has no web interface. Everything is operated from the terminal with scripts.
- It has no users / passwords / permissions. Anyone with access to your PC can change books.
- It does not manage loans (who has the book). Only the status.
- It has no title search — only exact ISBN.

Each of these limitations can be lifted in the future. There are concrete ideas in section 4.

---

<a name="2-how-to-navigate-the-delivery"></a>
## 2. How to navigate the delivery

When in a few months (or years) you need something, this is the map:

| You want to… | Look here |
|---|---|
| Reinstall everything from scratch on another PC | [Guide 1](01_instalacion_y_bases_EN.md) |
| Understand why the cross-query works the way it does | [Guide 2](02_cruzamiento_python_EN.md) |
| Change statuses or test a library going down | [Guide 3](03_mantenimiento_y_fallos_EN.md) |
| Quick commands for day-to-day | This document, section 3 |
| Change the server name or driver | `scripts/config.py` |
| Wipe everything and start over | `sql/99_drop_all.sql` |
| Verify that the system still works correctly | `python scripts/verify_all.py` |
| See the exact SQL of any step | `sql/` folder, files numbered in order |

---

<a name="3-daily-operation-essential-commands"></a>
## 3. Daily operation — essential commands

All of these run from PowerShell, in the project folder.

### Search for a book

```powershell
python scripts\consultar_isbn.py 978-84-001
```

### Reserve a book

```powershell
python scripts\cambiar_estado.py --biblioteca central --isbn 978-84-001 --nuevo RESERVADO
```

### Return a book (mark it AVAILABLE)

```powershell
python scripts\cambiar_estado.py --biblioteca central --isbn 978-84-001 --nuevo LIBRE
```

### Add a new book

```powershell
python scripts\insertar_libro.py
```

(interactive mode — it prompts you)

Or with all the data on the command line:

```powershell
python scripts\insertar_libro.py --biblioteca sur --isbn 978-84-200 --titulo "Los Detectives Salvajes" --autor "Roberto Bolaño" --estado LIBRE
```

### View the full change history

In SSMS:

```sql
USE Biblioteca_Central;
SELECT he.fecha_cambio, l.titulo, he.estado_anterior, he.estado_nuevo
FROM dbo.historial_estados he
JOIN dbo.libros l ON l.id = he.libro_id
ORDER BY he.fecha_cambio DESC;
```

(Repeat with `USE Biblioteca_Norte` and `USE Biblioteca_Sur` for the other databases.)

### Reset the entire system (wipes data!)

```powershell
python scripts\run_sql_file.py sql\99_drop_all.sql
python scripts\run_sql_file.py sql\01_create_databases.sql
python scripts\run_sql_file.py sql\02_schema_central.sql  --database Biblioteca_Central
python scripts\run_sql_file.py sql\03_schema_norte.sql    --database Biblioteca_Norte
python scripts\run_sql_file.py sql\04_schema_sur.sql      --database Biblioteca_Sur
python scripts\run_sql_file.py sql\05_seed_central.sql    --database Biblioteca_Central
python scripts\run_sql_file.py sql\06_seed_norte.sql      --database Biblioteca_Norte
python scripts\run_sql_file.py sql\07_seed_sur.sql        --database Biblioteca_Sur
```

### Verify that everything is still fine

```powershell
python scripts\verify_all.py
```

Should finish with `131/131 tests passed`.

---

<a name="4-concrete-extension-ideas"></a>
## 4. Concrete extension ideas

Each one can be done without major changes. They are ordered from easiest to most laborious.

### 4.1 Add a fourth library (the simplest)

**Step 1 — Create the database.** In SSMS or with run_sql_file:

```sql
USE master;
CREATE DATABASE Biblioteca_Este;
```

**Step 2 — Copy the schema.** Duplicate `sql/04_schema_sur.sql` as `sql/04b_schema_este.sql`, open the new file and change `Biblioteca_Sur` to `Biblioteca_Este`, and the constraints (`CK_libros_estado_sur` → `CK_libros_estado_este`, etc.). Run it.

**Step 3 — Insert books.** Use `python scripts\insertar_libro.py` to add the first books, or copy `07_seed_sur.sql` and adapt it.

**Step 4 — Tell the script.** Edit `scripts/config.py` and add a fourth dictionary:

```python
BIBLIOTECAS = [
    {"clave": "central", "nombre": "Biblioteca Central", "database": "Biblioteca_Central"},
    {"clave": "norte",   "nombre": "Biblioteca Norte",   "database": "Biblioteca_Norte"},
    {"clave": "sur",     "nombre": "Biblioteca Sur",     "database": "Biblioteca_Sur"},
    {"clave": "este",    "nombre": "Biblioteca Este",    "database": "Biblioteca_Este"},  # ← NEW
]
```

**That's all.** The `consultar_isbn.py` script already iterates over the 4 libraries with no other changes.

### 4.2 Search by title in addition to ISBN

Today the script only searches by exact ISBN. To support title text search as well:

In `consultar_isbn.py`, change the `SELECT`:

```python
SQL_BUSCAR = """
    SELECT titulo, autor, estado, isbn
    FROM dbo.libros
    WHERE isbn = ? OR titulo LIKE ?
"""
```

And in the call:

```python
cursor.execute(SQL_BUSCAR, texto, f"%{texto}%")
```

The `%` is SQL's wildcard: `'%quijote%'` finds any title that contains "quijote".

### 4.3 More book statuses

Today the `CHECK` only allows `LIBRE` and `RESERVADO`. You could add `EN_REPARACION`, `PERDIDO`, `EN_TRANSITO`, etc. For each new status, in each of the 3 databases:

```sql
USE Biblioteca_Central;
ALTER TABLE dbo.libros DROP CONSTRAINT CK_libros_estado_central;
ALTER TABLE dbo.libros
    ADD CONSTRAINT CK_libros_estado_central
    CHECK (estado IN ('LIBRE','RESERVADO','EN_REPARACION','PERDIDO'));
```

And then update the constants in `cambiar_estado.py` and `insertar_libro.py`:

```python
ESTADOS_VALIDOS = ("LIBRE", "RESERVADO", "EN_REPARACION", "PERDIDO")
```

### 4.4 Loan management (who has the book)

Today we know whether a book is AVAILABLE or RESERVED, but not who has it. For that you would add a new table:

```sql
USE Biblioteca_Central;
CREATE TABLE dbo.prestamos (
    id            INT IDENTITY(1,1) PRIMARY KEY,
    libro_id      INT NOT NULL,
    usuario       NVARCHAR(150) NOT NULL,
    fecha_inicio  DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    fecha_fin     DATETIME2 NULL,
    FOREIGN KEY (libro_id) REFERENCES dbo.libros(id)
);
```

And modify `cambiar_estado.py` so that when moving to RESERVED it also asks for the user's name and inserts a row in `prestamos`.

### 4.5 Simple web interface (more advanced)

When you feel comfortable with everything above, you could:

- Learn **Flask** (a lightweight Python web framework).
- Wrap `consultar_isbn.py` in a `/buscar?isbn=...` route.
- Build a small HTML page with a form and a results table.

This is beyond the scope of the current system, but it's the natural next step if you want to turn it into a shared tool instead of a terminal tool.

---

<a name="5-long-term-system-maintenance"></a>
## 5. Long-term system maintenance

### Backups

Every so often, take a backup of the 3 databases. In SSMS, on each database:

1. Right-click → **Tasks** → **Back Up...**
2. Backup type: **Full**.
3. Destination: a `.bak` in a folder you control (for example `E:\backups\biblioteca_central_YYYY-MM-DD.bak`).
4. Click **OK**.

Repeat for `Biblioteca_Norte` and `Biblioteca_Sur`.

> To restore from a backup: right-click on **Databases** → **Restore Database...** → choose the `.bak`.

### Don't manually edit the `libros` table from SSMS

If you do an `UPDATE dbo.libros SET estado = ...` directly in SSMS, **no record will land in `historial_estados`**. Always use `cambiar_estado.py`. Same for deletes — use SQL only for exceptional operations and make a note of it somewhere.

### Review old reservations

Every so often it's worth seeing which books have been reserved for a long time. For example:

```sql
USE Biblioteca_Central;
SELECT l.titulo, l.estado, MAX(he.fecha_cambio) AS ultimo_cambio
FROM dbo.libros l
LEFT JOIN dbo.historial_estados he ON he.libro_id = l.id
WHERE l.estado = 'RESERVADO'
GROUP BY l.id, l.titulo, l.estado
ORDER BY ultimo_cambio ASC;
```

### Periodic re-verification

After any big change (adding libraries, changing the schema, moving the server), run:

```powershell
python scripts\verify_all.py
```

If it passes 100%, the system is still healthy. If something fails, the output tells you exactly which test did not pass.

---

<a name="6-when-not-to-change-the-code"></a>
## 6. When (not) to change the code

This system is designed to be **easy to maintain** — but that does not mean any change is harmless. Before touching anything, ask yourself:

### ✅ OK to touch:

- **`scripts/config.py`** — change the server, the driver, the timeout, add/remove libraries.
- **The `sql/*.sql` files** — if you do it consciously and leave comments explaining why.
- **The message texts** in the Python scripts (error messages, labels).

### ⚠️ Think before touching:

- **The `SQL_BUSCAR_POR_ISBN` query** — if you change it, remember it runs against all 3 databases; it must keep working in all of them.
- **The structure of the tables (CREATE TABLE)** — if you change columns, do it **in all three databases at the same time** and update the corresponding Python scripts.

### ❌ Better not to touch:

- **The shape of the dictionary returned by `consultar_una_biblioteca`** — the rest of the code depends on those keys.
- **The `try/except` that catches `pyodbc.Error`** — removing it would break fault tolerance.
- **The `autocommit=False` and `commit()/rollback()` in `cambiar_estado.py`** — removing them would break the atomicity of the change + audit pair.

As a rule: if you don't understand why something is there, **don't delete it**. Every decision has a reason explained in the guides or in the code comments.

---

## 7. Contact

Anything you don't understand, doesn't work, or you want to extend — drop me a line. This delivery is set up so you can maintain it yourself, but I'm available if you need help.

Best,
**Aiko Taniguchi**

---

## ✅ Status when the four guides are finished

- [x] You have SQL Server Express running with 3 independent databases
- [x] You know how to query books by ISBN across the 3 databases
- [x] You know how to change statuses with automatic auditing
- [x] You know how to insert new books
- [x] You know how to simulate and recover from a library going down
- [x] You know how to check the health of the system with `verify_all.py`
- [x] You have clear ideas on how to extend the system when needed

🎉 **You have completed the full tour of the system.**

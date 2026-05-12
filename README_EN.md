# Database Cross-Query System — 3 Libraries

**Author:** Aiko Taniguchi
**Client:** Ignacio
**Version:** 1.0

---

## What this is

Three independent libraries, each with its own database. When you enter an ISBN, the system queries all three databases at once and tells you:

1. Which libraries hold that book.
2. Whether it is **AVAILABLE** or **RESERVED** in each one.

It also allows you to:

- Change a book's status (AVAILABLE ↔ RESERVED), leaving a trace in a history table.
- Insert new books.
- Simulate one library going down (its network fails, its database is shut off) and verify that the system keeps working with the other two.

Everything is built with **pure SQL + basic Python**, no frameworks hiding what is happening underneath. The idea is that you can read, understand and maintain the system yourself.

---

## 📚 Where to start

This delivery includes **four step-by-step guides** in the `docs/` folder. **Read them in order.** Each one picks up where the previous left off.

| # | Guide | Time | What it covers |
|---|---|---|---|
| 1 | [docs/01_instalacion_y_bases_EN.md](docs/01_instalacion_y_bases_EN.md) | 60–90 min | Installing SQL Server, SSMS, Python and dependencies. Creating the 3 databases with their data |
| 2 | [docs/02_cruzamiento_python_EN.md](docs/02_cruzamiento_python_EN.md) | 25–35 min | The Python script that cross-queries the 3 databases. Four test scenarios |
| 3 | [docs/03_mantenimiento_y_fallos_EN.md](docs/03_mantenimiento_y_fallos_EN.md) | 25–30 min | Changing statuses, inserting books, simulating a library going down |
| 4 | [docs/04_resumen_y_extensiones_EN.md](docs/04_resumen_y_extensiones_EN.md) | 15 min | Recap, day-to-day commands, how to extend |

Each guide is in **three formats**: Markdown (`.md`), Word (`.docx`) and PDF (`.pdf`). Use whichever you prefer — the content is identical.

---

## Technologies used

| Piece | Technology | What for |
|---|---|---|
| Database | Microsoft SQL Server Express | Store the books and the history |
| Graphical tool | SQL Server Management Studio (SSMS) | View and administer the databases |
| ODBC driver | ODBC Driver 18 for SQL Server | Connect Python with SQL Server |
| Scripting language | Python 3.11+ | Query and maintenance scripts |
| Python library | `pyodbc` | Talk to SQL Server from Python |
| Python library | `tabulate` | Print pretty tables in the terminal |
| Documentation | Markdown + DOCX + PDF | This same folder |

---

## Delivery structure

```
20260507_Library_DB/
├── README.md / README.docx / README.pdf    ← this file
├── sql/
│   ├── 01_create_databases.sql             ← creates the 3 databases
│   ├── 02_schema_central.sql               ← tables for Central Library
│   ├── 03_schema_norte.sql                 ← tables for North Library
│   ├── 04_schema_sur.sql                   ← tables for South Library
│   ├── 05_seed_central.sql                 ← 5 sample books in Central
│   ├── 06_seed_norte.sql                   ← 5 sample books in North
│   ├── 07_seed_sur.sql                     ← 5 sample books in South
│   ├── 90_simular_caida.sql                ← shuts down North Library (demo)
│   ├── 91_restaurar.sql                    ← brings North Library back up
│   └── 99_drop_all.sql                     ← wipes everything to start over
├── scripts/
│   ├── config.py                           ← configuration (server, driver, list of libraries)
│   ├── consultar_isbn.py                   ← queries an ISBN across the 3 libraries
│   ├── cambiar_estado.py                   ← changes AVAILABLE <-> RESERVED + history
│   ├── insertar_libro.py                   ← inserts a new book
│   ├── run_sql_file.py                     ← runs .sql files from PowerShell
│   ├── verify_all.py                       ← verifies the whole system works
│   ├── build_docs.ps1                      ← regenerates .docx and .pdf from the .md files
│   └── requirements.txt                    ← Python dependencies
└── docs/
    ├── 01_instalacion_y_bases.md/.docx/.pdf
    ├── 02_cruzamiento_python.md/.docx/.pdf
    ├── 03_mantenimiento_y_fallos.md/.docx/.pdf
    └── 04_resumen_y_extensiones.md/.docx/.pdf
```

---

## Quick summary — how to use the system

> For the **first time**, follow the full [Guide 1](docs/01_instalacion_y_bases_EN.md). What follows is just a reminder for when everything is already installed.

### Search for a book by ISBN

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

### Change a book's status

```powershell
python scripts\cambiar_estado.py --biblioteca central --isbn 978-84-001 --nuevo RESERVADO
```

Every change is recorded in `historial_estados`. More details in [Guide 3](docs/03_mantenimiento_y_fallos_EN.md).

### Insert a new book

```powershell
python scripts\insertar_libro.py --biblioteca sur --isbn 978-84-100 --titulo "El Aleph" --autor "Jorge Luis Borges" --estado LIBRE
```

Or without arguments for interactive mode.

### Simulate one library going down

```powershell
python scripts\run_sql_file.py sql\90_simular_caida.sql
python scripts\consultar_isbn.py 978-84-001
```

You'll see the system keep working with Central and South, marking North as `NOT AVAILABLE`. To restore:

```powershell
python scripts\run_sql_file.py sql\91_restaurar.sql
```

### Verify that everything works

```powershell
python scripts\verify_all.py
```

It should end with `131/131 tests passed`. If it says anything else, the output tells you exactly what failed.

### Start from scratch

```powershell
python scripts\run_sql_file.py sql\99_drop_all.sql
```

And rerun steps `01` → `07` (see [Guide 1, section 4](docs/01_instalacion_y_bases_EN.md#4-step-by-step-create-the-three-databases)).

---

## Sample data loaded

| ISBN | Title | Central | North | South |
|---|---|---|---|---|
| 978-84-001 | Don Quijote de la Mancha | AVAILABLE | RESERVED | AVAILABLE |
| 978-84-002 | La Colmena | RESERVED | — | AVAILABLE |
| 978-84-003 | Rayuela | AVAILABLE | — | — |
| 978-84-004 | Cien Años de Soledad | AVAILABLE | AVAILABLE | — |
| 978-84-005 | El Túnel | — | AVAILABLE | — |
| 978-84-006 | Ficciones | — | — | RESERVED |
| 978-84-007 | Pedro Páramo | AVAILABLE | AVAILABLE | AVAILABLE |
| 978-84-008 | La Casa de los Espíritus | — | RESERVED | AVAILABLE |

ISBN `978-84-001` appears in all three on purpose — it is the perfect example to see the cross-query in action.

---

## Frequent issues (at a glance)

> Each Guide has its own "Common errors" section with more specific cases. What follows is only the most typical.

**"Login failed for user ..."**
→ Your Windows user does not have permissions. See [Guide 1, section 7](docs/01_instalacion_y_bases_EN.md#7-common-errors-in-this-guide).

**`pyodbc.InterfaceError: Data source name not found`**
→ ODBC Driver 18 is missing. Reinstall (see Guide 1, step 3.5).

**`SSL Provider: The certificate chain ... is not trusted`**
→ Already covered: `scripts\config.py` includes `TrustServerCertificate=yes`. Make sure you have not edited that file.

**A library appears as `NOT AVAILABLE` when it should not**
→ Check in SSMS that the database is online. If you shut it down with `90_simular_caida.sql`, run `91_restaurar.sql`.

**Accented characters show up as `?` in the terminal**
→ The console is not in UTF-8. In PowerShell, before running:
```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```

---

## Contact

If you find any issue or want to extend the system, drop me a line. I keep the code and documentation tight so whatever fails we can fix quickly.

Best,
**Aiko Taniguchi**

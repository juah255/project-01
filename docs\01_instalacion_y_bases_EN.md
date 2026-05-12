# Guide 1 — Installation and Database Creation

**Estimated time:** 60–90 minutes (including downloads)
**Before you start:** Windows 10/11, internet connection, administrator permissions on the PC.

This is the **first** of four guides. When you finish it you will have:

1. SQL Server Express installed and running.
2. SSMS (the graphical tool) ready to administer the server.
3. Python with all the dependencies for the scripts.
4. The THREE databases created with their tables and sample data.

---

## Table of Contents

1. [The system idea in one page](#1-the-system-idea-in-one-page)
2. [What we are going to install](#2-what-we-are-going-to-install)
3. [Step by step: installation](#3-step-by-step-installation)
4. [Step by step: create the three databases](#4-step-by-step-create-the-three-databases)
5. [Final check](#5-final-check)
6. [Design decisions explained](#6-design-decisions-explained)
7. [Common errors in this guide](#7-common-errors-in-this-guide)

---

<a name="1-the-system-idea-in-one-page"></a>
## 1. The system idea in one page

```
        ┌─────────────────────────┐    ┌─────────────────────────┐    ┌─────────────────────────┐
        │     CENTRAL LIBRARY     │    │     NORTH LIBRARY       │    │      SOUTH LIBRARY      │
        │  ─────────────────────  │    │  ─────────────────────  │    │  ─────────────────────  │
        │  Don Quijote  AVAILABLE │    │  Don Quijote  RESERVED  │    │  Don Quijote  AVAILABLE │
        │  La Colmena   RESERVED  │    │  Cien Años    AVAILABLE │    │  La Colmena   AVAILABLE │
        │  Rayuela      AVAILABLE │    │  El Túnel     AVAILABLE │    │  Ficciones    RESERVED  │
        │  Cien Años    AVAILABLE │    │  Pedro Páramo AVAILABLE │    │  Pedro Páramo AVAILABLE │
        │  Pedro Páramo AVAILABLE │    │  La Casa...   RESERVED  │    │  La Casa...   AVAILABLE │
        └────────────┬────────────┘    └────────────┬────────────┘    └────────────┬────────────┘
                     │                              │                              │
                     │       SQL query              │     SQL query                │  SQL query
                     │                              │                              │
                     └──────────────┬───────────────┴──────────────┬───────────────┘
                                    │                              │
                                    ▼                              ▼
                         ┌─────────────────────────────────────────────┐
                         │      Python cross-query script              │
                         │      consultar_isbn.py 978-84-001           │
                         │                                             │
                         │   1) Open a connection to each of the 3 DBs │
                         │   2) Run SELECT on each one                 │
                         │   3) Merge the results                      │
                         │   4) Show the final table                   │
                         └─────────────────────────────────────────────┘
```

In real life these would be **three computers in three different buildings**. Here we simulate it with **three databases inside the same SQL Server** on your own PC. The concept is identical: three independent catalogs that the script queries at the same time.

---

<a name="2-what-we-are-going-to-install"></a>
## 2. What we are going to install

| # | Software | What for | Approx. size |
|---|---|---|---|
| 1 | SQL Server 2022 Express | Database engine | ~250 MB download, ~1 GB installed |
| 2 | SQL Server Management Studio (SSMS) | Graphical interface to administer the server | ~600 MB |
| 3 | Python 3.12 | To run the system scripts | ~30 MB |
| 4 | ODBC Driver 18 for SQL Server | So Python can talk to SQL Server | ~5 MB |
| 5 | Python libraries (pyodbc, tabulate) | Project dependencies | ~2 MB |

---

<a name="3-step-by-step-installation"></a>
## 3. Step by step: installation

### 3.1 SQL Server 2022 Express

1. Go to https://www.microsoft.com/sql-server/sql-server-downloads.
2. In the **Express** section, click **Download now**. The file is called `SQL2022-SSEI-Expr.exe`.
3. Run the file. A window appears with three large options.
4. Choose **Basic** (it's the simplest option — installs everything with default values).
5. Accept the license terms.
6. Wait for the download and installation (5–15 minutes depending on connection).
7. When it finishes, a summary screen appears. **Write down the following** (you will need it later):
   - `INSTANCE NAME`: usually `SQLEXPRESS`.
   - `CONNECTION STRING`: something like `Server=localhost\SQLEXPRESS;Database=master;Trusted_Connection=True;`.
8. On the same screen there is an **Install SSMS** button — clicking it takes you to the next step's installer.

### 3.2 SQL Server Management Studio (SSMS)

1. Download from https://learn.microsoft.com/sql/ssms/download-sql-server-management-studio-ssms (or from the button on the previous step).
2. Run the downloaded `.exe`.
3. Click **Install**. Takes 5–10 minutes.
4. When it finishes it may ask you to restart the PC. Restart it.

### 3.3 Connect SSMS to the instance

1. Open **SQL Server Management Studio** (search for it in the Start menu).
2. The **Connect to Server** window opens:
   - **Server type:** `Database Engine`
   - **Server name:** `.\SQLEXPRESS` (the dot means "this same PC")
   - **Authentication:** `Windows Authentication`
   - **Encryption:** leave it as `Mandatory` or `Optional` as offered.
   - **Trust server certificate:** check the box if it appears (because the certificate is a local self-signed one).
3. Click **Connect**.
4. If everything goes well, on the left you'll see the server tree with folders like **Databases**, **Security**, etc. **This is the sign that SQL Server is alive.**

> 💡 If you get a connection error here, jump to section [7. Common errors](#7-common-errors-in-this-guide) — the first one is usually the most confusing but has a quick fix.

### 3.4 Python 3.12

1. Go to https://www.python.org/downloads/ and download the latest 3.12.x version for Windows (`Windows installer (64-bit)`).
2. Run the installer.
3. **Important:** check the box **"Add python.exe to PATH"** at the bottom-left of the window.
4. Click **Install Now**.
5. When done, open **PowerShell** (search for "PowerShell" in Start) and type:
   ```powershell
   python --version
   ```
   It should respond with something like `Python 3.12.x`. If it says "command not found", redo the install with the PATH checkbox enabled.

### 3.5 ODBC Driver 18 for SQL Server

1. Go to https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server.
2. Download the **x64** version (`msodbcsql.msi`).
3. Double-click the `.msi`. Three screens: accept, next, install.
4. Verify from PowerShell:
   ```powershell
   python -c "import pyodbc; print([d for d in pyodbc.drivers() if 'SQL Server' in d])"
   ```
   Expected: it will still say `ModuleNotFoundError: No module named 'pyodbc'`. That gets fixed in the next step.

### 3.6 Project Python libraries

1. Open PowerShell.
2. Go to the project folder (the one containing this guide and the `scripts` folder):
   ```powershell
   cd "E:\task\20260507_Library_DB"
   ```
   (Adjust the path to wherever you have the project.)
3. Install the dependencies:
   ```powershell
   pip install -r scripts/requirements.txt
   ```
   You'll see it download and install `pyodbc` and `tabulate`.
4. Verify that the ODBC driver is visible from Python:
   ```powershell
   python -c "import pyodbc; print([d for d in pyodbc.drivers() if 'SQL Server' in d])"
   ```
   The output should include `'ODBC Driver 18 for SQL Server'`. **If you see it, all the software is ready.**

---

<a name="4-step-by-step-create-the-three-databases"></a>
## 4. Step by step: create the three databases

> The `.sql` files are in the `sql\` folder of the project. **All of them are idempotent**, which means you can run them several times without anything breaking.

### Option A — Do it from SSMS (most visual)

For **each** file in the list below:

1. In SSMS, **File → Open → File…** (Ctrl+O).
2. Select the `.sql` file.
3. Press **F5** (or the green **Execute** button on the toolbar).
4. Look at the **Messages** tab at the bottom — `PRINT` messages should appear describing what was done.

Files to run **in this exact order**:

| Order | File | What it does |
|---|---|---|
| 1 | `sql\01_create_databases.sql` | Creates the three empty databases |
| 2 | `sql\02_schema_central.sql` | Creates the tables in Central Library |
| 3 | `sql\03_schema_norte.sql` | Creates the tables in North Library |
| 4 | `sql\04_schema_sur.sql` | Creates the tables in South Library |
| 5 | `sql\05_seed_central.sql` | Inserts 5 books into Central |
| 6 | `sql\06_seed_norte.sql` | Inserts 5 books into North |
| 7 | `sql\07_seed_sur.sql` | Inserts 5 books into South |

### Option B — Do it from PowerShell (faster)

The project includes a Python script that runs `.sql` files. From the project root, in PowerShell:

```powershell
python scripts\run_sql_file.py sql\01_create_databases.sql
python scripts\run_sql_file.py sql\02_schema_central.sql  --database Biblioteca_Central
python scripts\run_sql_file.py sql\03_schema_norte.sql    --database Biblioteca_Norte
python scripts\run_sql_file.py sql\04_schema_sur.sql      --database Biblioteca_Sur
python scripts\run_sql_file.py sql\05_seed_central.sql    --database Biblioteca_Central
python scripts\run_sql_file.py sql\06_seed_norte.sql      --database Biblioteca_Norte
python scripts\run_sql_file.py sql\07_seed_sur.sql        --database Biblioteca_Sur
```

Both options are equivalent — use whichever is more convenient.

---

<a name="5-final-check"></a>
## 5. Final check

### 5.1 In SSMS

1. In the left tree, right-click **Databases** and click **Refresh**.
2. You should see:
   ```
   Databases
     ├── Biblioteca_Central
     ├── Biblioteca_Norte
     └── Biblioteca_Sur
   ```
3. Open a new query tab (Ctrl+N) and run:
   ```sql
   SELECT 'Central' AS biblioteca, COUNT(*) AS n FROM Biblioteca_Central.dbo.libros
   UNION ALL
   SELECT 'Norte',   COUNT(*) FROM Biblioteca_Norte.dbo.libros
   UNION ALL
   SELECT 'Sur',     COUNT(*) FROM Biblioteca_Sur.dbo.libros;
   ```
   Expected result:
   ```
   biblioteca   n
   ----------- ---
   Central      5
   Norte        5
   Sur          5
   ```

### 5.2 Automatic verification

The project includes a script that checks that EVERYTHING is correctly installed and populated:

```powershell
python scripts\verify_all.py
```

At the end it should print something like:

```
======================================================================
  RESULT: 131/131 tests passed
======================================================================
```

If it says `131/131`, **the installation is perfect**. If it says any smaller number, look at the list of FAILS at the end — each one is very specific (which test failed and why).

---

<a name="6-design-decisions-explained"></a>
## 6. Design decisions explained

| Decision | Why |
|---|---|
| 3 databases in a single instance (instead of 3 separate instances) | Simpler to install and maintain. For a learning exercise, having three different SQL Server installations adds nothing interesting |
| Identical schema in all 3 databases | Lets us use the **same** SQL query in all three. If the schemas were different, the cross-query script would need three different queries — more complex |
| `LIBRE` and `RESERVADO` statuses as text, with `CHECK` | Readable when reading the table, and the CHECK constraint prevents invalid values. An alternative would be an INT (0/1) but that loses clarity |
| `NVARCHAR` instead of `VARCHAR` | Supports accents and special characters without surprises |
| `id INT IDENTITY` as the PK | Standard pattern in SQL Server. Simpler than UUIDs and sufficient for this volume |
| Separate `historial_estados` table | Keeps auditing separate from the catalog. If in the future you decide to clean out old books, the history stays intact |
| No automatic trigger | Status changes are made by the `cambiar_estado.py` script inside an explicit transaction. More educational than a hidden trigger that fires by itself |
| Windows Authentication (not SQL Auth) | No passwords stored anywhere in the project. Safer and easier on a single machine |
| Index on `isbn` | Searching by ISBN is the most frequent query in the system. With an index it's instantaneous even with thousands of books |

---

<a name="7-common-errors-in-this-guide"></a>
## 7. Common errors in this guide

### "Cannot connect to .\SQLEXPRESS"

- Make sure the **SQL Server (SQLEXPRESS)** service is running:
  1. Search for "Services" in the Start menu.
  2. Locate `SQL Server (SQLEXPRESS)` in the list.
  3. If it says "Stopped", right-click → **Start**.
- If your instance has a different name (not `SQLEXPRESS`), adjust it in the "Server name" box when connecting.

### "The user is not associated with a trusted SQL Server connection"

- You are using **SQL Server Authentication** when it should be **Windows Authentication**. Change the dropdown.

### "Login failed for user 'YOUR-PC\YourUser'"

- Your Windows user does not have permissions on the instance. Connect as administrator (right-click SSMS → "Run as administrator") and run once:
  ```sql
  CREATE LOGIN [YOUR-PC\YourUser] FROM WINDOWS;
  EXEC sp_addsrvrolemember [YOUR-PC\YourUser], 'sysadmin';
  ```
  Replace `YOUR-PC\YourUser` with your real name. To find it, in PowerShell: `whoami`.

### "Cannot open server requested by the login. (Error 4060)" or "Cannot open database"

- The database does not exist or you are not connected correctly. Run `sql\01_create_databases.sql` again.

### `ModuleNotFoundError: No module named 'pyodbc'`

- You did not install the Python dependencies. Run:
  ```powershell
  pip install -r scripts\requirements.txt
  ```

### `('IM002', '[IM002] [Microsoft][ODBC Driver Manager] Data source name not found')`

- ODBC Driver 18 is missing. Reinstall it (step 3.5).

### `('08001', '[SSL Provider: The certificate chain was issued by an authority that is not trusted]')`

- Already covered in `scripts\config.py` with `TrustServerCertificate=yes`. If it still shows up, make sure you have not edited that file.

### I want to start from scratch

```powershell
python scripts\run_sql_file.py sql\99_drop_all.sql
```

And rerun steps `01` → `07` from section 4.

---

## ✅ Status when this guide is finished

- [x] SQL Server Express installed and running
- [x] SSMS connected to `.\SQLEXPRESS`
- [x] Python 3.12 + ODBC Driver 18 + pyodbc + tabulate installed
- [x] Three databases created with their tables
- [x] 5 sample books in each database
- [x] `python scripts\verify_all.py` returns 131/131

**Next step:** [Guide 2 — ISBN cross-query script](02_cruzamiento_python_EN.md)

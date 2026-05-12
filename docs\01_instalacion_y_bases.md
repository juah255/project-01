# Guía 1 — Instalación y Creación de las Bases de Datos

**Tiempo estimado:** 60–90 minutos (incluyendo descargas)
**Antes de empezar:** Windows 10/11, conexión a internet, permisos de administrador del PC.

Esta es la **primera** de cuatro guías. Al terminar esta tendrás:

1. SQL Server Express instalado y funcionando.
2. SSMS (la herramienta gráfica) lista para administrar el servidor.
3. Python con todas las dependencias para los scripts.
4. Las TRES bases de datos creadas con sus tablas y datos de ejemplo.

---

## Índice

1. [La idea del sistema en una página](#1-la-idea-del-sistema-en-una-pagina)
2. [Lo que vamos a instalar](#2-lo-que-vamos-a-instalar)
3. [Paso a paso: instalación](#3-paso-a-paso-instalacion)
4. [Paso a paso: crear las tres bases](#4-paso-a-paso-crear-las-tres-bases)
5. [Comprobación final](#5-comprobacion-final)
6. [Decisiones de diseño explicadas](#6-decisiones-de-diseno-explicadas)
7. [Errores comunes en esta guía](#7-errores-comunes-en-esta-guia)

---

<a name="1-la-idea-del-sistema-en-una-pagina"></a>
## 1. La idea del sistema en una página

```
        ┌─────────────────────────┐    ┌─────────────────────────┐    ┌─────────────────────────┐
        │  BIBLIOTECA CENTRAL     │    │   BIBLIOTECA NORTE      │    │    BIBLIOTECA SUR       │
        │  ─────────────────────  │    │  ─────────────────────  │    │  ─────────────────────  │
        │  Don Quijote   LIBRE    │    │  Don Quijote   RESERVADO│    │  Don Quijote   LIBRE    │
        │  La Colmena   RESERVADO │    │  Cien Años     LIBRE    │    │  La Colmena    LIBRE    │
        │  Rayuela       LIBRE    │    │  El Túnel      LIBRE    │    │  Ficciones    RESERVADO │
        │  Cien Años     LIBRE    │    │  Pedro Páramo  LIBRE    │    │  Pedro Páramo  LIBRE    │
        │  Pedro Páramo  LIBRE    │    │  La Casa...   RESERVADO │    │  La Casa...    LIBRE    │
        └────────────┬────────────┘    └────────────┬────────────┘    └────────────┬────────────┘
                     │                              │                              │
                     │       consulta SQL           │     consulta SQL             │  consulta SQL
                     │                              │                              │
                     └──────────────┬───────────────┴──────────────┬───────────────┘
                                    │                              │
                                    ▼                              ▼
                         ┌─────────────────────────────────────────────┐
                         │      Script Python de cruzamiento           │
                         │      consultar_isbn.py 978-84-001           │
                         │                                             │
                         │   1) Abre conexión con las 3 bases          │
                         │   2) Ejecuta SELECT en cada una             │
                         │   3) Junta resultados                       │
                         │   4) Muestra tabla final                    │
                         └─────────────────────────────────────────────┘
```

En la vida real serían **tres ordenadores en tres edificios distintos**. Aquí lo simulamos con **tres bases de datos dentro del mismo SQL Server** en tu propio PC. El concepto es idéntico: tres catálogos independientes que el script consulta a la vez.

---

<a name="2-lo-que-vamos-a-instalar"></a>
## 2. Lo que vamos a instalar

| # | Software | Para qué | Tamaño aprox. |
|---|---|---|---|
| 1 | SQL Server 2022 Express | Motor de base de datos | ~250 MB descarga, ~1 GB instalado |
| 2 | SQL Server Management Studio (SSMS) | Interfaz gráfica para administrar el servidor | ~600 MB |
| 3 | Python 3.12 | Para ejecutar los scripts del sistema | ~30 MB |
| 4 | ODBC Driver 18 for SQL Server | Para que Python pueda hablar con SQL Server | ~5 MB |
| 5 | Librerías Python (pyodbc, tabulate) | Dependencias del proyecto | ~2 MB |

---

<a name="3-paso-a-paso-instalacion"></a>
## 3. Paso a paso: instalación

### 3.1 SQL Server 2022 Express

1. Ir a https://www.microsoft.com/sql-server/sql-server-downloads.
2. En la sección **Express**, pulsar **Download now**. El archivo se llama `SQL2022-SSEI-Expr.exe`.
3. Ejecutar el archivo. Aparece una ventana con tres opciones grandes.
4. Elegir **Basic** (es la opción más sencilla — instala todo con valores por defecto).
5. Aceptar los términos de licencia.
6. Esperar la descarga e instalación (5–15 minutos según la conexión).
7. Al terminar aparece una pantalla de resumen. **Apunta lo siguiente** (lo necesitarás luego):
   - `INSTANCE NAME`: normalmente `SQLEXPRESS`.
   - `CONNECTION STRING`: algo como `Server=localhost\SQLEXPRESS;Database=master;Trusted_Connection=True;`.
8. En la misma pantalla hay un botón **Install SSMS** — pulsarlo te lleva al instalador del siguiente paso.

### 3.2 SQL Server Management Studio (SSMS)

1. Descargar desde https://learn.microsoft.com/sql/ssms/download-sql-server-management-studio-ssms (o desde el botón del paso anterior).
2. Ejecutar el `.exe` descargado.
3. Pulsar **Install**. Tarda 5–10 minutos.
4. Al terminar puede pedir reiniciar el PC. Reiniciar.

### 3.3 Conectar SSMS a la instancia

1. Abrir **SQL Server Management Studio** (búscalo en el menú Inicio).
2. Se abre la ventana **Connect to Server**:
   - **Server type:** `Database Engine`
   - **Server name:** `.\SQLEXPRESS` (el punto significa "este mismo PC")
   - **Authentication:** `Windows Authentication`
   - **Encryption:** dejar en `Mandatory` o `Optional` según ofrezca.
   - **Trust server certificate:** marcar la casilla si aparece (porque el certificado es local autofirmado).
3. Pulsar **Connect**.
4. Si todo va bien, a la izquierda aparece el árbol del servidor con carpetas como **Databases**, **Security**, etc. **Esto es la señal de que SQL Server está vivo.**

> 💡 Si aquí te da un error de conexión, salta a la sección [7. Errores comunes](#7-errores-comunes-en-esta-guia) — el primero suele ser el más confuso pero tiene solución rápida.

### 3.4 Python 3.12

1. Ir a https://www.python.org/downloads/ y descargar la última versión 3.12.x para Windows (`Windows installer (64-bit)`).
2. Ejecutar el instalador.
3. **Importante:** marcar la casilla **"Add python.exe to PATH"** abajo a la izquierda de la ventana.
4. Pulsar **Install Now**.
5. Al terminar, abrir **PowerShell** (busca "PowerShell" en Inicio) y escribir:
   ```powershell
   python --version
   ```
   Debe responder algo como `Python 3.12.x`. Si dice "command not found", repite la instalación marcando la casilla del PATH.

### 3.5 ODBC Driver 18 for SQL Server

1. Ir a https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server.
2. Bajar la versión **x64** (`msodbcsql.msi`).
3. Doble clic en el `.msi`. Son tres pantallas: aceptar, siguiente, instalar.
4. Verificar desde PowerShell:
   ```powershell
   python -c "import pyodbc; print([d for d in pyodbc.drivers() if 'SQL Server' in d])"
   ```
   Espera: aún dirá `ModuleNotFoundError: No module named 'pyodbc'`. Eso se arregla en el siguiente paso.

### 3.6 Librerías Python del proyecto

1. Abrir PowerShell.
2. Ir a la carpeta del proyecto (la que contiene esta guía y la carpeta `scripts`):
   ```powershell
   cd "E:\task\20260507_Library_DB"
   ```
   (Ajusta la ruta a donde tengas el proyecto.)
3. Instalar las dependencias:
   ```powershell
   pip install -r scripts/requirements.txt
   ```
   Verás cómo descarga e instala `pyodbc` y `tabulate`.
4. Verificar que el driver ODBC se ve desde Python:
   ```powershell
   python -c "import pyodbc; print([d for d in pyodbc.drivers() if 'SQL Server' in d])"
   ```
   La salida debe incluir `'ODBC Driver 18 for SQL Server'`. **Si lo ves, todo el software está listo.**

---

<a name="4-paso-a-paso-crear-las-tres-bases"></a>
## 4. Paso a paso: crear las tres bases

> Los archivos `.sql` están en la carpeta `sql\` del proyecto. **Todos son idempotentes**, lo que significa que puedes ejecutarlos varias veces sin que se rompa nada.

### Opción A — Hacerlo desde SSMS (lo más visual)

Para **cada** archivo de la lista de abajo:

1. En SSMS, **File → Open → File…** (Ctrl+O).
2. Seleccionar el archivo `.sql`.
3. Pulsar **F5** (o el botón verde **Execute** de la barra de herramientas).
4. Mirar la pestaña **Messages** abajo — deben aparecer mensajes con `PRINT` describiendo lo que se hizo.

Archivos a ejecutar **en este orden exacto**:

| Orden | Archivo | Qué hace |
|---|---|---|
| 1 | `sql\01_create_databases.sql` | Crea las tres bases vacías |
| 2 | `sql\02_schema_central.sql` | Crea las tablas en Biblioteca Central |
| 3 | `sql\03_schema_norte.sql` | Crea las tablas en Biblioteca Norte |
| 4 | `sql\04_schema_sur.sql` | Crea las tablas en Biblioteca Sur |
| 5 | `sql\05_seed_central.sql` | Inserta 5 libros en Central |
| 6 | `sql\06_seed_norte.sql` | Inserta 5 libros en Norte |
| 7 | `sql\07_seed_sur.sql` | Inserta 5 libros en Sur |

### Opción B — Hacerlo desde PowerShell (más rápido)

El proyecto incluye un script Python que ejecuta archivos `.sql`. Desde la raíz del proyecto, en PowerShell:

```powershell
python scripts\run_sql_file.py sql\01_create_databases.sql
python scripts\run_sql_file.py sql\02_schema_central.sql  --database Biblioteca_Central
python scripts\run_sql_file.py sql\03_schema_norte.sql    --database Biblioteca_Norte
python scripts\run_sql_file.py sql\04_schema_sur.sql      --database Biblioteca_Sur
python scripts\run_sql_file.py sql\05_seed_central.sql    --database Biblioteca_Central
python scripts\run_sql_file.py sql\06_seed_norte.sql      --database Biblioteca_Norte
python scripts\run_sql_file.py sql\07_seed_sur.sql        --database Biblioteca_Sur
```

Las dos opciones son equivalentes — usa la que te sea más cómoda.

---

<a name="5-comprobacion-final"></a>
## 5. Comprobación final

### 5.1 En SSMS

1. En el árbol de la izquierda, hacer clic derecho sobre **Databases** y pulsar **Refresh**.
2. Deberías ver:
   ```
   Databases
     ├── Biblioteca_Central
     ├── Biblioteca_Norte
     └── Biblioteca_Sur
   ```
3. Abrir una pestaña de consulta nueva (Ctrl+N) y ejecutar:
   ```sql
   SELECT 'Central' AS biblioteca, COUNT(*) AS n FROM Biblioteca_Central.dbo.libros
   UNION ALL
   SELECT 'Norte',   COUNT(*) FROM Biblioteca_Norte.dbo.libros
   UNION ALL
   SELECT 'Sur',     COUNT(*) FROM Biblioteca_Sur.dbo.libros;
   ```
   Resultado esperado:
   ```
   biblioteca   n
   ----------- ---
   Central      5
   Norte        5
   Sur          5
   ```

### 5.2 Verificación automática

El proyecto incluye un script que comprueba que TODO está bien instalado y poblado:

```powershell
python scripts\verify_all.py
```

Al final debe imprimir algo como:

```
======================================================================
  RESULTADO: 131/131 pruebas pasaron
======================================================================
```

Si dice `131/131`, **la instalación está perfecta**. Si dice algún número menor, mira la lista de FAILS al final — cada uno es muy específico (qué prueba falló y por qué).

---

<a name="6-decisiones-de-diseno-explicadas"></a>
## 6. Decisiones de diseño explicadas

| Decisión | Por qué |
|---|---|
| 3 bases en una sola instancia (en vez de 3 instancias separadas) | Más sencillo de instalar y mantener. Para una práctica de aprendizaje no añade nada interesante tener tres instalaciones de SQL Server distintas |
| Esquema idéntico en las 3 bases | Permite usar la **misma consulta** SQL en las tres. Si los esquemas fueran distintos, el script de cruzamiento tendría que tener tres consultas distintas — más complejo |
| Estados `LIBRE` y `RESERVADO` como texto, con `CHECK` | Es legible al leer la tabla y la restricción CHECK impide que entren valores inválidos. Una alternativa sería un INT (0/1) pero pierde claridad |
| `NVARCHAR` en vez de `VARCHAR` | Soporta acentos y caracteres especiales sin sorpresas |
| `id INT IDENTITY` como PK | Es el patrón estándar en SQL Server. Más simple que UUIDs y suficiente para este volumen |
| Tabla `historial_estados` aparte | Mantiene la auditoría separada del catálogo. Si en el futuro decides limpiar libros viejos, el historial sigue intacto |
| Sin trigger automático | Los cambios de estado los hace el script `cambiar_estado.py` dentro de una transacción explícita. Es más didáctico que un trigger oculto que se dispara solo |
| Autenticación Windows (no SQL Auth) | No hay contraseñas guardadas en ningún sitio del proyecto. Más seguro y más fácil para una sola máquina |
| Índice sobre `isbn` | La búsqueda por ISBN es la consulta más frecuente del sistema. Con índice es instantánea aunque haya miles de libros |

---

<a name="7-errores-comunes-en-esta-guia"></a>
## 7. Errores comunes en esta guía

### "Cannot connect to .\SQLEXPRESS"

- Asegúrate de que el servicio **SQL Server (SQLEXPRESS)** está corriendo:
  1. Buscar "Services" (Servicios) en el menú Inicio.
  2. Localizar `SQL Server (SQLEXPRESS)` en la lista.
  3. Si dice "Stopped", clic derecho → **Start**.
- Si tu instancia se llama distinto (no `SQLEXPRESS`), ajústalo en el cuadro "Server name" al conectar.

### "The user is not associated with a trusted SQL Server connection"

- Estás usando **SQL Server Authentication** cuando debería ser **Windows Authentication**. Cambia el desplegable.

### "Login failed for user 'TU-PC\TuUsuario'"

- Tu usuario Windows no tiene permisos sobre la instancia. Conéctate como administrador (clic derecho sobre SSMS → "Run as administrator") y ejecuta una vez:
  ```sql
  CREATE LOGIN [TU-PC\TuUsuario] FROM WINDOWS;
  EXEC sp_addsrvrolemember [TU-PC\TuUsuario], 'sysadmin';
  ```
  Sustituye `TU-PC\TuUsuario` por tu nombre real. Para saberlo, en PowerShell: `whoami`.

### "Cannot open server requested by the login. (Error 4060)" o "Cannot open database"

- La base no existe o no estás conectado correctamente. Vuelve a ejecutar `sql\01_create_databases.sql`.

### `ModuleNotFoundError: No module named 'pyodbc'`

- No instalaste las dependencias Python. Ejecuta:
  ```powershell
  pip install -r scripts\requirements.txt
  ```

### `('IM002', '[IM002] [Microsoft][ODBC Driver Manager] Data source name not found')`

- Falta el ODBC Driver 18. Reinstálalo (paso 3.5).

### `('08001', '[SSL Provider: The certificate chain was issued by an authority that is not trusted]')`

- Ya está cubierto en `scripts\config.py` con `TrustServerCertificate=yes`. Si lo sigue mostrando, asegúrate de no haber editado ese archivo.

### Quiero empezar desde cero

```powershell
python scripts\run_sql_file.py sql\99_drop_all.sql
```

Y vuelve a ejecutar los pasos `01` → `07` de la sección 4.

---

## ✅ Estado al terminar esta guía

- [x] SQL Server Express instalado y corriendo
- [x] SSMS conectado a `.\SQLEXPRESS`
- [x] Python 3.12 + ODBC Driver 18 + pyodbc + tabulate instalados
- [x] Tres bases de datos creadas con sus tablas
- [x] 5 libros de ejemplo en cada base
- [x] `python scripts\verify_all.py` da 131/131

**Siguiente paso:** [Guía 2 — Script de cruzamiento por ISBN](02_cruzamiento_python.md)

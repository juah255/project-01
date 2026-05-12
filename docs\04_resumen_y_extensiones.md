# Guía 4 — Resumen, Operación Diaria y Cómo Extender

**Tiempo estimado:** 15 minutos de lectura
**Antes de empezar:** Haber completado las Guías [1](01_instalacion_y_bases.md), [2](02_cruzamiento_python.md) y [3](03_mantenimiento_y_fallos.md).

Esta última guía es un cierre del sistema. Repasa lo que tienes, te enseña cómo navegar la entrega, y deja varias ideas concretas de cómo ampliarlo en el futuro.

---

## Índice

1. [Qué tienes ahora mismo](#1-que-tienes-ahora-mismo)
2. [Cómo navegar la entrega](#2-como-navegar-la-entrega)
3. [Operación diaria — comandos esenciales](#3-operacion-diaria-comandos-esenciales)
4. [Ideas concretas de extensiones](#4-ideas-concretas-de-extensiones)
5. [Mantenimiento del sistema a largo plazo](#5-mantenimiento-del-sistema-a-largo-plazo)
6. [Cuándo (no) cambiar el código](#6-cuando-no-cambiar-el-codigo)

---

<a name="1-que-tienes-ahora-mismo"></a>
## 1. Qué tienes ahora mismo

### Carpeta de la entrega

```
20260507_Library_DB/
├── README.md / .docx / .pdf       ← documento de bienvenida
├── sql/                            ← 10 archivos SQL, numerados por orden de ejecución
├── scripts/                        ← 4 scripts Python + utilidades
└── docs/                           ← estas 4 guías (en MD, DOCX y PDF)
```

### Lo que el sistema sabe hacer hoy

- Buscar un libro por ISBN en **3 bibliotecas a la vez**.
- Cambiar el estado de un libro (LIBRE ↔ RESERVADO) con **auditoría completa** en la tabla `historial_estados`.
- Insertar libros nuevos.
- **Sobrevivir** a la caída de una (o varias) bibliotecas, reportando cuál falló y por qué.

### Qué NO hace (intencionalmente)

- No tiene interfaz web. Todo se opera desde la terminal con scripts.
- No tiene usuarios / contraseñas / permisos. Cualquiera con acceso a tu PC puede cambiar libros.
- No gestiona préstamos (quién tiene el libro). Solo el estado.
- No tiene búsqueda por título — solo por ISBN exacto.

Cada una de estas limitaciones se puede levantar en el futuro. Hay ideas concretas en la sección 4.

---

<a name="2-como-navegar-la-entrega"></a>
## 2. Cómo navegar la entrega

Cuando dentro de unos meses (o años) necesites algo, este es el mapa:

| Quieres… | Mira aquí |
|---|---|
| Volver a instalar todo desde cero en otro PC | [Guía 1](01_instalacion_y_bases.md) |
| Entender por qué el cruzamiento funciona como funciona | [Guía 2](02_cruzamiento_python.md) |
| Cambiar estados o probar la caída de una biblioteca | [Guía 3](03_mantenimiento_y_fallos.md) |
| Comandos rápidos para el día a día | Este documento, sección 3 |
| Cambiar el nombre del servidor o el driver | `scripts/config.py` |
| Borrar todo y empezar de cero | `sql/99_drop_all.sql` |
| Verificar que el sistema sigue funcionando bien | `python scripts/verify_all.py` |
| Ver el SQL exacto de cualquier paso | Carpeta `sql/`, archivos numerados por orden |

---

<a name="3-operacion-diaria-comandos-esenciales"></a>
## 3. Operación diaria — comandos esenciales

Todos se ejecutan desde PowerShell, en la carpeta del proyecto.

### Buscar un libro

```powershell
python scripts\consultar_isbn.py 978-84-001
```

### Reservar un libro

```powershell
python scripts\cambiar_estado.py --biblioteca central --isbn 978-84-001 --nuevo RESERVADO
```

### Devolver un libro (marcarlo LIBRE)

```powershell
python scripts\cambiar_estado.py --biblioteca central --isbn 978-84-001 --nuevo LIBRE
```

### Añadir un libro nuevo

```powershell
python scripts\insertar_libro.py
```

(modo interactivo — te va preguntando)

O con todos los datos en la línea:

```powershell
python scripts\insertar_libro.py --biblioteca sur --isbn 978-84-200 --titulo "Los Detectives Salvajes" --autor "Roberto Bolaño" --estado LIBRE
```

### Ver historial de cambios completo

En SSMS:

```sql
USE Biblioteca_Central;
SELECT he.fecha_cambio, l.titulo, he.estado_anterior, he.estado_nuevo
FROM dbo.historial_estados he
JOIN dbo.libros l ON l.id = he.libro_id
ORDER BY he.fecha_cambio DESC;
```

(Repite con `USE Biblioteca_Norte` y `USE Biblioteca_Sur` para las otras bases.)

### Reiniciar todo el sistema (¡borra los datos!)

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

### Comprobar que todo sigue bien

```powershell
python scripts\verify_all.py
```

Debe terminar con `131/131 pruebas pasaron`.

---

<a name="4-ideas-concretas-de-extensiones"></a>
## 4. Ideas concretas de extensiones

Cada una se puede hacer sin grandes cambios. Están ordenadas de más fácil a más laboriosa.

### 4.1 Añadir una cuarta biblioteca (la más sencilla)

**Paso 1 — Crear la base.** En SSMS o desde el script run_sql_file:

```sql
USE master;
CREATE DATABASE Biblioteca_Este;
```

**Paso 2 — Copiar el esquema.** Duplica `sql/04_schema_sur.sql` como `sql/04b_schema_este.sql`, abre el nuevo y cambia `Biblioteca_Sur` por `Biblioteca_Este`, y las constraints (`CK_libros_estado_sur` → `CK_libros_estado_este`, etc.). Ejecútalo.

**Paso 3 — Insertar libros.** Usa `python scripts\insertar_libro.py` para añadir los primeros libros, o copia `07_seed_sur.sql` y adáptalo.

**Paso 4 — Decirle al script.** Editar `scripts/config.py` y añadir un cuarto diccionario:

```python
BIBLIOTECAS = [
    {"clave": "central", "nombre": "Biblioteca Central", "database": "Biblioteca_Central"},
    {"clave": "norte",   "nombre": "Biblioteca Norte",   "database": "Biblioteca_Norte"},
    {"clave": "sur",     "nombre": "Biblioteca Sur",     "database": "Biblioteca_Sur"},
    {"clave": "este",    "nombre": "Biblioteca Este",    "database": "Biblioteca_Este"},  # ← NUEVA
]
```

**Eso es todo.** El script `consultar_isbn.py` ya itera sobre las 4 sin más cambios.

### 4.2 Búsqueda por título además de por ISBN

Hoy el script solo busca por ISBN exacto. Para soportar también búsqueda por texto del título:

En `consultar_isbn.py`, cambiar el `SELECT`:

```python
SQL_BUSCAR = """
    SELECT titulo, autor, estado, isbn
    FROM dbo.libros
    WHERE isbn = ? OR titulo LIKE ?
"""
```

Y en la llamada:

```python
cursor.execute(SQL_BUSCAR, texto, f"%{texto}%")
```

El `%` es el comodín de SQL: `'%quijote%'` encuentra cualquier título que contenga "quijote".

### 4.3 Más estados de libros

Hoy el `CHECK` solo permite `LIBRE` y `RESERVADO`. Podrías añadir `EN_REPARACION`, `PERDIDO`, `EN_TRANSITO`, etc. Para cada estado nuevo, en cada una de las 3 bases:

```sql
USE Biblioteca_Central;
ALTER TABLE dbo.libros DROP CONSTRAINT CK_libros_estado_central;
ALTER TABLE dbo.libros
    ADD CONSTRAINT CK_libros_estado_central
    CHECK (estado IN ('LIBRE','RESERVADO','EN_REPARACION','PERDIDO'));
```

Y luego actualizar las constantes en `cambiar_estado.py` e `insertar_libro.py`:

```python
ESTADOS_VALIDOS = ("LIBRE", "RESERVADO", "EN_REPARACION", "PERDIDO")
```

### 4.4 Gestión de préstamos (quién tiene el libro)

Hoy sabemos si un libro está LIBRE o RESERVADO, pero no quién lo tiene. Para eso añadirías una tabla nueva:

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

Y modificar `cambiar_estado.py` para que al pasar a RESERVADO pida también el nombre del usuario y inserte una fila en `prestamos`.

### 4.5 Interfaz web sencilla (más avanzado)

Cuando te sientas cómodo con todo lo anterior, podrías:

- Aprender **Flask** (un framework web ligero en Python).
- Envolver `consultar_isbn.py` en una ruta `/buscar?isbn=...`.
- Hacer una pequeña página HTML con un formulario y una tabla de resultados.

Esto ya queda fuera del alcance del sistema actual, pero es el siguiente paso natural si quieres convertirlo en una herramienta de uso compartido en vez de una herramienta de terminal.

---

<a name="5-mantenimiento-del-sistema-a-largo-plazo"></a>
## 5. Mantenimiento del sistema a largo plazo

### Backups

Cada cierto tiempo, hacer un backup de las 3 bases. En SSMS, sobre cada base:

1. Clic derecho → **Tasks** → **Back Up...**
2. Tipo de backup: **Full**.
3. Destino: un `.bak` en una carpeta que tengas controlada (por ejemplo `E:\backups\biblioteca_central_AAAA-MM-DD.bak`).
4. Pulsar **OK**.

Repítelo para `Biblioteca_Norte` y `Biblioteca_Sur`.

> Para restaurar desde un backup: clic derecho sobre **Databases** → **Restore Database...** → elegir el `.bak`.

### No editar manualmente la tabla `libros` desde SSMS

Si haces un `UPDATE dbo.libros SET estado = ...` directamente en SSMS, **no quedará registro en `historial_estados`**. Usa siempre `cambiar_estado.py`. Lo mismo con borrados — usa SQL solo para operaciones excepcionales y deja constancia en algún sitio.

### Revisar reservas antiguas

Cada cierto tiempo, vale la pena ver qué libros llevan mucho tiempo reservados. Por ejemplo:

```sql
USE Biblioteca_Central;
SELECT l.titulo, l.estado, MAX(he.fecha_cambio) AS ultimo_cambio
FROM dbo.libros l
LEFT JOIN dbo.historial_estados he ON he.libro_id = l.id
WHERE l.estado = 'RESERVADO'
GROUP BY l.id, l.titulo, l.estado
ORDER BY ultimo_cambio ASC;
```

### Re-verificación periódica

Después de cualquier cambio grande (añadir bibliotecas, cambiar el esquema, mover el servidor), corre:

```powershell
python scripts\verify_all.py
```

Si pasa al 100%, el sistema sigue sano. Si algo falla, la salida te dirá exactamente qué prueba no pasó.

---

<a name="6-cuando-no-cambiar-el-codigo"></a>
## 6. Cuándo (no) cambiar el código

Este sistema está diseñado para ser **fácil de mantener** — pero eso no significa que cualquier cambio sea inocuo. Antes de tocar algo, pregúntate:

### ✅ Bien tocar:

- **`scripts/config.py`** — cambiar el servidor, el driver, el timeout, añadir/quitar bibliotecas.
- **Los archivos `sql/*.sql`** — si lo haces consciente y dejas comentarios explicando por qué.
- **Los textos de mensajes** en los scripts Python (mensajes de error, etiquetas).

### ⚠️ Pensar antes de tocar:

- **La consulta `SQL_BUSCAR_POR_ISBN`** — si la cambias, recuerda que se ejecuta en las 3 bases; debe seguir funcionando en todas.
- **La estructura de las tablas (CREATE TABLE)** — si cambias columnas, hazlo **en las tres bases a la vez** y actualiza los scripts Python correspondientes.

### ❌ Mejor no tocar:

- **La forma del diccionario que devuelve `consultar_una_biblioteca`** — el resto del código depende de esas claves.
- **El `try/except` que captura `pyodbc.Error`** — quitarlo rompería la tolerancia a fallos.
- **El `autocommit=False` y `commit()/rollback()` en `cambiar_estado.py`** — quitarlo rompería la atomicidad del cambio + auditoría.

Como regla: si no entiendes por qué algo está ahí, **no lo borres**. Cada decisión tiene una razón explicada en las guías o en los comentarios del código.

---

## 7. Contacto

Cualquier cosa que no entiendas, no funcione, o quieras ampliar — escríbeme. Esta entrega está preparada para que la puedas mantener tú mismo, pero estoy disponible si necesitas ayuda.

Un saludo,
**Aiko Taniguchi**

---

## ✅ Estado al terminar las cuatro guías

- [x] Tienes SQL Server Express funcionando con 3 bases independientes
- [x] Sabes consultar libros por ISBN cruzando las 3 bases
- [x] Sabes cambiar estados con auditoría automática
- [x] Sabes insertar libros nuevos
- [x] Sabes simular y recuperarte de una caída de biblioteca
- [x] Sabes verificar la salud del sistema con `verify_all.py`
- [x] Tienes ideas claras de cómo extender el sistema cuando lo necesites

🎉 **Has terminado el recorrido completo del sistema.**

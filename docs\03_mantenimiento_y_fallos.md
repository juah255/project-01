# Guía 3 — Mantenimiento del Sistema y Simulación de Fallo

**Tiempo estimado:** 25–30 minutos
**Antes de empezar:** Haber completado la [Guía 1](01_instalacion_y_bases.md) y la [Guía 2](02_cruzamiento_python.md).

En esta guía cubrimos dos cosas:

1. **Mantenimiento normal**: cambiar el estado de un libro y añadir libros nuevos. Vemos cómo cada cambio de estado deja huella en la tabla de historial.
2. **Simulación de fallo**: apagamos UNA biblioteca y comprobamos que el sistema sigue funcionando con las otras dos, reportando claramente la que se cayó.

---

## Índice

1. [Cambiar el estado de un libro](#1-cambiar-el-estado-de-un-libro)
2. [Insertar un libro nuevo](#2-insertar-un-libro-nuevo)
3. [Simulación de caída de una biblioteca](#3-simulacion-de-caida-de-una-biblioteca)
4. [Errores comunes](#4-errores-comunes)
5. [Cómo extender este paso](#5-como-extender-este-paso)

---

<a name="1-cambiar-el-estado-de-un-libro"></a>
## 1. Cambiar el estado de un libro

### 1.1 Por qué hace falta una transacción

Cambiar el estado de un libro implica **dos** operaciones en la base:

1. `UPDATE libros SET estado = 'RESERVADO' WHERE id = X`
2. `INSERT INTO historial_estados (...) VALUES (...)`

Las dos tienen que ocurrir **juntas** o no ocurrir. Imagina que el UPDATE funciona pero el INSERT al historial falla — te quedarías con el libro cambiado pero **sin registro** de quién o cuándo. Eso es justo lo que queremos evitar.

La solución es envolverlas en una **transacción**. Si algo dentro falla, se hace `ROLLBACK` y la base vuelve a como estaba.

### 1.2 Cómo lo hace `cambiar_estado.py`

Lo importante del archivo `scripts\cambiar_estado.py`:

```python
conexion = pyodbc.connect(cadena_conexion(...), autocommit=False)
# autocommit=False = "todo lo que haga, no se guarda hasta que yo diga COMMIT"

try:
    cursor.execute("SELECT id, estado FROM dbo.libros WHERE isbn = ?", isbn)
    cursor.execute("UPDATE dbo.libros SET estado = ? WHERE id = ?", ...)
    cursor.execute("INSERT INTO dbo.historial_estados ... VALUES (?, ?, ?)", ...)
    conexion.commit()      # ← Aquí se aplica TODO de golpe.
except Exception:
    conexion.rollback()    # ← Si algo falla, NADA queda aplicado.
    raise
```

### 1.3 Probarlo

#### Cambio normal: LIBRE → RESERVADO

```powershell
python scripts\cambiar_estado.py --biblioteca central --isbn 978-84-001 --nuevo RESERVADO
```

Salida esperada:

```
OK. ISBN 978-84-001 en Biblioteca Central: LIBRE -> RESERVADO.
Cambio registrado en historial_estados.
```

#### Verificar en la base

En SSMS, ejecutar:

```sql
USE Biblioteca_Central;

SELECT id, isbn, titulo, estado
FROM dbo.libros
WHERE isbn = '978-84-001';

SELECT *
FROM dbo.historial_estados
ORDER BY fecha_cambio DESC;
```

Resultado esperado:
- La fila de `libros` muestra ahora `estado = RESERVADO`.
- En `historial_estados` aparece una nueva fila con `estado_anterior = LIBRE`, `estado_nuevo = RESERVADO`, y `fecha_cambio` con la hora exacta del cambio.

#### Caso especial: cambiar al mismo estado

Si intentas cambiar de RESERVADO a RESERVADO, el script lo detecta y no hace nada:

```powershell
python scripts\cambiar_estado.py --biblioteca central --isbn 978-84-001 --nuevo RESERVADO
```

Salida:

```
El libro ya estaba en estado RESERVADO. No se hace nada.
```

**No** se añade fila al historial. Eso evita registros basura.

#### ISBN que no existe

```powershell
python scripts\cambiar_estado.py --biblioteca central --isbn 000-00-000 --nuevo LIBRE
```

Salida:

```
Error: No existe ningún libro con ISBN 000-00-000 en Biblioteca Central.
```

Sale con código `1`. La transacción se cancela automáticamente — no hay cambio parcial.

#### Modo interactivo

Si lanzas el script sin argumentos, te va preguntando uno a uno:

```powershell
python scripts\cambiar_estado.py
```

Salida:

```
Biblioteca (central/norte/sur): central
ISBN: 978-84-001
Nuevo estado (LIBRE/RESERVADO): LIBRE
OK. ISBN 978-84-001 en Biblioteca Central: RESERVADO -> LIBRE.
Cambio registrado en historial_estados.
```

Útil cuando no recuerdas la sintaxis exacta o quieres probar rápido.

---

<a name="2-insertar-un-libro-nuevo"></a>
## 2. Insertar un libro nuevo

### 2.1 Cómo lo hace `insertar_libro.py`

Más simple que el anterior — un único `INSERT` parametrizado. Lo interesante es la cláusula `OUTPUT INSERTED.id`:

```python
cursor.execute(
    """INSERT INTO dbo.libros (isbn, titulo, autor, estado)
       OUTPUT INSERTED.id
       VALUES (?, ?, ?, ?)""",
    isbn, titulo, autor, estado,
)
nuevo_id = cursor.fetchone()[0]
```

`OUTPUT INSERTED.id` es una cláusula específica de SQL Server: hace el INSERT **y** te devuelve el `id` autogenerado en una sola operación. Más limpio que `INSERT` + `SELECT @@IDENTITY` por separado.

### 2.2 Probarlo

#### Inserción válida

```powershell
python scripts\insertar_libro.py --biblioteca sur --isbn 978-84-100 --titulo "El Aleph" --autor "Jorge Luis Borges" --estado LIBRE
```

Salida esperada:

```
OK. Libro insertado en Biblioteca Sur con id = 6.
  ISBN: 978-84-100 | Título: El Aleph | Estado: LIBRE
```

Comprobar con el cruzamiento:

```powershell
python scripts\consultar_isbn.py 978-84-100
```

Debe aparecer solo en Biblioteca Sur con estado `LIBRE`.

#### Estado inválido (lo bloquea argparse)

```powershell
python scripts\insertar_libro.py --biblioteca sur --isbn 978-84-101 --titulo "X" --estado BORRADO
```

Salida (error de argparse, sale con código distinto de 0):

```
usage: insertar_libro.py [-h] [--biblioteca {central,norte,sur}] ...
insertar_libro.py: error: argument --estado: invalid choice: 'BORRADO' (choose from 'LIBRE', 'RESERVADO')
```

Es una primera línea de defensa. Si por algún camino se colara un estado inválido, la **segunda línea** de defensa es el `CHECK` constraint en la base de datos, que también lo rechazaría.

#### Modo interactivo

Como con `cambiar_estado.py`, si lanzas el script sin argumentos te va preguntando uno a uno. Útil para el día a día.

---

<a name="3-simulacion-de-caida-de-una-biblioteca"></a>
## 3. Simulación de caída de una biblioteca

### 3.1 ¿Por qué simulamos esto?

En la vida real, las redes fallan. Un PC puede quedarse sin internet. Una base puede estar parada por mantenimiento. **Un sistema bien hecho no se cae cuando uno de sus componentes se cae** — sigue funcionando con los que quedan y avisa de cuál falló.

Eso es exactamente lo que vamos a probar aquí.

### 3.2 Cómo apagar SOLO una biblioteca

> ⚠️ Si apagáramos el **servicio** de Windows `SQL Server (SQLEXPRESS)`, **se apagarían las tres bases a la vez**, porque comparten una sola instancia. Eso no es lo que queremos.

Lo que hacemos es marcar **una** base como OFFLINE. El servicio sigue corriendo, las otras bases siguen vivas, pero esa en concreto ya no acepta conexiones.

#### Opción A — desde SSMS

Abrir `sql\90_simular_caida.sql` y pulsar **F5**. Contenido:

```sql
USE master;
ALTER DATABASE Biblioteca_Norte SET OFFLINE WITH ROLLBACK IMMEDIATE;
```

#### Opción B — desde PowerShell

```powershell
python scripts\run_sql_file.py sql\90_simular_caida.sql
```

> `WITH ROLLBACK IMMEDIATE` es importante: si alguien tenía una conexión abierta a `Biblioteca_Norte`, se la corta y la base queda offline al instante. Sin esa cláusula, el ALTER DATABASE podría quedarse esperando indefinidamente.

### 3.3 Probar el cruzamiento con una biblioteca caída

```powershell
python scripts\consultar_isbn.py 978-84-001
```

Salida esperada (con Norte caída):

```
+--------------------+----------------------------+---------------------+----------------+
| Biblioteca         | Título                     | Autor               | Estado         |
+====================+============================+=====================+================+
| Biblioteca Central | Don Quijote de la Mancha   | Miguel de Cervantes | LIBRE          |
+--------------------+----------------------------+---------------------+----------------+
| Biblioteca Norte   | —                          | —                   | NO DISPONIBLE  |
+--------------------+----------------------------+---------------------+----------------+
| Biblioteca Sur     | Don Quijote de la Mancha   | Miguel de Cervantes | LIBRE          |
+--------------------+----------------------------+---------------------+----------------+

Resumen: 2 ejemplar(es) disponible(s), 0 reservado(s), 0 sin ejemplar, 1 biblioteca(s) no respondieron.

Detalle de bibliotecas no disponibles:
  - Biblioteca Norte: La base de datos está fuera de línea (offline) o no es accesible.
```

**Lo que pasó:**

- ✅ El script **NO se cayó**.
- ✅ Las dos bibliotecas vivas se consultaron normalmente.
- ✅ Norte aparece marcada como `NO DISPONIBLE` con un mensaje legible.
- ✅ El resumen final cuenta correctamente: 2 ejemplares disponibles + 1 biblioteca no respondió.

### 3.4 Restaurar la biblioteca

#### Opción A — SSMS

Abrir `sql\91_restaurar.sql` y pulsar **F5**:

```sql
USE master;
ALTER DATABASE Biblioteca_Norte SET ONLINE;
```

#### Opción B — PowerShell

```powershell
python scripts\run_sql_file.py sql\91_restaurar.sql
```

Verificar:

```powershell
python scripts\consultar_isbn.py 978-84-001
```

Las tres bibliotecas deben aparecer otra vez normales (`NO DISPONIBLE` ya no aparece).

### 3.5 ¿Cómo detecta el script la caída?

En `consultar_isbn.py`, dentro de `consultar_una_biblioteca`:

```python
try:
    conexion = pyodbc.connect(cadena_conexion(...))
    # ... consulta normal
except pyodbc.Error as exc:
    return {
        "biblioteca": ...,
        "estado": "NO DISPONIBLE",
        "error": _mensaje_error_corto(exc),
        ...
    }
```

Cuando pyodbc no puede abrir la conexión (o la consulta falla), lanza una excepción. La capturamos y la convertimos en un resultado uniforme con `estado="NO DISPONIBLE"`. **No la re-lanzamos** — eso significa que el bucle principal sigue intentando con las demás bibliotecas. **Cada biblioteca se intenta de forma independiente.**

Además, en `config.py`:

```python
TIMEOUT_SEGUNDOS = 5
```

Si una base tarda más de 5 segundos en responder, se considera caída. Sin ese timeout, una base lenta colgaría el script entero.

---

<a name="4-errores-comunes"></a>
## 4. Errores comunes

### Al ejecutar `90_simular_caida.sql` sale `Cannot set ... OFFLINE`

→ Hay una conexión abierta. Asegúrate de NO tener una pestaña en SSMS con `USE Biblioteca_Norte`. Nuestro script ya incluye `WITH ROLLBACK IMMEDIATE` que debería forzar el cierre, pero si tienes una transacción larga corriendo puede tardar.

### Después de `91_restaurar.sql` sigue diciendo NO DISPONIBLE

→ El `ALTER DATABASE ... SET ONLINE` puede tardar 1–2 segundos. Espera y vuelve a probar. En SSMS, refresca el árbol de bases (clic derecho sobre **Databases** → Refresh) y verifica que `Biblioteca_Norte` ya no aparezca como `(Offline)`.

### `cambiar_estado.py` dice "No existe ningún libro con ISBN X"

→ Estás cambiando un ISBN que esa biblioteca no tiene. Cada biblioteca tiene su propio catálogo; un libro puede existir en una y no en otra. Verifica con `python scripts\consultar_isbn.py X` para ver dónde está.

### `insertar_libro.py` falla con "violation of CHECK constraint"

→ Estás insertando un estado que no es `LIBRE` o `RESERVADO`. La restricción CHECK de la base te protege de meter datos malos. Usa solo los dos valores permitidos.

### El historial sale con horas equivocadas

→ El campo `fecha_cambio` usa `SYSDATETIME()`, que es la hora del servidor SQL. Si tu PC tiene zona horaria distinta a la del servidor (poco probable en local), revisa la configuración de Windows.

---

<a name="5-como-extender-este-paso"></a>
## 5. Cómo extender este paso

### Listar el historial completo de un libro

```sql
USE Biblioteca_Central;
SELECT he.fecha_cambio, l.titulo, he.estado_anterior, he.estado_nuevo
FROM dbo.historial_estados he
JOIN dbo.libros l ON l.id = he.libro_id
WHERE l.isbn = '978-84-001'
ORDER BY he.fecha_cambio DESC;
```

### Saber cuántas veces se ha reservado cada libro

```sql
SELECT l.titulo, COUNT(*) AS veces_reservado
FROM dbo.historial_estados he
JOIN dbo.libros l ON l.id = he.libro_id
WHERE he.estado_nuevo = 'RESERVADO'
GROUP BY l.titulo
ORDER BY veces_reservado DESC;
```

### Detectar libros reservados desde hace mucho

```sql
USE Biblioteca_Central;
SELECT l.titulo, l.estado, MAX(he.fecha_cambio) AS ultimo_cambio
FROM dbo.libros l
LEFT JOIN dbo.historial_estados he ON he.libro_id = l.id
WHERE l.estado = 'RESERVADO'
GROUP BY l.id, l.titulo, l.estado
ORDER BY ultimo_cambio ASC;
```

### Simular caída de DOS bibliotecas a la vez

```sql
USE master;
ALTER DATABASE Biblioteca_Norte SET OFFLINE WITH ROLLBACK IMMEDIATE;
ALTER DATABASE Biblioteca_Sur   SET OFFLINE WITH ROLLBACK IMMEDIATE;
```

El script seguirá funcionando con la única que quede, mostrando dos como `NO DISPONIBLE`. Para restaurarlas:

```sql
ALTER DATABASE Biblioteca_Norte SET ONLINE;
ALTER DATABASE Biblioteca_Sur   SET ONLINE;
```

---

## ✅ Estado al terminar esta guía

- [x] Sabes cambiar el estado de un libro y entender la transacción que lo respalda
- [x] Sabes insertar libros nuevos
- [x] Has visto cómo el sistema reacciona cuando una biblioteca se cae
- [x] Sabes cómo restaurar una biblioteca caída
- [x] La tabla `historial_estados` se llena correctamente con cada cambio

**Siguiente paso:** [Guía 4 — Resumen, operación diaria y cómo extender](04_resumen_y_extensiones.md)

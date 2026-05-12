"""
config.py
=========

Configuración central del sistema. ÚNICO archivo donde hay que tocar algo
si cambias el servidor, el driver o el tiempo de espera. Todos los demás
scripts importan desde aquí.

Autenticación: usamos Windows Authentication (Trusted_Connection=yes).
Eso significa que el usuario Windows actual es el que se conecta. No hay
contraseñas guardadas en este archivo ni en ningún sitio del repositorio.
"""

# -----------------------------------------------------------------------------
# Conexión al servidor SQL Server.
# -----------------------------------------------------------------------------

# Nombre del servidor. Para SQL Server Express instalado en local, lo normal
# es '.\SQLEXPRESS' o 'localhost\SQLEXPRESS'. Si tu instancia se llama
# distinto, cambia esto.
SERVER = r"localhost\SQLEXPRESS"

# Driver ODBC. El recomendado actualmente es la versión 18.
# Si solo tienes la 17 instalada, cambia el número.
DRIVER = "{ODBC Driver 18 for SQL Server}"

# Segundos antes de rendirse al intentar conectar. Mantenerlo bajo (5 s)
# hace que la demo de "caída de biblioteca" sea rápida — no esperamos
# medio minuto al timeout.
TIMEOUT_SEGUNDOS = 5


# -----------------------------------------------------------------------------
# Las TRES bibliotecas del sistema.
# El orden de esta lista es el orden en que aparecerán en los resultados.
# Para añadir una cuarta biblioteca:
#   1) crear la base en SQL Server con su esquema
#   2) añadir un diccionario más a esta lista
#   3) listo — el script de cruzamiento ya itera sobre ella sin más cambios
# -----------------------------------------------------------------------------
BIBLIOTECAS = [
    {
        "clave":    "central",                # alias corto para los scripts
        "nombre":   "Biblioteca Central",     # nombre mostrado al usuario
        "database": "Biblioteca_Central",     # nombre real de la BD
    },
    {
        "clave":    "norte",
        "nombre":   "Biblioteca Norte",
        "database": "Biblioteca_Norte",
    },
    {
        "clave":    "sur",
        "nombre":   "Biblioteca Sur",
        "database": "Biblioteca_Sur",
    },
]


def cadena_conexion(database: str) -> str:
    """Devuelve la cadena de conexión ODBC para la base indicada."""
    return (
        f"DRIVER={DRIVER};"
        f"SERVER={SERVER};"
        f"DATABASE={database};"
        f"Trusted_Connection=yes;"            # Usa la credencial Windows actual
        f"TrustServerCertificate=yes;"        # Acepta el cert autofirmado local
        f"Connection Timeout={TIMEOUT_SEGUNDOS};"
    )


def biblioteca_por_clave(clave: str) -> dict:
    """Busca una biblioteca por su alias corto (central/norte/sur)."""
    clave = clave.lower().strip()
    for b in BIBLIOTECAS:
        if b["clave"] == clave:
            return b
    raise ValueError(
        f"Biblioteca desconocida: {clave!r}. "
        f"Las válidas son: {', '.join(b['clave'] for b in BIBLIOTECAS)}"
    )

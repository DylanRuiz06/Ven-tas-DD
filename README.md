# Comisiones de ventas — Django + Vue

Aplicación sencilla para registrar vendedores, ventas y reglas de comisión, y calcular
las comisiones de un vendedor en un rango de fechas.

- **Backend:** Django (API JSON con vistas propias, sin DRF).
- **Frontend:** Vue 3 cargado por CDN dentro de una plantilla de Django (sin Node ni build).
- **Base de datos:** SQLite en local, PostgreSQL en Render.
- **Tablas:** `Vendedor`, `Regla` y `Venta`.

## Inicio rápido en local

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export DEBUG=True
python manage.py migrate
python manage.py seed_demo        # datos de ejemplo (opcional)
python manage.py createsuperuser  # acceso al admin (opcional)
python manage.py runserver
```

- Aplicación: <http://127.0.0.1:8000/>
- Administración: <http://127.0.0.1:8000/admin/>

## Despliegue en Render

El repositorio incluye `render.yaml` (web service + PostgreSQL) y `build.sh`.
Sube el proyecto a GitHub y en Render elige **New → Blueprint**, selecciona el
repositorio y aplica los cambios. Las migraciones se ejecutan solas al iniciar.

Después del primer despliegue, desde la pestaña **Shell** del servicio:

```bash
python manage.py createsuperuser
python manage.py seed_demo   # opcional, solo si la base está vacía
```

## Documentación

Toda la explicación del código, el cálculo de comisiones, la API, el uso del admin
y el despliegue paso a paso está en **[DOCUMENTACION.md](DOCUMENTACION.md)**.

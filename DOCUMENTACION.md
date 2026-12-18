# Documentación: cómo funciona el código

Aplicación de comisiones de ventas hecha con **Django + Vue 3**. Permite administrar
vendedores, ventas y reglas de comisión, y consultar en una pantalla el total vendido
y la comisión de cada vendedor para un rango de fechas.

La prioridad del diseño es la sencillez: no hay capas ni patrones innecesarios, no se
usa Django REST Framework, no hay paso de compilación de frontend y las pruebas no son
parte del proyecto.

---

## 1. Resumen de la arquitectura

```
Navegador (Vue 3)
   │  GET /api/comisiones/?desde=2026-12-01&hasta=2026-12-17
   ▼
Django · comisiones/views.py
   │  valida las fechas y llama al cálculo
   ▼
Django · comisiones/calculos.py
   ├─ lee Regla ordenadas por monto_minimo
   ├─ lee Venta del rango con su Vendedor
   └─ por cada venta busca su regla, calcula la comisión y acumula
   ▼
JsonResponse → Vue pinta totales, tabla por vendedor y detalle
```

Todo corre en **un solo servicio web**: Django sirve la página HTML, la API JSON y los
archivos estáticos del admin. Vue se carga desde un CDN, por lo que no hace falta Node,
npm, CORS ni un segundo despliegue.

---

## 2. Estructura de archivos

```
ven-tas/
├── manage.py                       Comando estándar de Django.
├── requirements.txt                Dependencias de Python.
├── build.sh                        Build para Render: instala y recolecta estáticos.
├── render.yaml                     Blueprint de Render (web + PostgreSQL).
├── README.md                       Inicio rápido.
├── DOCUMENTACION.md                Este documento.
├── ventas_project/
│   ├── settings.py                 Configuración (BD, estáticos, seguridad, entorno).
│   ├── urls.py                     Rutas: /admin/ y la app comisiones.
│   ├── wsgi.py                     Punto de entrada para Gunicorn.
│   └── asgi.py                     Punto de entrada ASGI (no se usa en Render).
└── comisiones/
    ├── models.py                   Tablas Vendedor, Regla y Venta.
    ├── calculos.py                 Lógica del cálculo de comisiones.
    ├── views.py                    Página principal y endpoint de la API.
    ├── urls.py                     Rutas "/" y "/api/comisiones/".
    ├── admin.py                    Registro de los 3 modelos en el admin.
    ├── migrations/
    │   └── 0001_initial.py         Creación inicial de las tablas.
    ├── management/commands/
    │   └── seed_demo.py            Comando para cargar datos de ejemplo.
    └── templates/comisiones/
        └── index.html              HTML + CSS + aplicación Vue.
```

---

## 3. Base de datos: las tres tablas

Definidas en `comisiones/models.py`.

### Vendedor

| Campo | Tipo | Notas |
|---|---|---|
| `id` | AutoField | Clave primaria. |
| `nombre` | CharField(120) | Único. |
| `email` | EmailField | Opcional. |

### Regla

| Campo | Tipo | Notas |
|---|---|---|
| `id` | AutoField | Clave primaria. |
| `nombre` | CharField(120) | Nombre descriptivo del tramo. |
| `monto_minimo` | Decimal(12, 2) | Límite inferior, **incluido**. |
| `monto_maximo` | Decimal(12, 2), nullable | Límite superior, **incluido**. Vacío = sin límite. |
| `porcentaje` | Decimal(5, 2) | Porcentaje entre 0 y 100. |

### Venta

| Campo | Tipo | Notas |
|---|---|---|
| `id` | AutoField | Clave primaria. |
| `vendedor` | ForeignKey → Vendedor | Relación N ventas ↔ 1 vendedor (`related_name="ventas"`). |
| `fecha` | DateField | Fecha de la venta; tiene índice para filtrar por rango. |
| `monto` | Decimal(12, 2) | Importe de la venta. |
| `descripcion` | CharField(200) | Opcional. |

**Relaciones:** `Venta` pertenece a un `Vendedor` mediante una clave foránea.
`Regla` es una tabla de tramos globales: no tiene clave foránea, se consulta en el
momento del cálculo según el monto de cada venta. Las tres tablas forman el modelo
de comisiones.

`Regla.clean()` valida que `monto_maximo` no sea menor que `monto_minimo`. Los montos
y porcentajes tienen validadores de rango.

Los montos se guardan como `Decimal` para evitar errores de redondeo.

---

## 4. Cálculo de la comisión

Implementado en `comisiones/calculos.py`, en las funciones `buscar_regla`,
`redondear` y `calcular_comisiones`.

### Regla de negocio

1. Se toman todas las reglas ordenadas por `monto_minimo` de menor a mayor.
2. Se toman las ventas cuya `fecha` esté entre `desde` y `hasta` (**ambas inclusive**).
3. Para cada venta se busca la **primera** regla que cumpla:

   ```
   monto_minimo <= monto <= monto_maximo
   ```

   Si `monto_maximo` es `NULL`, solo se exige `monto >= monto_minimo`.
4. La comisión de la venta es:

   ```
   comisión = redondear_2_decimales(monto × porcentaje / 100)
   ```

   El redondeo es `ROUND_HALF_UP` (medio hacia arriba) y se aplica **venta por venta**
   antes de sumar.
5. Se acumulan por vendedor: número de ventas, total vendido, comisión y detalle.
6. Se acumulan los totales generales. Si una venta no coincide con ninguna regla, su
   comisión es 0 y se cuenta en `sin_regla` para avisar en la pantalla.

### Ejemplo

Con las reglas de ejemplo:

| Regla | Rango | % |
|---|---|---|
| Ventas hasta 1.000 | 0 a 1.000 | 2 % |
| Ventas de 1.000,01 a 5.000 | 1.000,01 a 5.000 | 5 % |
| Ventas mayores a 5.000 | 5.000,01 en adelante | 8 % |

Una venta de `3457.99` cae en la segunda regla: `3457.99 × 5 / 100 = 172.8995`, que se
redondea a `172.90`.

### Consideraciones

- Los límites son inclusivos. Para evitar ambigüedades, las reglas de ejemplo usan
  `1000.00` y `1000.01` como frontera.
- Si dos reglas se solapan, gana la que tenga menor `monto_minimo` (por el orden).
- La respuesta incluye **todos los vendedores**, incluso si no tuvieron ventas en el
  rango (aparecen con 0 ventas y comisión 0).
- El cálculo se hace en el momento de la consulta; no se guarda una comisión calculada
  en la base de datos. Así, si cambia una regla o se corrige una venta, el resultado
  se actualiza automáticamente.

---

## 5. La API

Definida en `comisiones/views.py` y montada en `comisiones/urls.py`.

### `GET /api/comisiones/`

Parámetros de consulta (query string):

| Parámetro | Obligatorio | Formato | Valor por defecto |
|---|---|---|---|
| `desde` | No | `YYYY-MM-DD` | Primer día del mes actual. |
| `hasta` | No | `YYYY-MM-DD` | Fecha actual. |

La fecha actual y la del valor por defecto se toman con `date.today()` del servidor.

**Errores (HTTP 400)** con `{"error": "..."}`:

- Fecha con formato inválido o inexistente (por ejemplo `2026-02-30`).
- `desde` posterior a `hasta`.

**Respuesta (HTTP 200):**

```json
{
  "desde": "2026-12-01",
  "hasta": "2026-12-17",
  "vendedores": [
    {
      "vendedor_id": 1,
      "vendedor": "Ana Torres",
      "num_ventas": 2,
      "total_ventas": 1297.99,
      "comision": 25.96,
      "detalle": [
        {
          "venta_id": 6,
          "fecha": "2026-12-08",
          "descripcion": "Renovación anual",
          "monto": 1234.56,
          "regla": "Ventas de 1.000,01 a 5.000",
          "porcentaje": 5.0,
          "comision": 61.73
        }
      ]
    }
  ],
  "totales": {
    "num_ventas": 9,
    "total_ventas": 33054.47,
    "comision": 2052.69,
    "sin_regla": 0
  },
  "reglas": [
    {
      "id": 1,
      "nombre": "Ventas hasta 1.000",
      "monto_minimo": 0.0,
      "monto_maximo": 1000.0,
      "porcentaje": 2.0
    }
  ]
}
```

Notas:

- `porcentaje` y `regla` valen `null` en el detalle cuando ninguna regla aplica.
- `reglas` devuelve la configuración vigente para mostrarla en pantalla.
- Los `Decimal` se convierten a `float` solo al serializar la respuesta
  (función `_numero`). El cálculo interno siempre usa `Decimal`.

La vista `index` simplemente renderiza `comisiones/index.html`.

---

## 6. El frontend

Archivo: `comisiones/templates/comisiones/index.html`.

- Django entrega el HTML y dentro se carga **Vue 3** desde unpkg
  (`vue.global.prod.js`). No hay archivos `.vue` ni bundler.
- El bloque de la aplicación está dentro de `{% verbatim %}...{% endverbatim %}` para
  que Django no interprete las llaves `{{ }}` de Vue.
- Los estilos están en un `<style>` en la misma plantilla: diseño sobrio en tonos
  grises y azul oscuro, adaptable a móvil, sin librerías de CSS.

### Flujo de la interfaz

1. Al cargar, `data()` inicializa `desde` (primer día del mes actual) y `hasta` (hoy)
   usando la fecha local del navegador.
2. `mounted()` llama a `calcular()`.
3. `calcular()` valida las fechas, hace `fetch("/api/comisiones/?desde=...&hasta=...")`
   y guarda la respuesta en `resultado`.
4. La plantilla muestra:
   - Tarjetas: ventas del periodo, total vendido y comisión total.
   - Aviso si hay ventas sin regla (`sin_regla > 0`).
   - Tabla resumen por vendedor con totales al pie.
   - Botón **Detalle** por vendedor: muestra la tabla de ventas individuales con la
     regla y el porcentaje aplicados.
   - Desplegable con las reglas configuradas.
5. El formulario de fechas llama a `calcular()` al pulsar el botón o presionar Enter.
6. Durante la petición el botón se deshabilita y muestra «Calculando…». Los errores se
   muestran en un recuadro rojo.

### Formato de moneda

En el script de Vue:

```js
const formatoMoneda = new Intl.NumberFormat("es-CO", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
```

`money()` antepone `$ `. Para cambiar de moneda o de formato regional, modifica el
locale (`"es-CO"`) y el símbolo en ese método.

---

## 7. Administración de datos

Django Admin está disponible en `/admin/` y sirve como interfaz de gestión (no hay
formularios de creación en la pantalla principal).

Modelos registrados en `comisiones/admin.py`:

- **Vendedores:** alta, edición y búsqueda por nombre o email.
- **Reglas:** alta y edición de tramos y porcentajes; se valida que el máximo no sea
  menor que el mínimo.
- **Ventas:** alta y edición con filtros por vendedor y fecha, búsqueda por descripción
  o vendedor y navegación jerárquica por fecha.

Para entrar hace falta un superusuario (`python manage.py createsuperuser`).

---

## 8. Configuración de Django

Archivo: `ventas_project/settings.py`.

| Variable de entorno | Uso | Valor por defecto |
|---|---|---|
| `SECRET_KEY` | Clave secreta de Django. En Render se genera automáticamente. | Clave insegura de desarrollo. |
| `DEBUG` | Activa el modo de depuración. | `False` (se activa con `True`). |
| `ALLOWED_HOSTS` | Lista de hosts separados por coma. | `localhost,127.0.0.1` |
| `RENDER_EXTERNAL_HOSTNAME` | La define Render; se añade a `ALLOWED_HOSTS` y a `CSRF_TRUSTED_ORIGINS`. | — |
| `CSRF_TRUSTED_ORIGINS` | Orígenes permitidos para CSRF (útil con dominio propio). | Vacío |
| `DATABASE_URL` | Cadena de conexión de PostgreSQL en Render. | Sin definir: usa SQLite local. |

- **Base de datos:** se usa `dj-database-url`. En local, sin `DATABASE_URL`, se crea
  `db.sqlite3`; en Render se conecta a PostgreSQL.
- **Estáticos:** WhiteNoise sirve los archivos estáticos (los del admin) en producción.
  `collectstatic` los copia a `staticfiles/` con almacenamiento comprimido y versionado.
- **Seguridad en producción:** con `DEBUG=False` se activan cookies seguras y se confía
  en el proxy HTTPS de Render (`SECURE_PROXY_SSL_HEADER`).
- **Idioma y zona horaria:** `LANGUAGE_CODE = "es"`, `TIME_ZONE = "UTC"`. Las fechas de
  las ventas son `DateField` sin hora; cámbialo si necesitas otra zona.

---

## 9. Datos de ejemplo

Comando: `python manage.py seed_demo`.

- Solo inserta datos si `Vendedor`, `Regla` y `Venta` están todas vacías. Si ya hay
  datos, muestra un aviso y no hace nada.
- Crea 3 reglas (2 %, 5 % y 8 %), 4 vendedores y 32 ventas repartidas en los últimos
  75 días con una semilla aleatoria fija.
- Para reiniciar en local: borra `db.sqlite3`, ejecuta `migrate` y luego `seed_demo`.

---

## 10. Ejecución en local

Requisitos: Python 3.12 o superior (el proyecto se desarrolló con Python 3.14 y
Django 6.1).

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

export DEBUG=True                  # Windows PowerShell: $env:DEBUG="True"
python manage.py migrate
python manage.py seed_demo         # opcional
python manage.py createsuperuser   # opcional, para /admin/
python manage.py runserver
```

Abre <http://127.0.0.1:8000/>.

> En local es importante usar `DEBUG=True`: sin él las cookies seguras impiden iniciar
> sesión en el admin por HTTP y los estáticos se sirven solo si se ejecutó
> `collectstatic`.

---

## 11. Despliegue en Render

### Opción A: Blueprint (recomendada)

El archivo `render.yaml` define dos recursos:

- Un servicio web Python llamado `ventas-comisiones`.
- Una base de datos PostgreSQL llamada `ventas-db`.

Pasos:

1. Sube el proyecto a un repositorio de GitHub.
2. En Render: **New → Blueprint**.
3. Conecta el repositorio y pulsa **Apply**. Render crea la base de datos y el servicio,
   genera `SECRET_KEY` y enlaza `DATABASE_URL`.
4. Espera a que termine el build y el servicio quede disponible en
   `https://<nombre>.onrender.com`.
5. En la página del servicio, pestaña **Shell**, ejecuta:

   ```bash
   python manage.py createsuperuser
   python manage.py seed_demo   # opcional
   ```

Comandos que usa Render (ya están en `render.yaml`):

| Fase | Comando |
|---|---|
| Build | `bash build.sh` → instala dependencias y ejecuta `collectstatic`. |
| Start | `python manage.py migrate --noinput && gunicorn ventas_project.wsgi:application` |

Las migraciones se aplican automáticamente en cada arranque. Cada `git push` a la rama
conectada dispara un nuevo despliegue.

### Opción B: configuración manual

1. Crea una base de datos PostgreSQL en Render y copia su **Internal Database URL**.
2. Crea un **Web Service** conectado al repositorio con:
   - Runtime: Python.
   - Build Command: `bash build.sh`
   - Start Command: `python manage.py migrate --noinput && gunicorn ventas_project.wsgi:application`
3. Variables de entorno del servicio:
   - `DATABASE_URL`: la URL interna de la base.
   - `SECRET_KEY`: un valor largo y aleatorio.
   - `PYTHON_VERSION`: `3.13.7` (o la versión disponible que prefieras, siempre ≥ 3.12).
   - `WEB_CONCURRENCY`: `2` (opcional).
   - `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS`: solo si usas un dominio propio.
4. Si usas un dominio propio, añade el dominio a `ALLOWED_HOSTS` y
   `https://tudominio.com` a `CSRF_TRUSTED_ORIGINS`.

### Notas sobre Render

- `RENDER_EXTERNAL_HOSTNAME` la asigna Render automáticamente; el código la añade a
  `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS`, por lo que el dominio `.onrender.com`
  funciona sin configuración extra.
- El plan gratuito de PostgreSQL de Render puede tener límite de tiempo o capacidad.
  Para producción real, cambia `plan: free` en `render.yaml` por un plan pago o crea
  la base con el plan que necesites.
- Si el build falla por la versión de Python, ajusta `PYTHON_VERSION` en `render.yaml`
  a una versión disponible en Render (3.12 o superior).
- No se necesita ningún servicio adicional para el frontend: Vue se sirve desde el CDN
  y la página la entrega el mismo Django.

---

## 12. Personalización habitual

| Quiero... | Dónde cambiarlo |
|---|---|
| Cambiar los tramos y porcentajes | Admin → Reglas, o `seed_demo.py` para los datos iniciales. |
| Cambiar el símbolo o formato de moneda | `index.html`, constante `formatoMoneda` y método `money()`. |
| Cambiar la zona horaria | `TIME_ZONE` en `ventas_project/settings.py`. |
| Añadir campos a un modelo | Editar `models.py`, ejecutar `makemigrations` y `migrate`, y ajustar `calculos.py`/`views.py`/`admin.py` si aplica. |
| Mostrar solo vendedores con ventas | En `calculos.py`, filtrar los elementos con `num_ventas > 0` antes de devolverlos. |
| Añadir autenticación a la pantalla principal | Decorar `index` y `api_comisiones` con `@login_required` y configurar `LOGIN_URL`. |
| Cambiar el título o los textos | `index.html` (cabecera y etiquetas) y los `verbose_name` de `models.py`. |

---

## 13. Limitaciones conocidas

- El cálculo se hace al vuelo: para volúmenes muy grandes de ventas convendría
  precalcular o paginar.
- Las reglas son globales (no por vendedor) y no hay historial de cambios de reglas.
- La pantalla principal es pública; solo el admin requiere inicio de sesión.
- La respuesta incluye el detalle de todas las ventas del rango; para rangos muy
  grandes el JSON puede crecer bastante.
- El redondeo es por venta y luego se suma; si se necesitara redondear por vendedor o
  por mes, habría que ajustar `calculos.py`.
- La moneda es única y genérica (`$`), configurable en la plantilla.

---

## 14. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `DisallowedHost` en Render | Uso de dominio propio sin declararlo. | Añade el dominio a `ALLOWED_HOSTS`. |
| El admin se ve sin estilos | No se ejecutó `collectstatic`. | Ejecuta `python manage.py collectstatic` o revisa el build. |
| Error de CSRF al iniciar sesión en local | `DEBUG=False` sobre HTTP. | Usa `DEBUG=True` en local. |
| `No module named django` | Entorno virtual no activado. | Activa `.venv` e instala `requirements.txt`. |
| La página carga pero la tabla no aparece | Error de la API. | Abre `/api/comisiones/` directamente o revisa los logs del servicio. |
| La base de Render no conecta | `DATABASE_URL` ausente o base expirada. | Revisa la variable de entorno y el estado de la base. |
| El frontend no muestra ventas | Rango sin ventas o base vacía. | Crea datos en `/admin/` o ejecuta `seed_demo`. |

Para revisar errores en Render, abre la pestaña **Logs** del servicio. Ahí aparecen las
peticiones y los errores de Django/Gunicorn.

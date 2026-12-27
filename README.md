# Creador de GIFs

Aplicación de escritorio en **Python** que convierte una secuencia de imágenes
(fotogramas) en un **GIF en bucle**. Interfaz gráfica con **PySide6** (Qt) y
procesamiento de imágenes con **Pillow**.

## Características

- Añade fotogramas con el botón **Añadir imágenes…** o arrastrando y soltando
  archivos y carpetas sobre la ventana.
- Formatos de entrada: PNG, JPG/JPEG, WebP, BMP, GIF, TIFF. Si una imagen tiene
  orientación EXIF (fotos de móvil), se corrige automáticamente.
- Reordena los fotogramas con **Subir / Bajar**, quítalos con **Quitar** (o la
  tecla `Supr`) y vacía la lista con **Limpiar**.
- **Vista previa animada** que reproduce los fotogramas a la velocidad elegida
  (con botón para pausar).
- Ajustes del GIF:
  - **Duración por fotograma** en milisegundos (con su equivalencia en fps).
  - **Bucle infinito** o un número concreto de repeticiones.
  - **Tamaño** de salida: ancho y/o alto en píxeles. Si dejas ambos en
    «Original/Automático» se usa el tamaño del primer fotograma; si indicas solo
    un lado, el otro se calcula manteniendo la proporción. Los fotogramas de
    distinta proporción se escalan para caber y se centran.
  - **Fondo**: color sólido (por defecto blanco) o **fondo transparente** para
    conservar el canal alfa de PNG/WebP.
  - **Optimizar el tamaño del archivo** (reduce las paletas de color).
- La generación se ejecuta en un hilo aparte con barra de progreso, para que la
  ventana no se congele. Al terminar permite abrir el GIF creado.

## Requisitos

- Python 3.9 o superior (probado con Python 3.14).
- [Pillow](https://python-pillow.org/) `>= 10.0`
- [PySide6](https://doc.qt.io/qtforpython-6/) `>= 6.5`

## Instalación

```bash
cd creador_gifs
python3 -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

> En algunas distribuciones Linux, PySide6 necesita las librerías de sistema
> habituales de Qt (por ejemplo `libegl1`, `libxkbcommon-x11-0`, `libxcb-cursor0`).
> Si al arrancar aparece un error sobre la plataforma `xcb`, instálalas con el
> gestor de paquetes de tu distribución.

## Uso

```bash
source .venv/bin/activate
python3 creador_gifs.py
```

1. Pulsa **Añadir imágenes…** y selecciona los fotogramas (o arrástralos a la
   lista). El orden de la lista es el orden de reproducción.
2. Ajusta la duración, el bucle, el tamaño y el fondo si lo necesitas. La vista
   previa se actualiza al instante.
3. Pulsa **Crear GIF…**, elige dónde guardarlo y espera a que termine. El
   archivo se guarda con extensión `.gif` (se añade automáticamente si falta).

## Fotogramas de ejemplo

En la carpeta [`prueba_ejemplo/`](prueba_ejemplo) hay una secuencia lista para
probar la aplicación:

| Archivo | Descripción |
|---|---|
| `frame-00.png` … `frame-11.png` | 12 fotogramas PNG RGBA de 160×120 con transparencia, numerados en orden. |
| `mi_gif.gif` | GIF de ejemplo generado con la aplicación a partir de esos fotogramas (160×120, 12 fotogramas, 150 ms por fotograma, bucle infinito). |

Los fotogramas provienen de los archivos de prueba de **Canbari**:
<https://canbari.com/format-test-files/source-png-frames.zip> (página:
<https://canbari.com/format-test-files>), publicados bajo licencia
[CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/), por
lo que se pueden copiar y redistribuir libremente.

Cómo probarla:

1. Ejecuta `python3 creador_gifs.py`.
2. Arrastra la carpeta `prueba_ejemplo` a la lista, o pulsa **Añadir imágenes…**
   y selecciona los archivos `frame-*.png`.
3. Marca **Fondo transparente** si quieres conservar el canal alfa, ajusta la
   duración o el tamaño y pulsa **Crear GIF…**.

> Si arrastras la carpeta completa, la aplicación también añadirá `mi_gif.gif`
> como un fotograma más (es un GIF válido). Para usar solo los 12 fotogramas,
> añádelos con **Añadir imágenes…** o quita `mi_gif.gif` de la lista con
> **Quitar**.

## Ajustes: detalle

| Ajuste | Comportamiento |
|---|---|
| Duración por fotograma | Tiempo que se muestra cada fotograma. El formato GIF almacena el tiempo en centésimas de segundo (10 ms), así que valores como 25 ms se redondean al más cercano. |
| Bucle infinito | Marca la extensión de bucle infinito del GIF (`loop = 0`). |
| Repeticiones | Solo se activa si desmarcas el bucle infinito. «3 veces» significa que el GIF se reproduce 3 veces en total (en el archivo se escribe `loop = 2`, que son las repeticiones *adicionales*). |
| Tamaño | `Original` + `Automático` = mismo tamaño que el primer fotograma. Si indicas un solo lado, el otro se calcula proporcionalmente. Si indicas ambos, los fotogramas se ajustan dentro de ese lienzo (sin deformarse) y se centran sobre el color de fondo. |
| Fondo transparente | Conserva la transparencia. GIF solo admite transparencia total (1 bit), sin semitransparencias ni degradados suaves. |
| Optimizar | Reduce el tamaño del archivo a costa de algo de calidad en degradados. |

## Arquitectura

El proyecto sigue una **arquitectura en capas** clásica (presentación,
aplicación, dominio e infraestructura/persistencia) con el patrón repositorio:

```
                 ┌──────────────────────────┐
                 │       presentación       │  PySide6: ventana, vista previa, ajustes
                 └────────────┬─────────────┘
                              │ usa el caso de uso (inyectado)
                 ┌────────────▼─────────────┐
                 │        aplicación        │  CreateGif + puertos (contratos)
                 └──────┬────────────┬──────┘
                        │ usa        │ implementan
          ┌─────────────▼──┐   ┌─────▼─────────────────────┐
          │    dominio     │   │      infraestructura      │  Pillow: leer imágenes, escribir GIF
          └────────────────┘   └───────────────────────────┘
```

| Capa | Responsabilidad | Depende de |
|---|---|---|
| **Dominio** (`domain/`) | Reglas puras: `GifOptions` y su validación, `Frame`, cálculo de lienzo y centrado, formatos admitidos y `GifCreatorError`. | Nada (ni Qt ni Pillow) |
| **Aplicación** (`application/`) | Caso de uso `CreateGif` y puertos `FrameRepository` / `GifRepository` (contratos). Orquesta sin saber cómo se leen o guardan los archivos. | Dominio |
| **Infraestructura** (`infrastructure/`) | Implementa los puertos con Pillow: `PillowFrameRepository` (lee y prepara imágenes) y `PillowGifRepository` (escribe el GIF). | Aplicación y dominio |
| **Presentación** (`presentation/`) | Todo lo visual con PySide6. Recibe el caso de uso por inyección de dependencias y no conoce la infraestructura. | Dominio (tipos y formatos) |
| **Composición** (`app.py`, `__init__.py`) | Unen las piezas: `app.py` arranca Qt e inyecta `CreateGif(PillowFrameRepository(), PillowGifRepository())` en la ventana; `create_gif()` de `__init__.py` es el atajo para usar la librería sin interfaz. | Todas |

La regla de dependencia se cumple: las capas internas no conocen a las externas
y la infraestructura se conecta mediante interfaces definidas en aplicación.

## Estructura del proyecto

```
creador_gifs/
├── creador_gifs.py                      # Lanzador: python3 creador_gifs.py
├── requirements.txt
├── README.md
├── prueba_ejemplo/                      # 12 fotogramas PNG de ejemplo + mi_gif.gif
├── gif_creator/
│   ├── __init__.py                      # Fachada pública: create_gif, GifOptions...
│   ├── app.py                           # Composición: Qt + caso de uso + ventana
│   ├── domain/
│   │   ├── constants.py                 # Límites y valores por defecto
│   │   ├── errors.py                    # GifCreatorError
│   │   ├── formats.py                   # Extensiones admitidas
│   │   ├── frame.py                     # Entidad Frame (píxeles RGBA)
│   │   ├── geometry.py                  # Lienzo final y centrado
│   │   └── options.py                   # GifOptions con validación
│   ├── application/
│   │   ├── ports.py                     # Contratos FrameRepository y GifRepository
│   │   └── create_gif.py                # Caso de uso CreateGif
│   ├── infrastructure/
│   │   ├── pillow_frame_repository.py   # Carga y prepara imágenes con Pillow
│   │   └── pillow_gif_repository.py     # Escribe el GIF con Pillow
│   └── presentation/
│       ├── formatting.py                # Texto legible para tamaños y fps
│       ├── theme.py                     # Hoja de estilos
│       ├── image_render.py              # Imágenes de Pillow a recursos de Qt
│       ├── frame_list.py                # Lista de fotogramas y arrastrar/soltar
│       ├── preview.py                   # Panel de vista previa animada
│       ├── settings_panel.py            # Panel de ajustes del GIF
│       ├── worker.py                    # Creación del GIF en segundo plano
│       └── main_window.py               # Ventana principal y coordinación
└── tests/
    ├── test_domain.py                   # Reglas de negocio puras
    ├── test_application.py              # Caso de uso con repositorios falsos
    ├── test_infrastructure.py           # GIF reales con los repositorios de Pillow
    └── test_formatting.py               # Formato de tamaños y fps
```

Cada archivo tiene una única responsabilidad. Las capas de dominio, aplicación e
infraestructura no dependen de Qt, así que puedes usarlas desde un script, una
API o una futura versión web.

## Usar la lógica sin interfaz

```python
from gif_creator import GifOptions, create_gif

create_gif(
    ["fotogramas/001.png", "fotogramas/002.png", "fotogramas/003.png"],
    "salida.gif",
    GifOptions(
        duration_ms=80,          # 80 ms por fotograma ≈ 12,5 fps
        loop=0,                  # 0 = bucle infinito
        width=480,               # alto calculado automáticamente
        background=(255, 255, 255),
        optimize=True,
    ),
)
```

## Pruebas

```bash
python3 -m unittest discover -s tests -v
```

Las 31 pruebas están separadas por capa:

- `test_domain.py`: validación de opciones, geometría del lienzo, entidad `Frame`
  y formatos admitidos.
- `test_application.py`: el caso de uso `CreateGif` con repositorios falsos en
  memoria (orden de llamadas, extensión automática, paso de opciones y progreso,
  lista vacía).
- `test_infrastructure.py`: GIF reales con Pillow (bucle infinito y
  repeticiones finitas, duración, escalado, lienzo con fondo y centrado,
  transparencia, orientación EXIF, GIF animado como entrada, extensión
  automática, callback de progreso y errores de lectura/escritura).
- `test_formatting.py`: formato de tamaños y fps.

### Requisitos de la lógica sin interfaz

`domain/`, `application/` e `infrastructure/` solo necesitan **Pillow**; PySide6
solo hace falta para abrir la interfaz.

## Notas y limitaciones

- Los colores del GIF se limitan a 256 por fotograma; en fotos con degradados
  suaves puede aparecer algo de posterización (es una limitación del formato).
- Los GIF animados que se usan como fotograma de entrada aportan solo su primer
  fotograma.
- Los archivos se leen en memoria antes de guardar el GIF; secuencias muy
  grandes (cientos de imágenes de muchos megapíxeles) consumirán bastante RAM y
  tardarán más.
- No se admiten SVG ni AVIF/HEIC (Pillow no los decodifica de serie).

## Posibles mejoras

- Exportar también a WebP/MP4 animado o APNG.
- Orden natural de nombres (`foto_2.png` antes que `foto_10.png`) al añadir
  carpetas.
- Distinta duración por fotograma o efecto «ping-pong» (ida y vuelta).
- Perfiles de exportación (por ejemplo, GIF pequeño para chat y GIF grande).

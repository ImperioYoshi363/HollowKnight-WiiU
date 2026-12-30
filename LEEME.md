# Hollow Knight para Wii U

Un programa de Windows que convierte **tu propia copia de Hollow Knight de PC** (Steam o GOG) en un juego para tu **Wii U**, a
720p. [README in English](README.md)

![El programa trabajando](docs/ventana_es.png)

> **No trae archivos del juego.** Aquí solo están el programa y el código del port de Wii U. Lo demás se convierte en tu PC, con
> tu copia, y ahí se queda. Hollow Knight y todo su arte, música y textos son de Team Cherry: compra el juego para usar esto.
> Es un proyecto de aficionados, sin fines de lucro y sin relación con Team Cherry ni Nintendo. Por favor, no subas a internet
> el juego convertido.

Está hecho sobre [HK3DS](https://github.com/silviognotti/HK3DS), el port de Hollow Knight para Nintendo 3DS de silviognotti y
sus colaboradores. El motor del juego y la conversión de sus datos son trabajo suyo; este proyecto los lleva a la Wii U, con el
arte a 720p y las cinemáticas del inicio en video de 720p.

## Qué necesitas

- Hollow Knight instalado en el PC, versión de Windows.
- Windows 10 u 11 de 64 bits. Mejor con 16 GB de memoria o más.
- Unos 25 GB libres en el disco mientras se crea; mejor en un SSD.
- Conexión a internet la primera vez (descarga unos 250 MB).
- Una Wii U con [Aroma](https://aroma.foryour.cafe/) y unos 6 GB libres en su tarjeta SD.

### ¿Tengo que instalar algo más?

**No, solo el juego.** No necesitas Python, .NET, devkitPro, un compilador ni un emulador:

| Pieza | De dónde sale |
|---|---|
| Hollow Knight para Windows | **Lo instalas tú**, desde tu biblioteca de Steam o GOG |
| Python 3.14 con NumPy, Pillow, PyYAML y cryptography | Dentro del .zip. No toca el Python que ya tengas |
| El programa de Wii U, ya compilado, y wuhbtool | Dentro del .zip |
| AssetRipper 2.0.0 y FFmpeg | El programa los descarga solo la primera vez, en su carpeta de trabajo |
| .NET Framework 4 | Ya viene con Windows 10 y 11 |

## Cuánto tarda

| PC | Crear el juego |
|---|---|
| 6 núcleos (Ryzen 5 5600X), 16 GB de memoria, SSD | **unas 2 horas** (medido, con otro trabajo pesado durante la primera mitad) |
| El mismo PC a velocidad *Tranquila*, para seguir usándolo | de 3 a 4 horas (calculado) |
| 4 núcleos, 8 GB de memoria, SSD | de 4 a 6 horas (calculado) |

En un disco duro en vez de un SSD tarda más. Aparte van la primera descarga (unos 250 MB) y la copia a la tarjeta SD: unos 10
minutos, comprobación incluida, con la tarjeta usada aquí. La ventana muestra lo que falta, y puedes detenerlo y seguir después sin
perder lo hecho.

## Cómo se usa

1. Descarga el .zip de [Releases](https://github.com/ImperioYoshi363/HollowKnight-WiiU/releases) y descomprímelo completo.
2. Abre `Hollow Knight para Wii U.exe` y elige el idioma (español, inglés, portugués o francés).
3. Revisa que encontró tu juego y pulsa **Crear**. Tarda [unas 2 horas en un PC de 6 núcleos](#cuánto-tarda).
   Puedes detenerlo, cerrar la ventana o apagar el PC, y después sigue donde iba.
4. Pon en el PC la tarjeta SD de tu Wii U, elígela y pulsa **Copiar a la SD**. Cada archivo se vuelve a leer para comprobarlo.
   Si ya tenías el juego, tus partidas y ajustes no se tocan.
5. Pon la tarjeta en la Wii U y abre Hollow Knight desde el menú de la consola.

El programa no está firmado, así que Windows puede avisar de que no lo conoce. La primera vez descarga
[AssetRipper](https://github.com/AssetRipper/AssetRipper) y [FFmpeg](https://ffmpeg.org) de sus propias páginas.

## Qué se ha probado

- **En una Wii U real** (Aroma): el juego hecho con estos mismos conversores, a unos 60 FPS, con cargas rápidas, las cinemáticas
  del inicio a 720p y guardado. Todavía nadie lo ha jugado de principio a fin en la consola.
- **El programa de Windows, desde cero**, en un PC (Windows 11) con la copia de Steam, versión 1.5.12620: se detuvo y se reanudó a
  propósito, y el resultado se comparó con el juego probado en la consola. Escenarios, colisiones, videos y efectos de sonido son
  idénticos; lo demás solo cambia en el orden y los nombres que AssetRipper pone en cada extracción.
- Las 480 salas arrancan en el banco de pruebas del PC, y el juego creado desde cero arranca en Cemu 2.6 a 60 FPS (Cemu necesita
  `--force-interpreter`).

Sin probar todavía: la copia de GOG, otros PC, otras versiones del juego y las descargas automáticas desde las páginas reales
(solo desde un servidor de prueba). Si falla un paso, `registro.txt`, en la carpeta de trabajo, tiene los detalles. Los avisos son
bienvenidos.

## Compilarlo

Solo hace falta para cambiar el código; para jugar, usa el .zip de Releases. Aquí sí hay que instalar esto:

| Programa | Versión usada | Para qué |
|---|---|---|
| [devkitPro](https://devkitpro.org/wiki/Getting_Started) con `pacman -S wiiu-dev` | devkitPPC r51 (GCC 16.2.0), wut 1.9.2 | el programa de Wii U y wuhbtool |
| [Python](https://www.python.org/downloads/) para Windows, 64 bits | 3.14.10 (tiene que ser 3.14) | la conversión; se copia dentro del programa |
| [MSYS2](https://www.msys2.org) con `pacman -S mingw-w64-ucrt-x86_64-gcc` | GCC 16.2.0 | `bc3.dll`, el compresor de texturas |
| [Git para Windows](https://git-scm.com/download/win) | 2.49 | bajar el código y armar el programa |
| .NET Framework 4 | viene con Windows | su `csc.exe` compila la ventana |

Los comandos están en el [README en inglés](README.md#building-it). Los comentarios del código propio están en español.

## Créditos

- **Team Cherry** creó Hollow Knight. Esto solo es una forma de jugar tu propia copia en otra consola.
- **[HK3DS](https://github.com/silviognotti/HK3DS)**, de **silviognotti** y sus colaboradores (MIT): el motor del juego y la conversión
  de sus datos. Sin su trabajo esto no existiría.
- **[moonlight-wiiu](https://github.com/GaryOderNichts/moonlight-wiiu)**, de **GaryOderNichts** (GPL-3.0): el sombreador de las
  cinemáticas y cómo usar el decodificador de video de la Wii U.
- **[SDL](https://github.com/devkitPro/SDL)** para Wii U (zlib): el sombreador que dibuja lo demás.
- **[devkitPro](https://devkitpro.org)**: wut, devkitPPC y wuhbtool, las herramientas con las que se hace todo el homebrew de Wii U.
- **[AssetRipper](https://github.com/AssetRipper/AssetRipper)** (GPL-3.0) y **[FFmpeg](https://ffmpeg.org)** con x264 (GPL): extraen el juego y
  convierten sus videos y sonidos.
- stb (Sean Barrett), libdeflate (Eric Biggers), tinf (Joergen Ibsen), newlib, Python, NumPy, Pillow, PyYAML, cryptography, y Cemu
  y Aroma, usados para probarlo.

La lista completa, con versiones y textos de las licencias, está en [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Licencia

GPL-3.0 o posterior ([LICENSE](LICENSE)); HK3DS conserva su licencia MIT ([texto](hk3ds/LICENSE)). Cubren solo el código, nunca
Hollow Knight ni su contenido.

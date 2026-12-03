# Windrop

Receptor tipo AirDrop para Windows. El iPhone envía fotos, vídeos y texto por WiFi; el PC muestra una tarjeta con miniatura, "Aceptar" o "Rechazar", y los archivos aceptados caen en `Escritorio\Fotos y Videos iPhones\`.

Interfaz PySide6 con radar sonar animado, bandeja del sistema, icono propio y arranque automático al iniciar sesión. Página móvil con selector nativo de galería, cajón de miniaturas y botón grande "Enviar archivos".

## Correr desde fuente

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Compilar el ejecutable

```powershell
.\build_exe.ps1
```

Salida: `dist\Windrop.exe` (~53 MB, one-file, icono embebido).

## Instalar arranque automático

```powershell
.\install.ps1
```

Copia el `.exe` a `%LOCALAPPDATA%\Windrop\` y deja un acceso directo en la carpeta Startup de Windows.

## Uso

1. Abre Windrop en el PC. La ventana muestra una URL tipo `http://192.168.x.x:8777`.
2. Clic en la URL la copia al portapapeles.
3. Desde el iPhone, en la misma WiFi, abre esa URL en Safari.
4. Toca "Añadir desde la galería", elige fotos o vídeos, pulsa "Enviar archivos".
5. En el PC aparece la tarjeta con miniatura. "Aceptar" guarda, "Rechazar" descarta.

Carpeta de destino: `Escritorio\Fotos y Videos iPhones\`

## Nota sobre AirDrop nativo

El Share Sheet nativo del iPhone solo habla AWDL (Apple Wireless Direct Link), una capa 802.11 propietaria que Windows no implementa. Windrop usa HTTP sobre WiFi local — la forma honesta de hacerlo sin hardware extra. Para aparecer dentro del propio AirDrop del iPhone hace falta un puente Linux (Raspberry Pi + dongle Atheros AR9271) corriendo OWL + OpenDrop, forwardeando a Windows por SMB.

## Estructura

```
main.py            UI PySide6, radar, bandeja, flujo de aceptación
server.py          servidor Flask + página web móvil
ble.py             advertiser Bluetooth LE (opcional, auto-degrada)
make_icon.py       genera icon.ico / icon.png
build_exe.ps1      build con PyInstaller
install.ps1        instala el exe y registra arranque
```

## Licencia

MIT.

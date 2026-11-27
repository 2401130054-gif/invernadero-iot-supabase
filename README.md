# Invernadero inteligente con Raspberry Pi Pico 2 W y Supabase

Proyecto de la materia **Base de Datos en la Nube** (UPFIM, septiembre - diciembre 2026).
Caso de estudio: **Monitoreo Inteligente de Invernaderos (Smart Agriculture)**.

**Equipo:** Daniela Rojas Arce (lider), Arleth Hernandez Villeda y Monserrath Gomez Atilano.
**Docente:** MDC. Susana Leticia Soto Fernandez.

## Que hace
Una Raspberry Pi Pico 2 W lee la temperatura y humedad ambiental (DHT22) y la humedad del suelo (YL-69).
Si el suelo baja del umbral, enciende una mini bomba de 5 V mediante un relevador. Cada lectura se envia en JSON
por WiFi (HTTPS POST) a la API REST de Supabase, que la guarda con marca de tiempo automatica.

## Hardware
| Componente | Pin |
|---|---|
| DHT22 | GPIO15 |
| YL-69 (salida analogica) | GPIO26 (ADC0) |
| LED indicador | GPIO16 |
| Relevador (IN) | GPIO17 |
| Mini bomba 5 V | contactos COM / NO del relevador |

## Archivos
- `main.py`: codigo MicroPython para la Pico.
- `supabase_setup.sql`: crea la tabla `historico_invernadero`, las politicas y los permisos.

## Como usarlo
1. En Supabase, abre el SQL Editor y ejecuta `supabase_setup.sql`.
2. En `main.py` cambia `WIFI_SSID`, `WIFI_PASS`, `SUPABASE_URL` y `SUPABASE_KEY` por tus datos.
3. Guarda `main.py` en la Pico con Thonny (interprete MicroPython Raspberry Pi Pico).
4. Ejecuta el programa y revisa que la consola muestre `Codigo: 201`.

## Formato del JSON
```json
{"id_nodo": "PICO_W_INVERNADERO_01", "temperatura_amb": 24.5, "humedad_amb": 62.0, "humedad_suelo": 45.8, "estado_bomba": 1}
```

> No subas tus claves reales al repositorio.

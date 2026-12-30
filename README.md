# GitEnAlza: pipeline automático

Cada día, un repo de GitHub que empieza a explotar, explicado en español. Este repositorio lo hace casi todo solo:

```
06:30  Borradores diarios (GitHub Actions)
       1. Foto de estrellas de los repos de menos de 30 días (API de búsqueda de GitHub)
       2. Estrellas ganadas en 24 h comparando con la foto de ayer
       3. Filtro anti estrellas falsas y temas excluidos
       4. Claude lee el README, decide si es apto y redacta los textos en español
       5. Genera el carrusel de 5 imágenes (1080x1350)
       6. Te abre una issue con 3 borradores para elegir
Tú     Comentas "/publicar 2" en la issue desde el móvil (5 minutos)
18:00  Publicar programados: carrusel en Instagram y Threads (y Telegram si lo activas)
Día 1  Renovar tokens: cada mes renueva los tokens de Meta, que caducan a los 60 días
```

En `ejemplo/` tienes un carrusel generado con este código.

## Lo que tienes que hacer tú (una vez, unos 45 minutos)

### 1. Cuentas

1. Crea la cuenta de Instagram **@gitenalza** y pásala a **cuenta profesional** (tipo Creador): Configuración → Tipo de cuenta y herramientas. La API no funciona con cuentas personales.
2. Entra en Threads con esa cuenta; el usuario es el mismo.
3. Opcional: crea un canal de Telegram y un bot con @BotFather, y añade el bot como administrador del canal.

### 2. Repositorio en GitHub

Crea un repositorio **público** (por ejemplo `gitenalza`) y sube esta carpeta. Tiene que ser público por dos motivos: Instagram y Threads descargan las imágenes desde una URL pública (`raw.githubusercontent.com`), y en repos públicos GitHub Actions es gratis. Si quieres, lo creo y lo subo yo: solo dímelo.

### 3. Clave de Claude

En [console.anthropic.com](https://console.anthropic.com) crea una API key. Guárdala como secreto del repo `ANTHROPIC_API_KEY` (Settings → Secrets and variables → Actions → New repository secret).

### 4. App de Meta (Instagram y Threads)

1. En [developers.facebook.com](https://developers.facebook.com) crea una app.
2. Añade el caso de uso **Instagram API (inicio de sesión con Instagram)** y conecta tu cuenta @gitenalza. El panel te da el **ID de usuario de Instagram** y un **token de acceso**. Permiso necesario: `instagram_business_content_publish`.
3. Añade el caso de uso **Threads API** con los permisos `threads_basic` y `threads_content_publish`. Añade tu cuenta como tester, acepta la invitación desde Threads y genera el token y el ID de usuario.
4. Mientras la app esté en modo desarrollo, solo publica en cuentas de testers. Para tu propia cuenta debería bastar; no hace falta pasar la revisión de Meta. (Suposición: el panel de Meta cambia a menudo; si algo no cuadra, te guío.)

### 5. Secretos del repositorio

| Secreto | De dónde sale |
|---|---|
| `ANTHROPIC_API_KEY` | Paso 3 |
| `IG_USER_ID`, `IG_ACCESS_TOKEN` | Paso 4.2 |
| `THREADS_USER_ID`, `THREADS_ACCESS_TOKEN` | Paso 4.3 |
| `GH_PAT` | Token de GitHub de grano fino, solo para este repo, con permiso *Secrets: read and write*. Lo usa la renovación mensual de tokens |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Opcional, paso 1.3 |

Si falta un secreto, esa red simplemente se salta.

### 6. Primera prueba

1. Actions → **Borradores diarios** → *Run workflow*.
2. Abre la issue «Borradores AAAA-MM-DD» que aparecerá.
3. Comenta `/publicar 1 ya` para publicar ahora, o `/publicar 1` para que salga a las 18:00.

Solo tus comentarios cuentan; los de otras personas se ignoran.

## Vídeos con voz

`python -m pipeline.manual posts.json SALIDA --video` hace, además del carrusel, un `video.mp4` vertical de unos 35 segundos: voz en español, capturas reales del repo y la curva de estrellas de tus fotos diarias. Sin música.

```
pip install -r requirements.txt -r requirements-video.txt && npm ci
python -m playwright install --with-deps chromium     # y ffmpeg
```

- La voz es [Piper](https://github.com/OHF-Voice/piper1-gpl) (davefx, entrenada con datos CC0) y se genera en tu máquina. Si una palabra suena mal, añádela a `PRONUNCIA` en `pipeline/voz.py`.
- El vídeo lo monta [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache 2.0). El diseño está en `templates/video.html`.
- Las capturas se hacen solas. Para enseñar la app en marcha, añade `"capturas": [...]` a cada post. `ejemplo/posts.json` tiene el formato.
- Todo es gratis y sin claves. Un vídeo tarda unos 2 minutos en hacerse.
- Se sube a mano: la publicación automática sigue siendo solo del carrusel.

## Ajustes

Todo está en `pipeline/config.py`: edad máxima de los repos, umbrales del filtro, temas excluidos, número de borradores y modelo de Claude. Los textos y el estilo están en `pipeline/write.py`, y el diseño de las imágenes en `templates/carrusel.html`.

Para probar en local sin gastar API: `python -m pipeline.daily --sin-claude`.

## Coste estimado

- GitHub Actions: gratis en repo público.
- Claude (Opus 5.5, 8 repos al día): del orden de 0,30 $ al día, unos 9 $ al mes. Es una estimación. Si quieres menos coste, pon `CLAUDE_MODEL=claude-sonnet-5-5` (aproximadamente la mitad).
- Meta y Telegram: gratis.

## Limitaciones conocidas

- La cifra «+X en 24 h» es real desde el segundo día. El primer día se estima con estrellas/edad y la portada dice «al día de media».
- El filtro de estrellas falsas que mira las cuentas que dan estrella usa GraphQL. Funciona dentro de GitHub Actions; si falla, el repo no se descarta por esa regla.
- Los canales de WhatsApp no tienen API para publicar: hay que reenviar a mano.
- Instagram limita las publicaciones por API (suficiente para 1 al día) y las imágenes tienen que ser JPEG o PNG de hasta 8 MB.
- Todavía no se ha probado la publicación real ni la redacción con Claude, porque necesitan tus claves. El resto (búsqueda, filtro, imágenes, issue) está probado con datos reales del 9 de diciembre de 2026.

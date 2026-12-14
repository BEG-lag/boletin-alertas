# Revisión de términos de uso, robots.txt y privacidad de las fuentes

Revisión hecha el 14-12-2026, antes de escribir cada conector. Cada sitio se consultó con
peticiones sueltas e identificadas, sin saltar ningún control. Ningún boletín ni lista se
guarda en este repositorio.

> Este documento no constituye opinión legal ni asesoría fiscal. Registra lo que publican los
> sitios y señala qué debe validarse con la autoridad competente.

## Resultado

| Fuente | Cómo publica | robots.txt | Controles y avisos | Semáforo | Qué hace boletin-alertas |
|:--|:--|:--|:--|:--|:--|
| Listas oficiales del Pleno de la SCJN | Dos listados HTML con un PDF por sesión | No bloquea las páginas de listas ni los PDF | Sin captcha; PDF sin cifrar; los términos permiten copiar con fines informativos | VERDE | Baja los PDF recientes y busca tus expedientes |
| Boletín Judicial del Poder Judicial de la CDMX | Listado HTML con un PDF diario | Permite todo | PDF que prohíbe extraer texto y dice "SOLO CONSULTA"; búsqueda por expediente con captcha | AMARILLO | Sólo lee el listado y avisa que salió el boletín; no baja ni lee el PDF |
| Listas de acuerdos del Poder Judicial de la Federación | Consulta por órgano y fecha | SISE sin robots.txt | reCAPTCHA; aviso del OAJ contra servicios externos de monitoreo | ROJO | Nada |
| Boletín Jurisdiccional del TFJA | Consulta por fecha, expediente o sala | Permite todo | reCAPTCHA en las tres consultas | ROJO | Nada |

## 1. Listas oficiales del Pleno de la Suprema Corte de Justicia de la Nación

### Cómo publica

- `https://www.scjn.gob.mx/pleno/secretaria-general-de-acuerdos/listas-para-sesion`: "Lista
  Oficial" de asuntos de los que se dará cuenta en cada sesión del Pleno.
- `https://www.scjn.gob.mx/pleno/secretaria-general-de-acuerdos/listas-de-sesion-con-fallos`:
  "Lista Oficial con Resolutivos".
- Cada listado es una tabla HTML (fecha de sesión y liga a un PDF), diez por página. Los PDF viven
  en `/sites/default/files/listas/documento/AAAA-MM-DD/...`; la carpeta es la fecha en que se
  subió el archivo.
- La lista del 8-12-2026 tiene 6 páginas, no está cifrada y trae texto extraíble.
- No son listas de acuerdos ni de notificación: sirven para saber cuándo un asunto se lista para
  sesión y cuándo se resuelve. Las notificaciones de la Corte se consultan en otros sistemas
  (`www2.scjn.gob.mx`) que no se revisaron [BRECHA DE DATO].

### robots.txt

Bloquea rutas técnicas de Drupal (`/core/`, `/profiles/`, `/admin/`, `/search/`, `/user/...`,
entre otras). No bloquea `/pleno/...` ni `/sites/default/files/`.

### Términos de uso (`https://www.scjn.gob.mx/terminos-condiciones`)

- Permiten "copiar o imprimir información o porciones del portal [...] con fines exclusivamente
  informativos, académicos, de orientación" o "usar el portal como una fuente de información".
- Prohíben, entre otras cosas, eludir mecanismos técnicos de protección, hacer accesos no
  autorizados, interferir con el portal y comercializar su información.
- Piden que quien reproduzca o procese información del portal cite la localización electrónica
  y la fecha de consulta. Por eso cada aviso trae la liga al PDF y "Consultado el AAAA-MM-DD".
- Incluyen una prohibición de "colocar hipervínculos dentro del portal [...] en otras páginas
  web propias o de terceros, sin la autorización expresa de la SCJN". Los avisos de esta
  herramienta son correos o issues privados del propio usuario, no páginas web
  [SUPUESTO: lectura del autor; validar si la cláusula alcanza a un aviso privado].

### Privacidad

Las listas traen número y tipo de asunto, órgano de origen y, a veces, nombres de quien promueve.
El texto se procesa en memoria y no se guarda; los avisos sólo llevan número, órgano, fecha y
línea. Aviso de datos personales de la SCJN: `https://datos-personales.scjn.gob.mx/`.

### Carga sobre el sitio

Por corrida: dos páginas HTML y los PDF subidos en los últimos 7 días (unos 10 archivos de menos
de 1 MB cada uno [ESTIMADO, con los listados del 14-12-2026]). Con `--fecha` sólo se baja la
lista de esa sesión.

## 2. Boletín Judicial del Poder Judicial de la Ciudad de México

### Cómo publica

- `https://poderjudicialcdmx.gob.mx/consulta-boletin/` lleva a dos rutas:
  - **Boletín completo:** `https://consultabpj.poderjudicialcdmx.gob.mx:2096/consultaboletinpjcdmx`
    lista los últimos días hábiles, cada uno con liga al visor (`/externo/<número>`) y al PDF
    (`/pdf/boletines/pdf_<clave aleatoria>.pdf`). Se consulta sin cuenta.
  - **Búsqueda específica:** `https://sicor.poderjudicialdf.gob.mx/BusquedaExpediente.php`, por
    fecha, expediente o toca y juzgado o sala. Pide captcha.
- El boletín del 14-12-2026 (No. 213) tiene 613 páginas y pesa 42.9 MB.
- No hay API ni datos abiertos del boletín [BRECHA DE DATO: no se encontró en el portal de datos
  abiertos de la CDMX].

### robots.txt

- `poderjudicialcdmx.gob.mx/robots.txt`: sólo bloquea `/wp-admin/`.
- `consultabpj.poderjudicialcdmx.gob.mx:2096/robots.txt`: `Disallow:` vacío, permite todo.
- `sicor.poderjudicialdf.gob.mx/robots.txt`: no existe.

### Términos y avisos

- El portal no publica términos y condiciones de uso.
- **El PDF está cifrado (AES-256) con permisos que prohíben copiar o extraer texto, imprimir y
  modificar.**
- **Cada página lleva la marca de agua "SOLO CONSULTA".**
- SICOR advierte que su información "es de carácter informativo, no es oficial".

### Privacidad

El boletín trae nombres completos de las partes y el tipo de juicio, incluidos asuntos
familiares, sucesiones y pensiones alimenticias. Aviso de privacidad simplificado de SICOR:
`poderjudicialcdmx.gob.mx/unidadtransparencia/wp-content/uploads/AVISO_PRIVACIDAD_SIMPLIFICADO_SICOR.pdf`.
No se encontró un aviso de privacidad propio del Boletín Judicial [BRECHA DE DATO].

### Decisión

Leer el texto del PDF iría contra el permiso que lo prohíbe y contra la marca "SOLO CONSULTA",
así que **boletin-alertas no baja ni lee el PDF**. Si alguien le da ese PDF, se detiene y pide
revisarlo a mano. Lo único que hace con esta fuente es leer el listado HTML (una petición) para
avisar que ya salió el boletín del día, con la liga al visor oficial y la lista de expedientes que
el usuario debe revisar a mano.

El listado responde **403 a las máquinas de GitHub Actions** (prueba del 14-12-2026); desde una
conexión doméstica responde normal con el mismo `User-Agent`. boletin-alertas no reintenta ni
rodea ese bloqueo: el aviso de la CDMX se corre desde la computadora del usuario.

Preguntas abiertas, para validar con la autoridad competente:

1. Si el permiso que impide copiar un PDF es una medida tecnológica de protección en el sentido de
   la LFDA (arts. 114 Bis a 114 Octies) cuando el contenido son textos judiciales, que el art. 14,
   fr. VIII LFDA deja fuera de la protección [SUPUESTO, no verificado].
2. Si la publicidad del Boletín Judicial como medio de notificación permite su lectura automatizada
   por las partes para sus propios asuntos [BRECHA DE DATO: no se revisó la ley procesal local].
3. Si el TSJCDMX puede publicar el boletín sin restricción de copia o en datos abiertos.

## 3. Listas de acuerdos del Poder Judicial de la Federación

### Cómo publica

- **SISE:** `https://www.dgej.cjf.gob.mx/siseinternet/reportes/listaacuerdos.aspx`, por circuito,
  estado, ciudad u órgano y fecha. Formulario con **reCAPTCHA de Google**. La página aclara que la
  información "no se debe tomar como oficial".
- **Portal de Servicios en Línea** (`serviciosenlinea.pjf.gob.mx`, "Juzgados de Distrito y
  Tribunales de Circuito", "Lista de acuerdos"): SISE lo presenta como la vía sin captcha, pero su
  aplicación (`/ServiciosJurisdiccionales/`) carga **reCAPTCHA v3** y manda un token de portador
  en cada consulta.
- No hay API ni datos abiertos [BRECHA DE DATO].

### robots.txt

`www.dgej.cjf.gob.mx`: no existe. `www.serviciosenlinea.pjf.gob.mx`: error 500.
`www.oaj.gob.mx`: sólo bloquea `/transparencia/resources/`.

### Aviso del Órgano de Administración Judicial

`https://www.oaj.gob.mx/2026/aviso_sise_260526.pdf` (26-05-2026): el OAJ "no reconoce ni
autoriza servicios externos de consulta, monitoreo o acceso a expedientes electrónicos o sistemas
institucionales", y advierte responsabilidades por la extracción o intermediación de información
que no sea pública.

### Decisión

Fuera. Ambas consultas tienen controles contra robots y el OAJ se pronunció de forma expresa
contra los servicios de monitoreo.

## 4. Boletín Jurisdiccional del Tribunal Federal de Justicia Administrativa

### Cómo publica

- `https://www.tfja.gob.mx/boletin/jurisdiccional/`: consulta por fecha, número de expediente o
  sala. Es el medio de notificación del juicio contencioso administrativo federal (art. 65 de la
  Ley Federal de Procedimiento Contencioso Administrativo, según la propia página).
- `/boletin/electronico/` y `/boletin/juicio-linea/`: mismas consultas para otros sistemas.
- **Las tres consultas piden reCAPTCHA** (campo `g-recaptcha-response`).

### robots.txt

`Disallow:` vacío para todos, salvo rutas de administración de Drupal y algunos robots con nombre.

### Decisión

Fuera mientras la consulta pida captcha. Falta revisar sus avisos de privacidad
(`/transparencia/avisos_privacidad/`) si algún día se abre un canal sin captcha.

## 5. Reglas que sigue todo conector

- Sólo fuentes con esta revisión hecha y en VERDE para leer su contenido.
- Nunca salta captchas, contraseñas ni permisos de documentos.
- Se identifica con `User-Agent: boletin-alertas/<versión>` y hace pocas peticiones por corrida.
- No guarda el texto ni lo republica; los avisos no llevan nombres de las partes.
- Si una fuente rechaza la petición (401 o 403), no se reintenta ni se rodea el bloqueo.
- Una prueba semanal en vivo (`.github/workflows/live.yml`) sólo lee los listados de la SCJN, para
  notar cambios de formato.

# Paso 0: términos de uso, robots.txt y privacidad de las fuentes

Revisión hecha el 14-12-2026 por Claude Code para BEG, antes de escribir código. Se consultó cada
sitio con peticiones sueltas, identificadas y sin saltar ningún control. No se guardó ningún
boletín ni lista en este repositorio.

> Este documento no constituye opinión legal ni asesoría fiscal. Registra lo que publican los
> sitios y señala qué debe validarse con la autoridad competente.

## Resultado

| Fuente | Cómo publica | robots.txt | Controles y avisos | Semáforo | Decisión |
|:--|:--|:--|:--|:--|:--|
| Boletín Judicial del Poder Judicial de la CDMX | PDF diario (unas 600 páginas) en `consultabpj.poderjudicialcdmx.gob.mx:2096`; buscador por expediente en SICOR | Permite todo | PDF cifrado con permisos `copy:no` y `print:no`; marca de agua "SOLO CONSULTA" en cada página; el buscador por expediente pide captcha | AMARILLO | Fuera del repo público hasta que BEG decida |
| Listas de acuerdos del Poder Judicial de la Federación | Consulta por órgano y fecha en SISE (`dgej.cjf.gob.mx`) y en el Portal de Servicios en Línea | SISE sin robots.txt (404) | reCAPTCHA en SISE; reCAPTCHA v3 y token en Servicios en Línea; aviso del OAJ contra servicios externos de monitoreo | ROJO | Fuera |

Conclusión: **ninguna de las dos fuentes procede para una herramienta pública que descargue y lea
la publicación de forma automática**. El repositorio se queda local, con el motor de búsqueda y las
pruebas, y sin conectores a esas fuentes.

## 1. Boletín Judicial del Poder Judicial de la Ciudad de México

### Cómo publica

- La página `https://poderjudicialcdmx.gob.mx/consulta-boletin/` ofrece dos rutas:
  - **Boletín completo:** `https://consultabpj.poderjudicialcdmx.gob.mx:2096/consultaboletinpjcdmx`
    lista los últimos días hábiles con un PDF por día. Los PDF viven en
    `/pdf/boletines/pdf_<clave aleatoria>.pdf`, así que la dirección no se puede deducir de la
    fecha; hay que leer la lista. No pide cuenta para consultar (hay "Accesar" y "Registrarse",
    pero la lista y el PDF se abren sin sesión).
  - **Búsqueda específica:** `https://sicor.poderjudicialdf.gob.mx/BusquedaExpediente.php`, por
    fecha, expediente o toca y juzgado o sala. Pide captcha.
- El boletín del lunes 14-12-2026 (No. 213) pesa 42.9 MB y tiene 613 páginas, hecho en InDesign.
- No hay API pública ni datos abiertos del boletín [BRECHA DE DATO: no se encontró en el portal de
  datos abiertos de la CDMX; falta preguntar a la Unidad de Transparencia].

### robots.txt

- `poderjudicialcdmx.gob.mx/robots.txt`: sólo bloquea `/wp-admin/`.
- `consultabpj.poderjudicialcdmx.gob.mx:2096/robots.txt`: `User-agent: *` con `Disallow:` vacío,
  es decir, permite todo.
- `sicor.poderjudicialdf.gob.mx/robots.txt`: no existe (404).

### Términos de uso y avisos

- El portal no publica términos y condiciones de uso. La búsqueda en las páginas del sitio
  ("términos", "condiciones", "uso del portal", "privacidad") no dio ninguna.
- **El PDF está cifrado (AES-256) con permisos que prohíben copiar o extraer texto (`copy:no`),
  imprimir y modificar.** Leer el texto con un programa contraviene esa restricción, aunque las
  bibliotecas comunes la ignoran.
- **Cada página lleva la marca de agua "SOLO CONSULTA".**
- SICOR advierte que la información de ese portal "es de carácter informativo, no es oficial" y no
  vale para ningún proceso.

### Privacidad

- El boletín trae nombres completos de las partes, tipo de juicio (incluidos asuntos familiares,
  sucesiones y pensiones alimenticias) y número de expediente. Hay datos de menores y de familia,
  aunque sea de forma indirecta.
- Aviso de privacidad simplificado de SICOR (Dirección Ejecutiva de Gestión Tecnológica): los
  datos se protegen en el sistema "Sistema Integral para la Consulta de Resoluciones" y se busca
  que sólo las personas autorizadas en un expediente accedan a él; remite a la Ley de Protección de
  Datos Personales en Posesión de Sujetos Obligados de la Ciudad de México
  (`poderjudicialcdmx.gob.mx/unidadtransparencia/wp-content/uploads/AVISO_PRIVACIDAD_SIMPLIFICADO_SICOR.pdf`).
- No se encontró un aviso de privacidad específico del Boletín Judicial
  [BRECHA DE DATO: pedirlo a la Unidad de Transparencia del TSJCDMX, oip@tsjcdmx.gob.mx].

### Por qué queda fuera

Nada en robots.txt lo prohíbe y no hay términos de uso, pero la publicación trae tres señales
expresas en contra de la extracción automática: el permiso `copy:no` del PDF, la marca "SOLO
CONSULTA" y el captcha en la búsqueda por expediente. Una herramienta pública cuya función es
extraer el texto del boletín iría contra las dos primeras. La duda es seria, así que, conforme a la
instrucción de BEG, la fuente se deja fuera del repo público.

Puntos para que BEG los valide como abogado (no se dan por resueltos aquí):

1. Si el permiso `copy:no` de un PDF es una medida tecnológica de protección en el sentido de la
   LFDA (arts. 114 Bis a 114 Octies) cuando el contenido son textos judiciales, que el art. 14,
   fr. VIII LFDA deja fuera de la protección [SUPUESTO: lectura del autor, no verificada en el SJF].
2. Si la publicidad del Boletín Judicial como medio de notificación permite su lectura automatizada
   por la propia parte o su abogado [BRECHA DE DATO: no se revisó el Código de Procedimientos
   Civiles ni la Ley Orgánica del Poder Judicial de la CDMX vigentes].
3. Si conviene pedir al TSJCDMX una versión sin restricciones o un canal de datos para este uso.

## 2. Listas de acuerdos del Poder Judicial de la Federación

### Cómo publica

- **SISE:** `https://www.dgej.cjf.gob.mx/siseinternet/reportes/listaacuerdos.aspx`, consulta por
  circuito, estado, ciudad u órgano y fecha. Formulario ASP.NET con **reCAPTCHA de Google**. Aviso
  en la página: la información "no se debe tomar como oficial".
- La misma página dice que en el Portal de Servicios en Línea
  (`serviciosenlinea.pjf.gob.mx`, módulo "Juzgados de Distrito y Tribunales de Circuito", "Lista
  de acuerdos") se consultan sin captcha. Revisado el código de esa aplicación
  (`/ServiciosJurisdiccionales/`): carga **reCAPTCHA v3** (invisible, detecta robots) y manda un
  token de portador en cada consulta.
- La SCJN publica sus propias listas en PDF en `scjn.gob.mx/sites/default/files/listas/...`; no se
  revisó como fuente porque la tarea pide los órganos del PJF a cargo del OAJ.
- No hay API pública ni datos abiertos de listas de acuerdos [BRECHA DE DATO].

### robots.txt

- `www.dgej.cjf.gob.mx/robots.txt`: no existe (404).
- `www.serviciosenlinea.pjf.gob.mx/robots.txt`: error 500.
- `www.oaj.gob.mx/robots.txt`: sólo bloquea `/transparencia/resources/`.
- `www.cjf.gob.mx`: no respondió.

### Aviso del Órgano de Administración Judicial

En la portada del Portal de Servicios en Línea y en
`https://www.oaj.gob.mx/2026/aviso_sise_260526.pdf` (26-05-2026), el OAJ avisa que **"no reconoce
ni autoriza servicios externos de consulta, monitoreo o acceso a expedientes electrónicos o
sistemas institucionales"**. Reconoce que hay información pública de los asuntos, pero sujeta su
acceso y tratamiento a la normativa de expediente electrónico, seguridad de la información y
protección de datos personales, y advierte de responsabilidades administrativas, civiles o penales
por la extracción o intermediación de información que no sea pública.

### Por qué queda fuera

Las dos rutas de consulta tienen controles contra robots (reCAPTCHA). Saltarlos no es aceptable y
esta herramienta no lo hará. Además, el aviso del OAJ menciona de forma expresa los servicios de
monitoreo. Aunque esta herramienta la correría cada litigante para sus propios asuntos, el riesgo
es alto: ROJO.

## 3. Diseño que sí se construyó

Lo que queda en el repositorio local es la parte que no depende de ninguna fuente:

- Lee la lista de expedientes del usuario de un archivo local (`expedientes.toml`), que nunca se
  publica.
- Busca esos números en un texto o PDF que el propio usuario aporta, con normalización de formatos
  (`0123/2026`, `123/2026/001`, `123-2026-00`).
- **Respeta los permisos del PDF:** si el PDF prohíbe extraer texto, la herramienta se detiene y le
  pide al usuario que lo revise a mano. No usa contraseñas ni rompe cifrados.
- Avisa en consola, por correo (SMTP del usuario) o con un issue en un repositorio **privado** del
  usuario; se niega a abrir issues en un repositorio público.
- Los avisos sólo llevan número de expediente, órgano, fecha y línea. Nunca nombres de las partes.
  No guarda el texto del boletín; el registro para no repetir avisos guarda sólo huellas SHA-256.
- Pruebas con boletines de ejemplo inventados y anonimizados (`tests/fixtures/`).

## 4. Qué haría falta para publicar

- Que BEG decida sobre el Boletín CDMX (punto 1 de la sección 1) o que el TSJCDMX publique el
  boletín sin restricción de copia o en datos abiertos.
- Para el PJF, un canal oficial sin captcha (API o datos abiertos) o autorización expresa del OAJ.
- Con cualquiera de las dos, agregar el conector en `src/boletin_alertas/fuentes/`, sus pruebas y
  la plantilla de GitHub Actions ya incluida.

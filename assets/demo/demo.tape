# Demo de boletin-alertas. Grabar con VHS desde la raíz del repo:
#   vhs assets/demo/demo.tape
# Es una corrida real: la lista de expedientes es de ejemplo (sin datos de partes), la
# búsqueda baja la lista oficial de la SCJN del 08-12-2026 y el issue es el que abrió la
# plantilla de Actions en un repo privado de prueba.

Output assets/demo.gif
Output assets/demo.mp4

Set Shell bash
Set Width 960
Set Height 540
Set FontSize 14
Set FontFamily "Menlo"
Set Padding 18
Set LineHeight 1.15
Set Theme "Dracula"
Set TypingSpeed 28ms
Set Framerate 12
Set PlaybackSpeed 1

Hide
Type "source assets/demo/preparar.sh"
Enter
Sleep 4s
Show

Type "# 1. Tu lista de expedientes, en un archivo local"
Enter
Type "cat expedientes.toml"
Enter
Sleep 2.5s

Type "# 2. Busca en las listas oficiales del Pleno de la SCJN"
Enter
Type "boletin-alertas revisar --fuente scjn --fecha 2026-12-08 --expedientes expedientes.toml"
Enter
Sleep 7s

Type "clear"
Enter
Type "# 3. El aviso que llegó como issue a un repo privado (sin nombres ni alias)"
Enter
Type "gh issue view 1 --repo BEG-lag/boletin-alertas-prueba"
Enter
Sleep 7s

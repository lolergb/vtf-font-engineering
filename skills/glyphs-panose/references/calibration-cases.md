# Casos de contraste observados

Estas imágenes reales complementan el esquema. Son controles de una revisión
concreta, no etiquetas de verdad universal. No memorizar el nombre de la fuente
como sustituto del análisis. La revisión de publicación aquí documentada es del
mismo agente; falta una adjudicación óptica independiente.

Todos los binarios proceden de google/fonts, commit
`3be84ecb1cb6f259e6766badc72d86fcb28f5232`. Se incluyen dibujos SVG y licencias
correspondientes, no los binarios ni las fuentes VTF privadas.

## Remates: observar unión y punta

![Source Serif 4: I H E](examples/source-serif-4.svg)

Source Serif 4, origen wght=400/opsz=20: la revisión corrigió Cove (2) a Square
Cove (4), atendiendo al pie rectangular con cartela. El vector inicial quedó
preservado; esto es una corrección razonada, no una coincidencia garantizada con
PANOSE publicado. Archivo `ofl/sourceserif4/SourceSerif4[opsz,wght].ttf`.

![PT Serif: I H E](examples/pt-serif.svg)

PT Serif Regular: la revisión corrigió Cove (2) a Triangle (10), por el perfil de
cuña. Una suavización local no basta para decidir Cove. Archivo
`ofl/ptserif/PT_Serif-Web-Regular.ttf`.

## Escritura: el bbox puede seguir otra parte de la letra

![Sacramento: H y x, punto superior izquierdo marcado](examples/sacramento.svg)

Sacramento Regular: la H tiene florituras y la x tiene una salida inferior y
extremos superiores a distinta altura. La lectura del asta superior izquierda de
x dio y=559 sobre baseline=0; usar todo su bbox habría dado 674. El punto marcado
identifica la selección, no convierte esta coordenada en receta para otra fuente.
Archivo `ofl/sacramento/Sacramento-Regular.ttf`.

![Marck Script: O y H](examples/marck-script.svg)

Marck Script Regular: la O resuelta contiene tres contornos y cruces. Escoger
simplemente los dos mayores contornos no prueba espesor ni stress. En ese ensayo
Contrast quedó Any hasta delimitar el trazo. Archivo
`ofl/marckscript/MarckScript-Regular.ttf`.

## Monoespaciado con ligaduras de varias celdas

Inconsolata en wght=400/wdth=100: caracteres con avance positivo de 500 unidades;
siete ligaduras discrecionales tienen 1000 o 1500, igual a la suma de las dos o
tres entradas que GSUB sustituye. Se comprobó esa correspondencia concreta.
No basta con que una anchura sea múltiplo: identificar sus entradas y verificar
que no existe otro consumidor que invalide la excepción. Una puntuación normal
de ancho diferente sigue siendo una excepción real, como en el caso ad hoc.

Estos ejemplos y la aclaración de ligaduras se añadieron después de cerrar el
conjunto nuevo del 01/12/2026. Son calibración para usos futuros; no se atribuye
una mejora de exactitud al mismo conjunto del que proceden.

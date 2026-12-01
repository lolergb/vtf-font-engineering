# Manuscritas, decorativas, símbolos y otras escrituras

No reutilizar los campos 2–10 de Latin Text tras cambiar Family Kind.
`panose-schema.json` contiene el orden y las enumeraciones completos, incluidos
0 Any y 1 No Fit. Los siguientes criterios permiten decidir sin PDF ni web.

## Familia 3 — Latin Hand Written

Para escritura autónoma con ductus manual; una cursiva que pertenece a una
familia de texto suele seguir siendo 2. Examina O H E x D a g y ascendentes.

| Posición | Criterio |
|---|---|
| 2 Tool kind | Clasificar el comportamiento visible del instrumento, no afirmar cuál se usó realmente: 2 pluma plana, 3 punta flexible, 4 grabado, 5 punta redonda monolineal, 6 pincel plano, 7 seco/áspero, 8 rotulador/pincel flexible, 9 salpicado gestual. |
| 3 Weight | CapH/WStem(E), tabla de Latin Text. Si no existen astas comparables, no inventar medidas. |
| 4 Spacing | 2 proporcional; 3 monoespaciada, comprobando avances. |
| 5 Aspect ratio | R=altura/ancho de O: R>=2.1 →2; 1.27<R<2.1 →3; .92<R<=1.27 →4; .90<=R<=.92 →5; R<.90 →6. |
| 6 Contrast | min/max del espesor de O; mismos límites numéricos de Latin Text, distinta posición. |
| 7 Topology | Roman/cursive/blackletter, cruzado con disconnected/trailing/connected. Valores 2–4, 5–7 y 8–10 respectivamente. Trailing prolonga salidas; connected diseña enlaces efectivos. |
| 8 Form | Desviación absoluta de vertical: <5° upright; [5°,15°) oblique; >=15° exaggerated. Dentro de cada grupo, envoltura de D: sin sobrepasar asta, giro hasta 90°, hasta 360°, más de 360°. Valores 2–5, 6–9, 10–13. |
| 9 Finials | Terminal natural/cortado/afilado/abultado, cruzado con ascendentes sin bucle/bucle cerrado/abierto. Valores 2–4, 5–7, 8–10, 11–13. |
| 10 X-ascent | baseline a extremo superior izquierdo de x / CapH (no bbox con swash): <=.40 →2; (.40,.50] →3; (.50,.66] →4; (.66,.75] →5; >.75 →6. |

Fuentes: guía métrica, sección 3; enumeraciones del motor Glyphs. Los umbrales
de Form usan desviación de vertical, aunque el texto histórico mezcla convenciones.

**Finials: natural frente a añadido.** `None` describe el final que produce
naturalmente el instrumento; no significa que el contorno termine sin forma.
Una punta redonda de grosor uniforme produce caps redondos naturales: estos
siguen siendo `None`, no `Round`. `Round` requiere un remate abultado añadido
respecto al trazo normal. `Sharp` es un corte abrupto añadido y `Tapered` un
estrechamiento adicional. Decide primero ese tratamiento y después el tipo de
bucle del ascendente. No deducir Finials=Round de Tool Kind=Ball ni del simple
radio del extremo. Si el dibujo no permite distinguir el tratamiento, expresar
la incertidumbre sin inventar un umbral de abultamiento.

## Familia 4 — Latin Decorative

Decide por estructura y tratamiento, no por el mero uso en titulares. Revisa
letras completas, superficie, terminales y cobertura de caracteres.

| Posición | Criterio |
|---|---|
| 2 Class | Usa la categoría específica más sencilla que explique el diseño: derivación de texto; topología, elementos o proporciones no convencionales; iniciales; letras-imagen; astas-imagen; ornamentos; texto en negativo; collage repetitivo; montaje de elementos distintos. Códigos 2–12 en ese orden. |
| 3 Weight | Tabla H/E cuando la estructura sea comparable. En trazos irregulares documentar sección representativa; no medir un adorno como asta principal. |
| 4 Aspect | Si mono real, 9. En otro caso R=O alto/ancho: >=2.6 →2; [2.1,2.6) →3; [1.27,2.1) →4; (.92,1.27) →5; [.90,.92] →6; [.85,.90) →7; <.85 →8. |
| 5 Contrast | 2–9 según min/max; 10/11/12 para contraste inverso bajo/medio/alto; 13 si el trazado está roto. Para inverso, documentar juicio visual de intensidad: no inventar umbrales que la fuente no proporciona. |
| 6 Serif variant | Criterio del campo 2 Latin Text, más 16 Script. No copiar aquí Stroke Variation. |
| 7 Treatment | 2 macizo; 3 sin relleno; 4 patrón común; 5 patrones distintos por letra; 6 relleno figurativo; 7 dibujado/desgastado. |
| 8 Lining | 2 simple; 3 línea interior; 4 contorno; 5 líneas grabadas múltiples; 6 sombra; 7 relieve; 8 fondo separado. |
| 9 Topology | Elegir el rasgo dominante del catálogo: estándar, cuadrada, segmentada, deco, pesos desiguales, brazos/formas dispares, lombarda, capitales en minúsculas, partes implícitas, E/A herradura, cursiva, blackletter, swashes. Códigos 2–15. |
| 10 Range | 2 repertorio extendido; 3 alfanumérico; 4 sin minúsculas; 5 solo versalitas. Inspeccionar glifos, no solo nombres o Unicode. |

Fuentes: guía métrica, sección 4; enumeraciones del motor Glyphs. Los intervalos
Aspect normalizan el solapamiento impreso en .92 a favor de Extended.

**Class: proporciones frente a estructura.** Un travesaño muy alto/bajo, lóbulos
de tamaños desiguales o un talle extremo pueden conservar el esqueleto de la
letra: en ese caso apuntan a `Non-standard Aspect` (5). `Non-standard Topology`
(3) exige una forma de letra no convencional en su conjunto; mover una barra o
cambiar sus proporciones no basta. `Non-standard Elements` (4) conserva la
forma general y altera piezas como remates o ascendentes. Considera `Derivative`
(2) si sigue siendo una derivación cercana de texto. La guía prefiere el código
más bajo que resulte razonable, pero no elegir 3 antes que 5 si no hay evidencia
de cambio de estructura. Documenta el rasgo que distingue las alternativas.

## Familia 5 — Latin Symbol / Pictorial

Para fuentes predominantemente no alfabéticas; que una fuente de texto incluya
símbolos no la convierte en Symbol. Posiciones exactas:

1. Family Kind = 5.
2. Kind: 2 mixto, 3 imágenes, 4 formas abstractas, 5 científico, 6 música,
   7 expert, 8 patrones, 9 bordes, 10 iconos, 11 logotipos, 12 sector específico.
   Inspeccionar el repertorio; mixto si ninguna clase supera aproximadamente 50%.
3. Weight = **1**, requerido, aunque visualmente haya pesos.
4. Spacing: 2 proporcional o 3 mono, por avances reales.
5. Aspect ratio & contrast = **1**, requerido.
6–10. Aspectos de las posiciones históricas **94,119,157,163,211**, en ese orden.
   Para cada glifo: R=altura/ancho negro; (0,.40]→3, (.40,.60]→4,
   (.60,.80]→5, (.80,.93]→6, (.93,1.10]→7, (1.10,1.40]→8, >1.40→9.
   2 significa ausencia/no ancho en esa posición comprobada.

Estas posiciones pertenecen a la codificación histórica de símbolos: **no son
IDs de glifo ni equivalen automáticamente a U+009D/U+00A3/U+00D3**. Sin un mapa
probado a la codificación de exportación, usar 0 para el aspecto correspondiente;
no confundir posición desconocida con glifo ausente. Con mapa, registrar nombres
y códigos exactos. El inventario acepta controles adicionales mediante `--glyphs`.

Fuente: guía métrica, sección 5. El schema corrige una etiqueta duplicada del
recurso de Glyphs: siempre diez bytes, nunca once.

## Fuentes no latinas, híbridas y casos incompletos

El esquema clásico no describe de forma universal árabe, hebreo, índicas o CJK.
«Cualquier tipografía» significa que el flujo acepta su fuente, no que inventa
una taxonomía para una escritura ausente del estándar.

- Con latín representativo, clasificar ese diseño y declarar que describe su
  subconjunto latino. No generalizar a otros sistemas de escritura.
- Sin controles latinos ni categoría adecuada, conservar clasificaciones previas
  documentadas o usar Family=1 (No Fit), seguido de nueve ceros, si la falta de
  encaje está demostrada. Family=0 y ceros expresa incertidumbre, no rechazo.
- No asignar Family=5 a una escritura por no entender sus glifos.
- Con solo mayúsculas/iniciales, considerar familia 4 y Range of Characters; no
  fabricar una x-height. Si se mantiene 2 por su uso/anatomía de texto, explicar
  el campo desconocido. Ausencia de control no equivale por sí sola a No Fit.
- Mezclas extremas, variables que cambian de género, fuentes multicapa o bitmap:
  clasificar el diseño realmente exportado en el origen y anotar qué no representa.
  La captura de contornos no prueba color, filtros ni composición raster.

# Criterio autónomo — familia 2, Latin Text

Síntesis operativa de Haralambous, *Fonts & Encodings*, cap. 11, pp. 424–439
(páginas PDF 442–457). Correcciones y suplementos: `sources.md`.

## Convenciones de medición

- Misma instancia, UPM y escala para todos los términos de un cociente.
- `CapH`: altura vertical sobre la línea media teórica del asta izquierda de H,
  excluyendo remates salientes. No equivale necesariamente al bbox ni a capHeight.
- `WStem(E)`: espesor del asta de E entre brazo superior y central, perpendicular
  al asta. En cursiva corregir una distancia horizontal que no sea perpendicular.
- Medir tinta, no avances. Resolver componentes/corners en copias; conservar
  fracciones y usar curvas nativas. No editar contornos para facilitar la medida.
- `s`: ángulo del asta de H respecto a horizontal; vertical = 90°. No copiar
  `italicAngle`, que tiene otra convención, sin convertir y contrastar el dibujo.
- Al comparar extremos a distintas alturas en oblicuas, compensar slant en la
  muestra de medida. No rotar/desinclinar la fuente de trabajo.
- Las decisiones cambian legítimamente entre pesos: no regularizarlas por nombre.

## 1. Family Kind

0 Any; 1 No Fit; 2 Latin Text; 3 Latin Hand Written; 4 Latin Decorative;
5 Latin Symbol. Este número cambia el significado de los otros nueve.

Usa 2 para texto y titulares con anatomía latina convencional, incluidas cursivas
relacionadas. «Display», «Black» o «Italic» en el nombre no determinan la familia.
Una cursiva de texto no pasa automáticamente a 3. Para otros casos, consultar
`other-families.md`.

## 2. Serif Style — I, E, A, H, N

2 Cove; 3 Obtuse Cove; 4 Square Cove; 5 Obtuse Square Cove; 6 Square; 7 Thin;
8 Oval; 9 Exaggerated; 10 Triangle; 11 Normal Sans; 12 Obtuse Sans;
13 Perpendicular Sans; 14 Flared; 15 Rounded. Además 0/1.

1. Ancho total del pie de I / espesor de su asta: >1.6 orienta a serif; <=1.6
   a sans. Si I tiene barras excepcionales y A/E/H/N son sans, contrasta con H:
   no convertir una sans en slab por su I barrada.
2. Serif: curva con extremo curvo → Cove; cartela con extremo y pie
   rectangulares → Square Cove; sin cartela → Square; cuña hacia punta → Triangle;
   remate abultado/elíptico → Oval. Una serif fina no implica fuente de poco peso.
3. Obtuse en E: ancho superior hasta el remate / extensión máxima del brazo y
   remate (`EWid/EOut`). <=.93 elige 3 frente a 2, o 5 frente a 4.
4. En remate cuadrado, espesor del remate / asta <=.35 orienta a Thin (7).
   El libro usa <.35; este skill adopta la igualdad del manual métrico.
5. Exaggerated: vuelo izquierdo/derecho fuera de [.85,1.2], concavidad inferior
   /asta >.15, o vuelo izquierdo/CapH >.19. Verificar en H si I es excepcional.
   No confundir la cartela superior con concavidad inferior.
6. Sans: apertura del pie → Flared; extremo claramente redondeado → Rounded;
   corte perpendicular a diagonal de A → Perpendicular Sans; E con extremos
   abiertos/cerrados y EWid/EOut<=.97 o >=1.03 → Obtuse Sans; resto Normal Sans.
   En casos próximos, pie/asta >1.05 con altura de flare/CapH <.35 apoya Flared;
   radio de esquina/asta >=.2 apoya Rounded. Evaluar el sistema, no un redondeo
   óptico microscópico ni una sola esquina excepcional.

Una curva en la unión por sí sola no distingue Cove/Square Cove/Triangle.
Contrasta unión y extremo con `optical-review.md` y su atlas esquemático.

Se necesita juicio anatómico: el libro no da un algoritmo completo para todos
los remates. Justifica qué unión y terminal se observaron. Fuera de las categorías
→ 1; sin evidencia → 0. No asignar la serif de una fuente conocida por parecido.

## 3. Weight — H, E

r=CapH/WStem(E), redondeado a dos decimales para esta tabla.

| r | Valor / nombre |
|---|---|
| >=35 | 2 Very Light |
| [18,35) | 3 Light |
| [10,18) | 4 Thin |
| [7.5,10) | 5 Book |
| [5.5,7.5) | 6 Medium |
| [4.5,5.5) | 7 Demi |
| [3.5,4.5) | 8 Bold |
| [2.5,3.5) | 9 Heavy |
| [2,2.5) | 10 Black |
| (0,2) | 11 Extra Black |

Light/Thin tienen este orden histórico. No sustituir por usWeightClass,
nombre de estilo, porcentaje de negro ni coordenada wght.

## 4. Proportion — E, H, O, S, J, M y avances

P=(EWid+SWid)/(OWid+HWid); JMRat=JWid/MWid; R=OTall/OWid.

E: del borde teórico del asta al extremo superior del brazo, sin vuelo de serif
izquierda. H: bordes exteriores teóricos de ambas astas a la altura inferior
del travesaño. M: tinta a media altura. S: extensión lateral de los lóbulos,
compensando slant. O: ancho exterior compensado y altura vertical exterior.
J: del borde teórico derecho del asta a la extensión izquierda del gancho,
incluido el remate izquierdo. No usar avances ni bbox con serifas como sustitutos.

| Fuente proporcional | Valor |
|---|---:|
| R<.90 | 7 Very Extended |
| .90<=R<=.92 | 5 Extended |
| .92<R<=1.27 y P<.70 | 2 Old Style |
| .92<R<=1.27 y .70<=P<.83 | 3 Modern |
| .92<R<=1.27 y .83<=P<.90 | 4 Even Width |
| 1.27<R<2.10 | 6 Condensed |
| R>=2.10 | 8 Very Condensed |

**Monospaced=9** solo después de comprobar avances de letras, cifras,
puntuación y espacio exportados. Separar marcas de avance cero y excepciones
documentadas (p. ej. múltiplos de celda CJK); no bastan i/W ni cifras tabulares.
Usar tolerancia pequeña explícita, p. ej. .01 unidades, para ruido de interpolación.

El libro propone JMRat>=.78 para mono y reconoce falsos positivos. Aquí es solo
una alerta anatómica: prevalecen los avances para no emitir un metadato falso.
El libro deja un hueco en R=.90 y solapa R=2.10; arriba hay límites continuos.
Si P>=.90 en la región normal y no es mono, revisar medidas; si sigue sin encajar,
1 No Fit. No inventar otro subtipo ni usar Modern como sinónimo de «contemporánea».

## 5. Contrast — O

k=espesor_minimo/espesor_maximo. Medir perpendicular al trazo. Para stress diagonal
no bastan los extremos x/y. En formas no elípticas, el rayo central puede no ser
perpendicular: comprobar la normal local.

| k | Valor |
|---|---:|
| (.80,1] | 2 None |
| (.65,.80] | 3 Very Low |
| (.48,.65] | 4 Low |
| (.30,.48] | 5 Medium Low |
| (.20,.30] | 6 Medium |
| (.15,.20] | 7 Medium High |
| (.08,.15] | 8 High |
| (0,.08] | 9 Very High |

None admite compensación óptica leve. Guarda aparte la orientación del contraste.
Una O rota/stencil puede requerir familia 4 o 1 No Fit; no medir un hueco como
«espesor cero».

## 6. Stroke Variation — O, o, H

Si Contrast=2, usar 2 No Variation. En otro caso:

- OutRad: centro al extremo exterior derecho de O.
- OutMid: distancia horizontal del centro a la intersección del contorno exterior
  con la recta centro–esquina superior derecha de su bbox.
- InRad e InMid: repetir en la contraforma con **su propia esquina y recta**.
- V=(OutMid/OutRad)/(InMid/InRad). No invertir al extraer texto del PDF.
- thetaO/thetao: dirección centro–tramo más fino de las redondas; orientaciones
  módulo 180°. Compensar inclinación al medir curvas. Stress no es italicAngle.

Rapidez: V>=.96 gradual; .85<V<.96 rapid; V<=.85 instant. En .96 se sigue el
manual métrico; el libro lo incluye en rapid. Documentar casos limítrofes.

Dirección: vertical si ambos ejes están a unos 8° de la vertical (o del asta
para oblicuas); transitional si O es vertical y o se desvía; horizontal si ambos
están a unos 8° de horizontal; resto diagonal. El intervalo impreso 172–196°
es inconsistente con ±8°: usar distancia angular módulo 180 y registrar la
normalización. En el límite o con stress inestable, inspeccionar más muestras.

| Combinación | Valor |
|---|---:|
| gradual diagonal | 3 |
| gradual transitional | 4 |
| gradual vertical | 5 |
| gradual horizontal | 6 |
| rapid vertical | 7 |
| rapid horizontal | 8 |
| instant vertical | 9 |
| instant horizontal | 10 |

No hay rapid/instant diagonal/transitional: usar 1 si medidas fiables prueban
ese caso, no remapearlo a vertical.

## 7. Arm Style — A y C

En la diagonal izquierda de A proyecta bordes teóricos a baseline/capline.
Mide espesor perpendicular superior a, inferior b, y desviación horizontal c
a media altura del borde real frente a la recta de sus extremos. Straight si
a/b>=.6 y c/CapH<.02; de lo contrario non-straight. Excluir serifas y overshoot.

En C: para sans, ángulo del corte con horizontal <=7° → horizontal;
83°<ángulo<=112° → vertical; resto wedge. Normalizar ángulo de línea, no un vector
orientado por orden del contorno. Para serif, contar esquinas **anatómicas**, no
nodos Bézier, del terminal superior Nh e inferior Nb: Nb/Nh<.75 → single serif;
resto double serif. Comparar ambos terminales y no una irregularidad local.

Straight: 2 horizontal, 3 wedge, 4 vertical, 5 single serif, 6 double serif.
Sumar 5 para non-straight (7–11). Un control sustituto debe ser homólogo y quedar
identificado. Si no existen controles, no inventar su anatomía.

## 8. Letterform — O y H

q=OutMid/OutRad. z=altura del extremo derecho de O desde su base/altura exterior.
s=ángulo del asta de H con baseline. Evaluar off-center en la muestra compensada
por slant: una oblicua regular no es por eso off-center.

Normal si 85°<=s<=95°; oblique fuera. Primero, z<.44 o z>.56 → off-center.
Si no, usar:

| q / forma | Normal | Oblique |
|---|---:|---:|
| q<.74 Contact | 2 | 9 |
| .74<=q<.77 Weighted | 3 | 10 |
| .77<=q<.80 Boxed | 4 | 11 |
| .80<=q<.83 Flattened | 5 | 12 |
| .83<=q<.95 Rounded | 6 | 13 |
| off-center, prioridad anterior | 7 | 14 |
| q>=.95 Square | 8 | 15 |

Contact se aproxima a una elipse; las clases siguientes aumentan la plenitud de
las esquinas hasta una caja. Rounded aquí describe O, no terminales del campo 2.
Si hay un plateau con múltiples extremos, usar el centro del tramo y documentarlo.

## 9. Midline — E, A, H

Mide centros de travesaños: e=MidE/CapH, a=MidA/CapH, delta=e-a. Delta<.08 →
constant. Si no: e<.45 low; .45<=e<=.58 standard; e>.58 high. La diferencia es
**con signo**, no absoluta; inspeccionar anomalías sin cambiar la fórmula.

Ápice A: más de cuatro esquinas anatómicas en la región del ápice → serifed.
No contar todos los vértices del glifo, las bases, el travesaño ni off-curves. Si no,
ancho del corte del ápice/WStem(E)>=.6 → trimmed; menor → pointed. No usar
número de nodos. Para A no triangular, mirar ápice central de M como control;
si redondo, trimmed. Sin homología suficiente, 0/1 según evidencia.

| Midline | Trimmed | Pointed | Serifed |
|---|---:|---:|---:|
| standard | 2 | 3 | 4 |
| high | 5 | 6 | 7 |
| constant | 8 | 9 | 10 |
| low | 11 | 12 | 13 |

## 10. X-height y ducking — x, H, A, Å

r=altura real de x/CapH: <=.50 small; .50<r<=.66 standard; >.66 large.
Compara cuerpo de A sin acento con el cuerpo en Å, **sin el anillo**. Si Å lo
acorta hasta <=.93, ducking. Con anillo fusionado, usar extremo inferior interior
como límite del cuerpo. El manual métrico normaliza contra CapH; el libro contra
A: registrar ambos si el overshoot altera la clase y preferir CapH para
interoperabilidad. Mover el acento no es reducir la mayúscula.

Constant: 2 small, 3 standard, 4 large. Ducking: 5 small, 6 standard, 7 large.
Si Å falta, inspeccionar varias mayúsculas acentuadas equivalentes y declarar la
sustitución. Sin minúsculas o evidencia de diacríticos, no deducir constant por
desconocimiento: 0/1 justificado, o revisar Family Kind para iniciales decorativas.

## JSON para el calculador

Introducir solo medidas observadas de la **misma muestra**. Claves opcionales:
`cap_height`, `e_stem`, `o_ratio` (OTall/OWid), `width_ratio` ((E+S)/(O+H)),
`monospaced` (booleano verificado), `o_thin`, `o_thick`, `out_curve_ratio`,
`off_center_ratio`, `slant_from_baseline`, `speed`, `stress` (diagonal,
transitional, vertical, horizontal), `mid_e`, `mid_a`, `apex` (trimmed,
pointed, serifed), `x_height`, `ducking` (booleano observado).

El resultado computado no certifica que los puntos anatómicos se eligieran bien.
Los datos ausentes o `null` quedan pendientes. `monospaced:true`, si ya está
verificado sobre los avances, permite calcular Proportion=9 aunque falten O/S.
En Midline se conserva la igualdad decimal del umbral .08 para evitar que un
error de coma flotante la convierta en Constant.

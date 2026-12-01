# Revisión anatómica y casos de contraste

Este procedimiento complementa las tablas; el agente sigue tomando las decisiones.
No hay reconocimiento de género ni extracción automática de todos los puntos.

## Antes de los diez campos

1. Fija propietario, muestra y diseño efectivo. Oculta PANOSE publicado mientras
   formas la primera decisión. Consérvala antes de comparar; los metadatos de
   terceros son evidencia de uso, no una respuesta correcta garantizada.
2. Observa palabras, controles y repertorio. Una cursiva de texto conserva
   normalmente familia 2; una escritura autónoma puede ser 3. No asignes 5 solo
   por una tabla MATH, cantidad de símbolos o etiqueta comercial. Si hay un
   alfabeto latino normal representativo, considera clasificarlo como 2 y declara
   ese alcance. Si el diseño es no alfabético, considera 5. Si persiste una mezcla
   sin prioridad justificable, explica la incertidumbre de Family Kind antes de
   poblar nueve campos de un esquema dudoso.
3. Separa observación, medida y etiqueta. Guarda también la alternativa razonable
   descartada y el rasgo visible que la descarta. Evita alta confianza basada
   solamente en una cifra muy precisa.

## Tres serifas que se confunden

El [atlas esquemático](optical-atlas.svg) es un dibujo didáctico original, no
una copia del libro ni de una fuente. No sirve como plantilla de medidas.

- **Cove (2):** transición cóncava y extremo curvo. Comprueba el extremo, además
  de la cartela. Ver una curva en la unión al asta no basta para decidir 2.
- **Square Cove (4):** conserva un pie de terminación rectangular y espesor
  apreciable; una curva enlaza ese pie con el asta. La curva no elimina su
  estructura cuadrada. Comprueba también las variantes obtusas 3/5 en E.
- **Triangle (10):** la cara superior del pie forma una cuña que se estrecha hacia
  la punta. Una pequeña suavización curva de la unión no lo convierte en Cove.

Mira I/H y E, ampliando tanto la unión como el extremo; verifica A/N para
consistencia. Una I barrada en una sans es un control excepcional. Si distintas
letras usan sistemas incompatibles, registra la mezcla y no fuerza una regla
basada en el único glifo favorable. Usa el árbol y límites de latin-text.md para
las demás categorías. Estos tres perfiles son ejemplos claros, no una nueva
partición numérica universal de serifas.

## Elegir puntos antes de calcular

- **H:** extremos del eje teórico del asta izquierda, sin adornos ni remates.
  CapH es la diferencia vertical, incluso en cursiva. No es longitud del asta,
  bbox de H ni capHeight declarado sin verificar.
- **E:** sección del asta entre brazos superior y central, sin tocar cartela.
  Guarda los dos bordes y dirección local del asta. Usa el espesor perpendicular.
  Si E no ofrece ese tramo, busca un homólogo justificado; no lo sustituye
  automáticamente un nombre de estilo ni una sección de otro glifo.
- **x:** baseline hasta extremo superior del asta superior izquierda; excluye
  salida inferior, swash, overshoot no representativo y adorno superior. En
  manuscritas esto determina X-ascent; en texto elige anatomía representativa
  equivalente y declara cualquier diferencia frente a la altura de caja.
- **O:** verifica primero contorno exterior/contraforma, perforaciones y cortes.
  Una forma abierta, inline, sombreada o con islas no admite automáticamente el
  estimador de dos contornos. No conviertas una ranura en espesor cero.
- **Å:** compara cuerpo con A, quitando mentalmente el anillo y revisando la
  composición. La falta de diacríticos no demuestra Constant. No compenses la
  incertidumbre copiando la x-height del master.
- **Avances:** comprobar todo el repertorio exportado, separando las marcas de
  ancho cero; una puntuación distinta invalida mono salvo excepción de celda
  documentada. Igualar H/O/i/W no es suficiente.

`scripts/anatomy.py --landmarks puntos.json` calcula medidas a partir de puntos
**seleccionados y mostrados por el agente**, sin buscar esos puntos en la fuente:

```json
{"sample":"instance:0", "cap_h":{"lower":[80,0],"upper":[80,700]},
 "e_stem":{"left":[80,500],"right":[160,500],
 "axis_from":[120,300],"axis_to":[120,650]},
 "x":{"baseline":0,"upper_left":[90,500]}}
```

No introducir esta muestra ilustrativa en un plan real. Las coordenadas, UPM y
muestra deben coincidir con la evidencia nativa. El helper no valida su anatomía.

## Sensibilidad y abstención

Repite el cálculo con mayor precisión y, por separado, con **todas las selecciones
anatómicas plausibles** cuando haya un tramo o extremo dudoso. No inventes un
margen porcentual universal. Conserva los dos juegos de puntos y sus imágenes.
Si cruzan un límite, revisa; si no puedes resolverlo, 0 Any, confianza baja y
explicación de las alternativas. Si una selección deja de ser plausible por
observación, registra por qué; no la elimines porque disguste su resultado.

`scripts/anatomy.py --alternatives alternativas.json` recibe una lista de objetos
como los de `panose_rules.suggest`. Devuelve las propuestas, posiciones inestables
y 0 para desacuerdo; `null` sigue indicando ausencia de medida. Solo calcula
Latin Text, no Family Kind ni serifas. Coincidencia entre alternativas no demuestra
confianza alta ni corrección: todos los puntos podrían estar mal seleccionados.

## Controles manuscritos y de símbolos

- Finials: separar cap natural del instrumento y remate añadido; un final redondo
  monolineal puede ser None. Verifica los ascendentes para el segundo componente.
- Topology: prueba palabras repetidas (p. ej. `nun`, `minimum`) con shaping y
  variantes relevantes. Solape de cajas no demuestra unión de tinta. Documenta
  conexiones reales y salidas sin conexión. Si no puedes comprobar shaping,
  rebaja la confianza y conserva ese límite en el informe.
- Form: examina el giro de D y la inclinación del asta H por separado. Un D
  ornamental no permite ignorar la anatomía del resto de mayúsculas.
- Symbol: 3 y 5 valen 1 por norma, no por inspección del peso/contraste. Los cinco
  códigos históricos necesitan mapa demostrado. Ni Unicode, índice de glifo,
  ni cinco iconos elegidos a gusto prueban ese mapa; sin él, Any en esos campos.

## QA y afirmaciones permitidas

Casos transformados prueban invariancias o decisiones locales declaradas; no son
verdad óptica independiente de diez parámetros por archivo. Para probar mejora
fuera de esos casos, fija la versión, reserva familias nuevas y preserva primera
pasada antes de abrir metadatos. Informa por separado: regresiones mecánicas,
correcciones visuales justificadas, campos desconocidos, desacuerdos publicados.
No denomines «accuracy», «100%» ni «ciego independiente» una revisión del mismo
agente que ha preparado los casos y conoce sus expectativas.

Casos reales revisados y sus límites: [ejemplos de calibración](calibration-cases.md).

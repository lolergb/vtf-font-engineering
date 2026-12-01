# Informe HTML obligatorio

Al terminar la configuración o propuesta, genera un informe autocontenido con
`scripts/report_html.py`. Usa Python 3 estándar: no requiere PDF, red, Glyphs
abierto, fontTools, fuentes instaladas ni imágenes externas para generarlo o leerlo.
La captura previa de los contornos sí requiere Glyphs CLI. El informe no clasifica:
presenta las decisiones del agente y conserva su evidencia.

## Preparar las diez decisiones

Además de los campos del [plan](execution.md), cada decisión incorpora:

| Campo | Contenido |
|---|---|
| `explanation` | Una frase concreta: qué se observó/midió y por qué lleva al valor elegido. No basta repetir la etiqueta. |
| `rule` | Regla y umbral aplicado, o definición óptica de la referencia. |
| `visuals` | Lista de imágenes; cada una fija `sample`, `glyphs` y `caption`. |
| `visual_gap` | Motivo de evidencia visual insuficiente, cuando falta. Obligatorio si `visuals` está vacío o solo contiene glifos sin dibujo. |

Ejemplo **ilustrativo** de Weight, no medidas reutilizables para otra fuente:

```json
{
  "position": 3,
  "value": 6,
  "basis": "measured",
  "evidence": {"cap_height":700,"E_stem":100,"ratio":7},
  "explanation": "La altura de mayúsculas es siete veces el asta de E: corresponde a Medium.",
  "rule": "Weight, Latin Text: 5.5 ≤ altura/asta < 7.5 → Medium (6).",
  "visuals": [{
    "sample":"instance:0",
    "glyphs":["H","E"],
    "caption":"Comparar altura de H con el grosor del asta de E. Las cotas rojas muestran las mediciones registradas.",
    "lines":[
      {"glyph":"H","from":[50,0],"to":[50,700],"label":"altura 700 u"},
      {"glyph":"E","from":[50,500],"to":[150,500],"label":"asta 100 u"}
    ]
  }]
}
```

Las cotas `lines` son opcionales, en unidades originales y coordenadas Y hacia
arriba. Solo dibujarlas cuando existan puntos medidos reales. El generador no
deduce ni confirma las cotas. `show_advances:true` dibuja marcas de avance y
anota sus valores; resulta útil para Spacing/Proportion. Las imágenes conservan
proporciones y comparten escala y línea base **dentro de cada imagen**.

Cada `visuals` admite 1–12 nombres concretos presentes en la inspección. Añadir
varias imágenes si hacen falta más controles; no usar rangos ni nombres de
pruebas externas. Los SVG se reconstruyen exclusivamente desde `elements`:
el helper no abre `proof`, `proof_png` ni `svg_d`, ni carga HTML del plan.

Escoge controles adecuados a la decisión, sin convertir esta orientación en
un resultado automático:

- Latin Text: H/E/I para serifas y peso; O y avances para proporción; O/o para
  contraste y variación; A/C para Arm Style; O y asta vertical para Letterform;
  E/A para Midline; H/x/A/Å para X-height y ducking.
- Manuscritas: herramienta en trazos/terminales; mayúsculas y minúsculas para
  topología; uniones reales para Form; finales y bucles para Finials; línea
  base, ascendentes y descendentes para X-ascent. Un conjunto de glifos aislados
  no demuestra por sí solo el comportamiento de todas las uniones.
- Decorativas: controles que exhiban la modificación estructural, relleno,
  serifas o rango de caracteres. No inferir cobertura del repertorio a partir
  de una sola imagen; mantener el inventario como evidencia complementaria.
- Símbolos: repertorio representativo para Kind, avances reales para Spacing.
  Para posiciones históricas 94/119/157/163/211 mostrar el glifo resuelto mediante
  el mapa documentado; no sustituir bytes por Unicode. Los campos normativos 1
  deben explicarlo: una imagen contextual no es una medición de ese rasgo.

Con Any/No Fit explicar el límite. Si no se conoce el mapa histórico, una muestra
del repertorio solo sirve de contexto: usar `visual_gap` y conservar 0. No generar
una forma ficticia para satisfacer la columna de imagen.

## Generar después de verificar

```sh
python3 /ruta/al/skill/scripts/report_html.py \
  --plan /ruta/trabajo/plan.json \
  --inventory /ruta/trabajo/evidence.json \
  --receipt /ruta/trabajo/receipt.json \
  --verified /ruta/trabajo/reopened.json \
  --out /ruta/trabajo/informe-panose.html
```

`--verified` es una nueva inspección CLI de la copia guardada. El generador coteja
hash del original, candidato, datos protegidos y valores persistidos. Recibo y
relectura se proporcionan juntos. Para una propuesta, omitir ambos: el encabezado
lo indica sin afirmar que se guardó. No modifica ni exporta la fuente.

Se puede repetir `--inventory` con capturas del mismo origen/hash y muestras
distintas. Capturar todos los glifos de una muestra en una única inspección.
Para un destino estático `instance:N`, las imágenes deben ser de esa instancia.
Para una variable, deben corresponder al `sample` de su origen documentado;
aparecen las coordenadas `default_axes`. Si se modifica `font`, identificar
también las variables que heredan y mostrar sus orígenes en cada campo, o
declarar la falta de prueba. Preferir destinos por instancia cuando difieren.

El informe muestra nombres de campos y etiquetas según Family Kind, no aplica
las etiquetas de Latin Text a manuscritas, decorativas o símbolos. Un valor
obligatorio 1 no implica un fallo. El estado configurado acredita persistencia,
no corrección óptica universal ni comprobación de binarios.

El destino debe ser un `.html` nuevo, fuera de originales y candidatos; nunca
se sobrescribe un informe previo. Abrirlo, revisar las diez decisiones por
destino y comprobar que la imagen permite ver el rasgo descrito. El HTML se
puede compartir solo, sin sus JSON ni fuentes. Contiene nombres/rutas y hashes
de procedencia: revisar esos datos antes de publicarlo fuera del alcance pedido.

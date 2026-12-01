---
name: glyphs-panose
description: Medir, decidir, configurar y verificar los diez valores PANOSE de una tipografía .glyphs o .glyphspackage mediante glyphs-cli, con informe HTML visual. Usar al pedir clasificación PANOSE o completar ese parámetro en Glyphs, incluidos estilos estáticos, variables, manuscritas, decorativas y símbolos.
---

# PANOSE en Glyphs mediante CLI

Configura PANOSE con decisiones justificadas por el dibujo de la fuente indicada.
Este skill contiene sus criterios, tablas y herramientas: **no necesita el PDF
original, internet ni otro skill para clasificar o aplicar**. Requiere macOS,
`glyphs-cli` (ejecutable `glyphs`) y el motor de Glyphs instalado. La ejecución
nativa está comprobada con CLI 0.7.0 y Glyphs 4.1.1; no confundir CLI con el
ejecutable gráfico de la app.

La tarea la realiza el agente: inspecciona el dibujo, obtiene medidas, decide
los valores con las referencias y aplica un plan. Los helpers automatizan la
captura, cálculos, validación y escritura; **no son un clasificador óptico ciego**.
No inventes medidas para conseguir diez números distintos de cero.

La [memoria privada](references/private-memory.md) permite mejorar con casos y
correcciones verificadas. Vive fuera del skill y del ZIP. No entrena el modelo ni
reescribe automáticamente reglas. La memoria es opcional; sin ella se conserva
todo el criterio necesario para trabajar.

## Alcance e identidad

- Resuelve la fuente indicada a una ruta absoluta exacta. Un nombre de familia
  ambiguo necesita desambiguación; no elegir entre revisiones por fecha o índice.
- CLI lee disco; no modifica el documento vivo de la app. Si el usuario se
  refiere a la fuente abierta, identifica su ruta y cambios sin guardar mediante
  las capacidades de lectura disponibles. No reemplaces una fuente viva sucia
  por su archivo. Si hace falta, pide guardar o una copia persistida autorizada.
  No guardes ni cierres documentos para facilitar el procedimiento.
- La petición de configurar PANOSE autoriza ese cambio. No exige una segunda
  aprobación de cada valor. Una petición de auditar o proponer no autoriza aplicar.
- Modifica solo `panose` y su alias `openTypeOS2Panose`, en los propietarios
  acordados. No corrijas dibujo, ancho, kerning, nombres, métricas ni otras tablas.
- Respeta las instrucciones del proyecto y los templates protegidos. Usar CLI
  no concede permiso para sobrescribir un original o descartar cambios humanos.

## 1. Inspección y criterio

Aplica la [revisión anatómica](references/optical-review.md) y su atlas: selecciona
puntos, contrasta alternativas y registra incertidumbre antes de etiquetar.

Lee [clasificación Latin Text](references/latin-text.md) para familia 2; para
familias 3–5 o fuentes sin latín lee [otras categorías](references/other-families.md).
Las tablas completas por posición están en
[panose-schema.json](references/panose-schema.json). Las erratas y el alcance
histórico están documentados en [procedencia](references/sources.md).

Consulta `glyphs --version` y `glyphs run --help`. Selecciona la app instalada
mediante una ruta explícita; no instales ni actualices herramientas por rutina.
Ejemplos: sustituir rutas por las verificadas, usar argumentos de subprocess en
forma de lista si automatizas desde Python.

```sh
glyphs run --plugins '' --app '/Applications/Glyphs 4.app' \
  /ruta/al/skill/scripts/glyphs_panose.py -i /ruta/Familia.glyphs -- \
  inspect --source /ruta/Familia.glyphs --out /ruta/trabajo/inventory.json
```

El inventario incluye masters, instancias, parámetros previos y hash de fuente.
Usa sus IDs de master y claves `instance:N`, cuya posición queda vinculada al
hash y descriptor completo. No son índices de fuentes abiertas.

Captura cada diseño necesario con `--sample master:ID` o `--sample instance:N`;
se pueden repetir. Las instancias estáticas se interpolan con el motor nativo.

Si hay memoria configurada, consulta `scripts/memory.py status` y recupera
precedentes por Family Kind, posición y anatomía según su contrato. Úsalos como
evidencia adicional después de inspeccionar la muestra actual. Solo se recuperan
campos verificados: una coincidencia contextual no autoriza copiar el vector.
Registra las referencias consultadas y su pertinencia en la decisión. Si la
memoria falla o presenta un conflicto, conserva esa advertencia y usa las tablas
y el dibujo actual; no conviertas observaciones provisionales en referencias.

```sh
glyphs run --plugins '' --app '/Applications/Glyphs 4.app' \
  /ruta/al/skill/scripts/glyphs_panose.py -i /ruta/Familia.glyphs -- \
  inspect --source /ruta/Familia.glyphs --out /ruta/trabajo/evidence.json \
  --sample 'master:ID_REAL' --sample instance:0 --proofs /ruta/trabajo/proofs
```

`--glyphs` permite controles reales adicionales o nombres distintos. Por defecto:
H E I O o S J M A Aring C V x D a g b d h n space. Los SVG y PNG proceden de
`completeBezierPath` sobre copias; el JSON conserva curvas y avances. Inspecciona
las imágenes. Mide sobre vectores; no uses píxeles de una captura como unidades
de fuente. Si hacen falta filtros/plugins para representar el diseño exportado,
selecciónalos explícitamente: una prueba sin ellos no certifica el resultado.

Registra para cada campo: valor, nombre, glifos, muestra, medidas o observación,
regla aplicada y confianza. Resuelve la anatomía antes de medir. Los off-curves
no son esquinas; los sidebearings no son anchura de tinta. Repite medidas cercanas
a un umbral con más precisión antes de decidir.

Prepara también el informe obligatorio: cada decisión tendrá `explanation`,
`rule` y `visuals` con muestra, glifos concretos y un pie que diga qué mirar.
Lee [informe visual HTML](references/html-report.md). El dibujo mostrado debe
ser el que sustenta ese campo; no reutilices una lámina genérica para los diez.

Los cálculos numéricos disponibles se pueden ejecutar sin Glyphs:

```sh
python3 /ruta/al/skill/scripts/panose_rules.py --measurements medidas.json
python3 /ruta/al/skill/scripts/panose_rules.py --validate 2 11 5 4 3 5 4 2 3 4
python3 /ruta/al/skill/scripts/panose_rules.py --schema 3
```

`--measurements` recibe nombres de medidas descritos en `latin-text.md`; devuelve
`null` para lo que falta. Decide serifas y anatomía visualmente; no conviertas
`null` en una categoría imaginada. Usa **0 Any** si no hay evidencia suficiente;
**1 No Fit** si observaste el rasgo y ninguna categoría se ajusta. Para símbolos
hay posiciones obligatoriamente 1. Ninguna de estas opciones es un fallo por sí sola.

El calculador `--measurements` presupone Latin Text y devuelve Family Kind=2;
ese valor no demuestra que haya reconocido el género. Decide primero el género
observando el repertorio, y usa las otras tablas si corresponde. Tampoco una O
«Rounded» implica terminales Rounded, ni los muchos nodos de una A curva hacen
que su ápice sea serifado.

## 2. Cobertura de estilos y variable

- Por defecto, cubrir los estilos activos del alcance pedido; no alterar los
  inactivos sin necesidad. Cambios globales de fuente afectan herencia: enumerar
  todos los consumidores antes de elegir ese ámbito.
  Las variables activas que hereden un cambio global también necesitan evidencia
  de su origen en `plan.variable_defaults`; no basta con justificar una estática.
- Los masters son muestras de diseño, no destinos normales de `panose`.
  Preferir parámetros por instancia cuando peso, proporción, contraste o cursiva
  difieran. No copiar un vector Regular a todos los pesos por compartir familia.
- En una variable solo existe un PANOSE por binario. Clasifica el **diseño del
  origen real** de esa exportación: `Variable Font Origin`, selección de masters,
  ejes y parámetros de esa instancia. No asumir primer master o Regular.
  Comprueba las coordenadas `fvar.defaultValue` al verificar el binario.
- Una instancia variable no se mide con `--sample instance:N`. Captura el master
  origen comprobado o una instancia estática auxiliar de iguales coordenadas
  en una copia de trabajo. Si el origen no puede determinarse, conserva el
  PANOSE variable previo y deja esa parte pendiente; no adivines.
- Inventaría parámetros previos, aliases y overrides. No cambies un valor válido
  por cero solo porque no has medido aún. Si no puedes revisar un propietario,
  déjalo fuera del plan e informa de la cobertura pendiente. El helper rechaza
  PANOSE en masters hasta resolver su precedencia explícitamente.

## 3. Plan y aplicación

Sigue el contrato de [ejecución y plan](references/execution.md). El plan JSON
vincula ruta, SHA-256, familia, propietario completo antes de editar y diez
decisiones justificadas. Valídalo antes de cualquier escritura.

El helper genera una **copia nueva** del mismo formato, nunca sobrescribe. Esta
es la salida normal cuando no se ha pedido guardar sobre el original.

```sh
glyphs run --plugins '' --app '/Applications/Glyphs 4.app' \
  /ruta/al/skill/scripts/glyphs_panose.py -i /ruta/Familia.glyphs -- \
  apply --source /ruta/Familia.glyphs --plan /ruta/trabajo/plan.json \
  --output /ruta/Familia-PANOSE.glyphs --receipt /ruta/trabajo/receipt.json
```

Si se autorizó guardar sobre el original, termina primero la copia y su
verificación. Integra solo con copia de seguridad, hash de origen intacto y
comprobación fresca de que no vas a sobrescribir un documento vivo o cambios
posteriores. Si el documento está abierto, no reemplaces el archivo a espaldas
de Glyphs: conserva la copia y solicita una transición de guardado/reapertura
concreta. No cambiar a escritura MCP sin indicarlo ni perder la ruta CLI pedida.

## 4. Verificación y entrega

1. Relee la copia en **otro proceso CLI** con `inspect`. Coteja propietarios,
   diez valores y `protected_sha256` con el recibo. Es obligatorio también para
   `.glyphspackage`. Comprueba que el original conserva su hash.
2. Si el alcance incluye exportar, exporta a un directorio temporal con
   `glyphs export` y verifica `OS/2.panose` con `scripts/check_export.py` y un
   mapa explícito de binario a vector esperado. Verifica todas las salidas
   afectadas: una exportación Regular no prueba Bold ni la variable.
3. Distingue «configurado y persistido en la fuente» de «verificado en binarios».
   No exportes ni publiques fuentes ajenas al alcance solo para completar un check.
4. Genera **siempre un HTML autocontenido** al terminar, con diez filas por
   destino: **valor y nombre → decisión y criterio → imagen de los glifos**.
   Ejecuta `scripts/report_html.py` según [su contrato](references/html-report.md),
   pasando plan, inspección original, recibo y relectura independiente. Sus SVG
   integrados proceden de los contornos reales; no necesitan la fuente instalada.
   En auditorías/propuestas omite recibo y relectura: quedará «sin aplicar».
   Si falta evidencia, muestra el motivo explícito; no inventes una imagen.
   Abre y revisa el HTML, especialmente origen variable, muestra, cortes y campos
   0/1. La tarea no está entregada hasta incluir el enlace al HTML.
5. Devuelve ruta de la copia/configuración, **HTML**, vector por estilo, criterio breve,
   campos 0/1 y límites pendientes. Guarda el plan y recibo para trazabilidad.
   No llames «clasificación completa» a la mera presencia de diez bytes.
6. El CLI del informe registra el plan y sus pruebas como **observación sin
   verificar** cuando la memoria privada está configurada. Informa del estado del
   registro; un error no invalida el HTML ni exige repetir la edición de fuente.
   Para QA ad hoc usa memoria `test` con `--synthetic`, o `--no-memory`. Nunca
   guardes fixtures sintéticos en la memoria de producción.
7. Cuando llegue una corrección real, conserva posiciones, motivo, prueba y
   procedencia del revisor con `propose` y `accept`, según
   [memoria privada](references/private-memory.md). No inventes atestaciones ni
   te registres como humano/revisor independiente de tus decisiones. Una
   repetición, un test o los valores publicados no equivalen a revisión óptica.
   Revoca errores demostrados; las contradicciones quedan excluidas de consultas.

Para compartir una versión usa `scripts/package_skill.py` y su allowlist
`distribution.json`; nunca comprimas recursivamente el directorio de trabajo.

# Contrato de ejecución

## Dependencias y ruta

El ejecutable del paquete glyphs-cli se llama `glyphs`. Consultar `command -v
glyphs`; si falta en PATH, comprobar la instalación conocida o pedir su ruta.
No llamar al ejecutable GUI de Glyphs. No instalar una segunda copia por defecto.
`glyphs run SCRIPT -i SOURCE -- argumentos` carga el archivo de disco en un
proceso headless independiente. `--app` fija el motor; `--plugins ''` evita
cargar plugins de usuario por intención, aunque el motor puede informar de
rutas de plugins rotas durante carga. No reparar esa instalación incidentalmente.

La aplicación gráfica no necesita estar abierta. Si la petición se refiere a
su documento vivo, comprobar primero la identidad y el estado. Un hash del
archivo nunca prueba que la memoria no tenga cambios.

Los scripts de este skill no guardan originales, no usan `Glyphs.font` ni
`Glyphs.fonts[n]` para escoger el objetivo. La variable `Font` proporcionada
por CLI solo se acepta tras cotejar su ruta con `--source`. Exigen contexto
headless. Un plan de otro archivo, instancia o revisión se rechaza.

## Plan

JSON, schema `glyphs-panose-plan/1`:

| Clave | Contenido |
|---|---|
| source | Ruta absoluta canónica de la inspección |
| source_sha256 | Hash exacto del archivo o árbol del paquete |
| family | Nombre observado, como control adicional |
| changes | Lista de propietarios que realmente se actualizarán |
| changes[].target | `font` o `instance:N` obtenido del inventario |
| changes[].expected_owner | Descriptor completo copiado de `inventory.owners` |
| changes[].values | Diez enteros válidos para Family Kind |
| changes[].decisions | Diez decisiones, una por posición, en orden |
| changes[].variable_default_evidence | Obligatorio si destino es instancia variable |
| variable_defaults | Mapa `instance:N` → evidencia para variables activas que heredarán un cambio global |

Cada decisión tiene `position` (1–10), `value`, `basis` y `evidence` no vacía.
`basis` es measured, visual, no-fit, unknown o user-specified. Puede añadir
`confidence`, `glyphs`, `sample`, `measurements`, `rule` y rutas de pruebas.
Para el informe final añadir `explanation`, `rule` y `visuals` explícitos según
[html-report.md](html-report.md). Esta información viaja con el plan y no se
aplica a la fuente; el helper HTML exige que coincida con los diez valores.
`unknown` solo admite 0; `no-fit` solo 1. Usa user-specified únicamente cuando
el usuario haya proporcionado un vector explícito, no para eludir la medición.

Preparación del plan desde evidencia real (Python ordinario):

```python
import json
from pathlib import Path
inventory = json.loads(Path('inventory.json').read_text())
decisions = json.loads(Path('decisions.json').read_text())
# decisions.json contiene las diez decisiones que acabas de justificar.
target = 'instance:0'  # escoger una clave realmente inventariada y autorizada
owner = next(x for x in inventory['owners'] if x['target'] == target)
change = {'target': target, 'expected_owner': owner,
          'values': [d['value'] for d in decisions], 'decisions': decisions}
plan = {'schema': 'glyphs-panose-plan/1', 'source': inventory['source'],
        'source_sha256': inventory['source_sha256'],
        'family': inventory['family'], 'changes': [change]}
Path('plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2))
```

Para variable, `variable_default_evidence` es un objeto con `sample` (clave de
master o instancia estática existente), `default_axes` (mapa de tags de todos
los ejes a coordenadas externas finitas) y `basis` (texto que explica el origen
comprobado). Ejemplo: `{"sample":"master:ID_REAL","default_axes":{"wght":800},
"basis":"Variable Font Origin apunta al segundo master, cuyo valor externo es 800"}`.
No es un booleano ni el nombre Regular. La validación estructural no demuestra
por sí sola que la muestra represente el origen: contrastarlo antes de aplicar
y comprobar `fvar` cuando se exporte.
Si se cambia `font`, identificar también las variables activas sin override
PANOSE propio; incluir su evidencia en `variable_defaults`, aunque no se edite
su instancia directamente. Las instancias con igual nombre siguen
siendo distintas: índice local más descriptor y hash las desambiguan.
El inventario incluye `axes` y `export_context`: coordenadas externas y
parámetros completos de fuente, masters e instancias para revisar mappings,
límites variables y overrides. No confundir coordenadas internas con valores
de usuario de `fvar`.

## Aplicar y verificar

El helper preflighta **todo el plan** antes de mutar. Elimina solo aliases
PANOSE de propietarios seleccionados y crea un `panose` activo. Conserva los
parámetros de propietarios no seleccionados. Captura una representación nativa
completa antes/después, excluyendo solo PANOSE, y exige igualdad del hash de
los demás datos: dibujo, componentes, anchors, métricas, features, kerning,
nombres y demás metadatos quedan protegidos por comparación de serialización.

Escribe una ruta nueva del mismo formato, nunca dentro del paquete fuente.
En `.glyphs` verifica además una recarga nativa. Para ambos formatos hay que
hacer una segunda inspección CLI de la copia y comparar `protected_sha256` con
el recibo, más los valores de todos los propietarios. El original conserva su
hash. Si hay una discrepancia o un guardado fallido, la copia no está aprobada:
no integrarla ni repetir a ciegas sobre un destino existente. Inspectar el
estado y usar una nueva ruta solo después de entender el fallo.
Comprueba código de salida, errores, recibo y recarga; la mera existencia del
archivo candidato no demuestra que la verificación posterior haya pasado.

El hash de un paquete incluye rutas relativas y contenidos de todos sus
archivos; rechaza symlinks internos. No equivale al hash de un único archivo.
La conservación se verifica frente al estado **cargado por ese motor**. No
certifica que una migración entre versiones del formato no cambie semántica;
por ello preservar formatVersion y seleccionar el motor adecuado.

## Verificación opcional de binarios

Solo cuando exportar esté dentro del alcance, consultar `glyphs export --help`
y generar binarios en carpeta independiente. El helper `check_export.py`
requiere fontTools en el Python externo, no en Glyphs. Dar un mapa explícito:

```json
[
  {"path": "/ruta/exports/Familia-Regular.ttf",
   "panose": [2,11,5,4,3,5,4,2,3,4]},
  {"path": "/ruta/exports/Familia-Variable.ttf",
   "panose": [2,11,5,4,3,5,4,2,3,4],
   "default_axes": {"wght":400}}
]
```

```sh
python3 /ruta/al/skill/scripts/check_export.py expectations.json --out export-check.json
```

No se deduce el propietario por parecido del nombre de archivo. Contrastar el
manifest de exportación si el CLI lo ofrece. Una variable necesita todas las
coordenadas default esperadas; el verificador rechaza un mapa incompleto.
El hecho de leer diez bytes no demuestra corrección visual: la evidencia del
plan permanece necesaria.

## Validación del skill

`python3 scripts/test_rules.py` y `python3 scripts/test_edge_cases.py` comprueban
umbrales, significado por familia y tratamiento de evidencia ausente. El script nativo se prueba con una fuente
sintética aislada, no con fuentes abiertas de producción. Probar lectura,
SVG/PNG, aplicación, recarga, conservación, paquete y rechazo de plan obsoleto.
Las pruebas mecánicas no son una certificación óptica de cualquier tipografía.

`python3 scripts/test_report_html.py` comprueba identidad y estados del informe,
familias, evidencias ausentes, variable, contornos y escape de texto. No sustituye
la lectura visual del HTML generado con las muestras del encargo.

# Memoria privada y correcciones verificadas

Versión de distribución: **2026.12.01-memory.1**. Funciona con Python estándar,
sin red, PDF, entrenamiento del modelo ni cambios automáticos del criterio global.
La mejora consiste en recuperar precedentes revisados y aplicarlos con nueva
evidencia del dibujo actual. Una fuente nueva sigue necesitando sus diez decisiones.

## Qué aprende y qué conserva

- `observation`: vector, muestra exacta, hash del archivo, evidencias y contexto;
  siempre provisional. El informe HTML lo registra automáticamente si hay una
  memoria configurada. Aplicar/exportar correctamente no verifica la clasificación.
- `correction`: propuesta por posiciones, motivo de cada cambio y evidencia.
  Puede confirmar el mismo valor, pero tampoco es una referencia hasta revisarse.
- `review`: una revisión humana o independiente real, vinculada a esa propuesta
  exacta y a los hashes de todas sus pruebas. Solo habilita los campos revisados.
- `revocation`: retira una revisión de las consultas; conserva el historial.

Repetir una observación, un acierto contra metadatos publicados o una opinión del
mismo agente no verifica nada ni eleva confianza. Una prueba unitaria solo prueba
el programa. Nunca conviertas este QA sintético en revisiones de fuentes reales.
Si la familia PANOSE cambia, revisa los diez campos: sus significados cambian.

**Límite de confianza:** el registro local y el JSON no autentican personas ni
comprueban que miraron el dibujo. El agente debe conservar una referencia real a
la revisión y transcribirla fielmente. Nunca inventar un revisor, una aprobación
humana, una segunda opinión o sus observaciones. Un agente bajo otra identidad
sigue siendo autor si tomó la decisión. Una revisión independiente requiere otro
revisor y su juicio propio; no basta con repetir el informe. La revisión puede
ser humana dentro de este chat: no hace falta volver a pedir una aprobación ya
expresa. Incorpora solo las posiciones que esa revisión realmente resolvió.

## Memoria externa, opcional y local

No guardes casos dentro del skill. Al compartirlo, el destinatario recibe código,
criterios y ejemplos públicos, sin tu historial. Sin configuración funciona como
antes. La configuración privada está en `~/.config/glyphs-panose/memory.json`;
la base y sus pruebas están en otro directorio elegido fuera del skill y de fuentes.

```sh
python3 /ruta/skill/scripts/memory.py --root /ruta/privada/panose init \
  --owner user:propietario --reviewers /ruta/privada/revisores.json
python3 /ruta/skill/scripts/memory.py --root /ruta/privada/panose configure
python3 /ruta/skill/scripts/memory.py status
```

`revisores.json` es un registro de confianza preparado a partir de identidades
reales y su procedencia. No registrar al clasificador como revisor de sí mismo.
Ejemplo de estructura, **no una identidad que debas inventar**:

```json
{"user:propietario":{"kind":"human","provenance":"Referencia real al propietario"}}
```

Se puede registrar un revisor `kind: independent` con procedencia real. El
registro se fija al crear la memoria; editar `policy.json` después rompe la
verificación. Si hace falta cambiarlo, crea otra memoria, conserva la anterior y
migra únicamente evidencias/revisiones realmente autorizadas mediante comandos
públicos. No edites SQLite ni uses `append` directamente.

El directorio tiene permisos 700 y los archivos 600. **No están cifrados** y
pueden contener contornos, nombres y rutas privadas. El hash detecta alteraciones
accidentales del historial/evidencia, no un atacante que controle todos los archivos.
Para backup copia el directorio completo mientras no haya un comando escribiendo.

`--root` prevalece sobre `GLYPHS_PANOSE_MEMORY`, y esta variable sobre la
configuración local. `GLYPHS_PANOSE_MEMORY=off` desactiva la memoria salvo que
se pase un `--root` explícito. Para pruebas usa una memoria separada creada con
`init --mode test`; identifica las observaciones `synthetic: true` y los informes
`--synthetic`. Producción rechaza casos marcados sintéticos y atestaciones de test.
El programa no puede detectar si alguien ha etiquetado falsamente una fuente ad hoc.

## Recuperar precedentes antes de decidir

1. Identifica el dibujo y Family Kind de forma independiente, y captura los
   glifos y coordenadas actuales. No uses la memoria para saltarte la inspección.
2. Para cada campo dudoso consulta la misma familia PANOSE y etiquetas anatómicas
   descriptivas; por ejemplo `serif:bracketed`, `anatomy:h-foot`, `stroke:joining`.
   No conviertas una categoría candidata en etiqueta para buscar solo confirmación.
3. Lee el motivo, evidencia y referencia a la revisión devueltos; contrasta también
   alternativas de las tablas. La coincidencia por etiquetas es contextual, no una
   probabilidad ni una decisión. Sin referencias verificadas, usa el criterio base.
4. En la decisión nueva registra los `case_id`/`review_refs` consultados y por qué
   sirven o no para este dibujo. Sigue justificando el valor con pruebas actuales.

```sh
python3 /ruta/skill/scripts/memory.py query \
  --family-kind 2 --position 2 --tags serif:bracketed anatomy:h-foot
```

`--identity identidad.json` permite coincidencia exacta mediante
`{"source_sha256":"SHA-256 real","sample":{"scope_id":"instance:0",...}}`.
La identidad incluye **todo** `sample`: propietario, coordenadas/origen variable.
Si cambian fuente, revisión, ejes o propietario, no se hereda una verificación
exacta. Aún puede aparecer como ejemplo contextual, señalado como tal.
Para informes, `sample` contiene `scope_id`, `owner` y `variable_defaults`.
`memory_tags` es opcional en cada cambio del plan y no afecta a la escritura Glyphs.

Dos valores verificados distintos para un mismo campo/caso, dos Family Kind o una
combinación inválida entre campos bloquean el caso completo. No gana el más nuevo
ni la mayoría. Revoca con motivo la revisión que se demuestre equivocada. Un `0`
verificado conserva una abstención; no se devuelve como clase positiva. El `1`
sigue las reglas de la familia y no debe traducirse a una clase que encaje.

## Registrar y verificar una corrección real

Tras generar el HTML, su recibo JSON informa `memory.status`:
`recorded_unverified`, `disabled` o `failed`. Un fallo conserva el HTML y devuelve
código 2; resuelve el fallo y repite solo `memory.py ingest-report` con el mismo
plan/inventarios. No repitas una escritura de fuente para reparar la memoria.
`--no-memory` desactiva este registro en el informe. `build_report()` puro no tiene
ningún efecto de memoria. El registro idempotente evita duplicar el mismo caso.

```sh
python3 /ruta/skill/scripts/memory.py ingest-report \
  --plan /ruta/plan.json --inventory /ruta/inventory.json --actor agent:identidad-real
python3 /ruta/skill/scripts/memory.py propose /ruta/privada/propuesta.json
python3 /ruta/skill/scripts/memory.py accept correction-ID /ruta/privada/revision.json
```

Contrato de propuesta:

```json
{
  "observation_id":"observation-ID",
  "changes":{"2":4},
  "rationale":{"2":"Motivo anatómico de la corrección realmente observada"},
  "actor":"agent:autor-real",
  "evidence":[{"path":"/ruta/prueba.svg","sha256":"SHA-256 real"}]
}
```

Para `observe caso.json` manual usa `source_sha256`, `family_label`, `sample`
(con `scope_id`), `values` (10 enteros), `actor`, `tags`, `synthetic`, `evidence`
y opcionalmente `context`. El hash es el del archivo/paquete medido, no su nombre.
Pruebas admitidas: JSON, SVG, PNG/JPEG, HTML, TXT/MD de hasta 20 MB cada una. Copia
solo las necesarias; nunca incluye el PDF original ni el archivo de la fuente.

Contrato de revisión, rellenado **después de una revisión real**:

```json
{
  "schema":"glyphs-panose-attestation/1",
  "mode":"production",
  "correction_id":"correction-ID exacto",
  "decision":"accept",
  "reviewer_id":"user:propietario",
  "basis":"human_visual_review",
  "positions":["2"],
  "source_ref":"Referencia real al mensaje o informe del revisor",
  "observed_features":"Qué observó realmente para resolver ese campo",
  "evidence_sha256":["Hashes únicos de TODAS las pruebas de observación y corrección"]
}
```

Un revisor independiente usa `independent_visual_review`. Los autores de la
observación/propuesta no pueden aceptar su propia propuesta. Todos los campos de
`changes` tienen que estar cubiertos; separa propuestas si solo se revisó una parte.
La atestación queda copiada y vinculada al historial junto a las pruebas.

```sh
python3 /ruta/skill/scripts/memory.py revoke review-ID \
  --actor user:propietario --reason 'Motivo real y evidencia de la retirada'
```

Solo el revisor o propietario pueden revocar. Repetir una atestación revocada no
la reactiva. Una nueva revisión necesita evidencia y referencia propias; si el
mismo caso mantiene otro valor aceptado, el conflicto persiste hasta resolverlo.

## Reglas generales, QA y distribución

Este aprendizaje no modifica `panose_rules.py`, las tablas ni el PDF incorporado
como conocimiento. Una corrección aislada se reutiliza como caso. Para generalizar
una regla: proponer cambio explícito, conservar versión anterior, comparar casos
reservados fuera de calibración y comprobar regresiones por familia/campo. Si no
hay adjudicación óptica independiente, no publicar un porcentaje de exactitud.

```sh
GLYPHS_PANOSE_MEMORY=off python3 -m unittest discover -s /ruta/skill/scripts -p 'test_*.py' -v
python3 /ruta/skill/scripts/package_skill.py --out /ruta/nueva/glyphs-panose.zip
```

`distribution.json` enumera exclusivamente archivos públicos revisados. No usar
`zip -r` ni añadir memoria, configuración, evidencias privadas o fuentes VTF a esa
lista. El empaquetador rechaza symlinks y tipos/ubicaciones privados; ignora
archivos no listados. Revisar contenido y hashes de nuevos archivos públicos antes
de ampliar la lista: una allowlist no detecta secretos pegados dentro del código.

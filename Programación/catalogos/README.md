# Formato de los catálogos de PokéManager

Los ficheros de esta carpeta son plantillas vacías: **no contienen el catálogo real**. Rellena una copia de cada plantilla con datos revisados antes de importarla.

El importador acepta CSV (UTF-8) y JSON (lista de objetos). En CSV, la primera fila contiene los encabezados.

## Especies Pokémon

Campos obligatorios:

- `num_pokedex`: número de Pokédex, único.
- `nombre`: nombre de la especie.
- `tipo1`: tipo principal.
- Las seis estadísticas base: `hp`, `ataque`, `defensa`, `ataque_especial`, `defensa_especial`, `velocidad`.

Campos opcionales: `especie`, `tipo2`, `generacion`.

También se acepta un JSON con `estadisticasBase` como una lista de seis números en ese orden, o como un objeto con las seis claves.

Ejemplo JSON:

```json
[
  {
    "num_pokedex": 1,
    "nombre": "Bulbasaur",
    "especie": "Semilla",
    "tipo1": "Planta",
    "tipo2": "Veneno",
    "generacion": 1,
    "estadisticasBase": [45, 49, 49, 65, 65, 45]
  }
]
```

## Movimientos

Campos obligatorios: `nombre` y `tipo_elemental`.

Campos opcionales: `id_externo`, `categoria`, `potencia`, `precision`, `pp`, `descripcion`. `id_externo` conserva el identificador de la fuente de datos, si existe. Potencia, precisión y PP admiten valores vacíos para movimientos que no tengan esos atributos.

Ejemplo JSON:

```json
[
  {
    "id_externo": 33,
    "nombre": "Placaje",
    "tipo_elemental": "Normal",
    "categoria": "Físico",
    "potencia": 40,
    "precision": 100,
    "pp": 35,
    "descripcion": "Ataque físico de tipo Normal."
  }
]
```

## Objetos

Campo obligatorio: `nombre`.

Campos opcionales: `descripcion`, `efecto`, `categoria`.

Ejemplo JSON:

```json
[
  {
    "nombre": "Restos",
    "descripcion": "Objeto equipado.",
    "efecto": "Restaura PS gradualmente según las reglas aplicables.",
    "categoria": "Equipable"
  }
]
```

## Compatibilidad de movimientos

Cada fila vincula una especie con un movimiento que puede aprender.

Campos obligatorios: `num_pokedex` y uno de estos dos campos: `movimiento_id_externo` o `movimiento_nombre`.

Ejemplo JSON:

```json
[
  {"num_pokedex": 1, "movimiento_nombre": "Placaje"}
]
```

Primero deben importarse las especies y los movimientos. Después se importa el fichero de compatibilidades.

## Importación

Desde la carpeta raíz del proyecto:

```powershell
python -m database.import_catalog --especies catalogos/especies.csv --movimientos catalogos/movimientos.csv --objetos catalogos/objetos.csv --aprendizajes catalogos/aprendizajes.csv
```

Puedes importar solo uno o varios catálogos. Si vuelves a importar una especie, movimiento u objeto que ya existe, el importador actualiza sus datos en vez de duplicarlos. Para compatibilidades repetidas, no crea una segunda relación.

Revisa y adapta los datos de origen a la generación/reglas que vaya a utilizar el proyecto. El importador no descarga datos de Internet ni decide qué movimientos puede aprender cada especie.

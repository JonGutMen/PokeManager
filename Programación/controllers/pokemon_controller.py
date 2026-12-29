"""Casos de uso para añadir/retirar Pokémon configurados de los equipos."""

from sqlalchemy.orm import Session

from controllers.base_controller import BaseController
from repositories.equipo_repository import EquipoRepository
from repositories.pokemon_repository import PokemonRepository
from services import CalculadoraEstadisticas, ReglasJuego, ValidadorConfiguracion, cargar_reglas
from services.validador_configuracion import STAT_KEYS


class PokemonController(BaseController):
    MAX_POKEMON_POR_EQUIPO = 6

    def __init__(
        self,
        session_factory,
        pokemon_repository: PokemonRepository | None = None,
        equipo_repository: EquipoRepository | None = None,
        reglas: ReglasJuego | None = None,
        *,
        session_context=None,
        activity_service=None,
    ):
        super().__init__(session_factory, session_context=session_context, activity_service=activity_service)
        self.repository = pokemon_repository or PokemonRepository()
        self.equipo_repository = equipo_repository or EquipoRepository()
        self.reglas = reglas or cargar_reglas()
        self.validador = ValidadorConfiguracion(self.reglas)
        self.calculadora = CalculadoraEstadisticas()

    def listar_especies(self, busqueda: str | None = None) -> list[dict]:
        def operation(session: Session) -> list[dict]:
            species = self.repository.listar_especies(session, busqueda)
            return [
                {
                    "num_pokedex": item.num_pokedex,
                    "nombre": item.nombre,
                    "tipo1": item.tipo1,
                    "tipo2": item.tipo2,
                    "habilidad1": item.habilidad1,
                    "habilidad2": item.habilidad2,
                    "habilidad_oculta": item.habilidad_oculta,
                    "generacion": item.generacion,
                    "hp": item.hp,
                    "ataque": item.ataque,
                    "defensa": item.defensa,
                    "ataque_especial": item.ataque_especial,
                    "defensa_especial": item.defensa_especial,
                    "velocidad": item.velocidad,
                }
                for item in species
            ]

        return self.ejecutar(operation)

    def listar_pokemon_equipo(self, equipo_id: int) -> list[dict]:
        def operation(session: Session) -> list[dict]:
            team = self.equipo_repository.buscar_por_id(session, equipo_id)
            if team is None:
                raise ValueError("El equipo seleccionado no existe.")
            pokemon_list = self.repository.listar_por_equipo(session, equipo_id)
            return [
                {
                    "id": pokemon.id,
                    "num_pokedex": pokemon.num_pokedex,
                    "nombre": pokemon.especie.nombre,
                    "nivel": pokemon.nivel,
                }
                for pokemon in pokemon_list
            ]

        return self.ejecutar(operation)

    def anadir_pokemon(self, equipo_id: int, num_pokedex: int, nivel: int = 1) -> dict:
        if not isinstance(nivel, int) or nivel < 1:
            raise ValueError("El nivel debe ser un número entero mayor o igual que 1.")

        def operation(session: Session) -> dict:
            team = self.equipo_repository.buscar_por_id(session, equipo_id)
            if team is None:
                raise ValueError("El equipo seleccionado no existe.")

            species = self.repository.buscar_especie(session, num_pokedex)
            if species is None:
                raise ValueError("La especie seleccionada no existe en la Pokédex.")

            current_count = self.equipo_repository.contar_pokemon(session, equipo_id)
            if current_count >= self.MAX_POKEMON_POR_EQUIPO:
                raise ValueError("El equipo ya contiene seis Pokémon. No se pueden añadir más.")

            pokemon = self.repository.crear_configuracion(
                session,
                equipo_id=equipo_id,
                num_pokedex=num_pokedex,
                nivel=nivel,
            )
            return {
                "id": pokemon.id,
                "num_pokedex": pokemon.num_pokedex,
                "nombre": species.nombre,
                "nivel": pokemon.nivel,
            }

        result = self.ejecutar(operation, commit=True)
        self.registrar_actividad("PokemonAñadidoAEquipo", "PokemonConfigurado", result["id"], {
            "num_pokedex": result["num_pokedex"], "pokemon_nombre": result["nombre"],
            "nivel": result["nivel"], "equipo_id": equipo_id,
        })
        return result

    def quitar_pokemon(self, equipo_id: int, pokemon_id: int) -> str:
        def operation(session: Session) -> str:
            pokemon = self.repository.buscar_configurado(session, equipo_id, pokemon_id)
            if pokemon is None:
                raise ValueError("El Pokémon seleccionado no pertenece a ese equipo o ya no existe.")
            name = pokemon.especie.nombre
            num_pokedex = pokemon.num_pokedex
            self.repository.eliminar_configuracion(session, pokemon)
            return {"nombre": name, "num_pokedex": num_pokedex}

        result = self.ejecutar(operation, commit=True)
        self.registrar_actividad("PokemonRetiradoDeEquipo", "PokemonConfigurado", pokemon_id, {
            "num_pokedex": result["num_pokedex"], "pokemon_nombre": result["nombre"],
            "equipo_id": equipo_id,
        })
        return result["nombre"]

    def listar_objetos(self) -> list[dict]:
        def operation(session: Session) -> list[dict]:
            return [
                {"id": item.id, "nombre": item.nombre, "categoria": item.categoria,
                 "descripcion": item.descripcion, "efecto": item.efecto}
                for item in self.repository.listar_objetos(session)
            ]
        return self.ejecutar(operation)

    def listar_movimientos_compatibles(self, pokemon_id: int) -> list[dict]:
        def operation(session: Session) -> list[dict]:
            pokemon = self.repository.buscar_configuracion_completa(session, pokemon_id)
            if pokemon is None:
                raise ValueError("El Pokémon configurado no existe.")
            return [
                {"id": move.id, "nombre": move.nombre, "tipo": move.tipo_elemental,
                 "categoria": move.categoria, "potencia": move.potencia,
                 "precision": move.precision, "pp": move.pp}
                for move in self.repository.listar_movimientos_compatibles(session, pokemon.num_pokedex)
            ]
        return self.ejecutar(operation)

    def obtener_configuracion(self, pokemon_id: int) -> dict:
        def operation(session: Session) -> dict:
            pokemon = self.repository.buscar_configuracion_completa(session, pokemon_id)
            if pokemon is None:
                raise ValueError("El Pokémon configurado no existe.")
            ivs = {stat: getattr(pokemon, f"iv_{stat}") for stat in STAT_KEYS}
            evs = {stat: getattr(pokemon, f"ev_{stat}") for stat in STAT_KEYS}
            base_stats = pokemon.especie.estadisticas_base
            calculated = self.calculadora.calcular(
                base_stats, ivs, evs, pokemon.nivel, pokemon.naturaleza
            )
            return {
                "id": pokemon.id,
                "equipo_id": pokemon.equipo_id,
                "num_pokedex": pokemon.num_pokedex,
                "nombre": pokemon.especie.nombre,
                "tipo1": pokemon.especie.tipo1,
                "tipo2": pokemon.especie.tipo2,
                "habilidad1": pokemon.especie.habilidad1,
                "habilidad2": pokemon.especie.habilidad2,
                "habilidad_oculta": pokemon.especie.habilidad_oculta,
                "nivel": pokemon.nivel,
                "habilidad": pokemon.habilidad,
                "naturaleza": pokemon.naturaleza,
                "objeto_id": pokemon.objeto_id,
                "objeto_nombre": pokemon.objeto.nombre if pokemon.objeto else None,
                "ivs": ivs,
                "evs": evs,
                "estadisticas_base": base_stats,
                "estadisticas_finales": calculated,
                "movimientos": [
                    {"slot": entry.slot, "movimiento_id": entry.movimiento_id,
                     "nombre": entry.movimiento.nombre}
                    for entry in pokemon.movimientos_equipados
                ],
            }
        return self.ejecutar(operation)

    def guardar_configuracion(self, pokemon_id: int, data: dict) -> dict:
        """Guarda estadísticas, habilidad, naturaleza, objeto y movimientos en una transacción."""
        if not isinstance(data, dict):
            raise ValueError("La configuración recibida no es válida.")
        normalized = self.validador.validar_configuracion(data)
        objeto_id = data.get("objeto_id")
        if objeto_id in (None, ""):
            objeto_id = None
        elif isinstance(objeto_id, bool) or not isinstance(objeto_id, int) or objeto_id <= 0:
            raise ValueError("Selecciona un objeto válido.")

        raw_moves = data.get("movimientos", [])
        if not isinstance(raw_moves, list):
            raise ValueError("Los movimientos deben proporcionarse como una lista.")
        if len(raw_moves) > 4:
            raise ValueError("Un Pokémon no puede tener más de cuatro movimientos.")
        normalized_moves: list[dict] = []
        occupied_slots: set[int] = set()
        for entry in raw_moves:
            if not isinstance(entry, dict):
                raise ValueError("Cada movimiento debe incluir su posición y su identificador.")
            slot = entry.get("slot")
            move_id = entry.get("movimiento_id")
            if isinstance(slot, bool) or not isinstance(slot, int) or slot not in (1, 2, 3, 4):
                raise ValueError("Las posiciones de movimientos deben estar entre 1 y 4.")
            if slot in occupied_slots:
                raise ValueError(f"La posición {slot} está repetida.")
            if isinstance(move_id, bool) or not isinstance(move_id, int) or move_id <= 0:
                raise ValueError("Selecciona un movimiento válido en cada posición ocupada.")
            occupied_slots.add(slot)
            normalized_moves.append({"slot": slot, "movimiento_id": move_id})

        previous = self.obtener_configuracion(pokemon_id)

        def operation(session: Session) -> dict:
            pokemon = self.repository.buscar_configuracion_completa(session, pokemon_id)
            if pokemon is None:
                raise ValueError("El Pokémon configurado no existe.")

            allowed_abilities = {
                value.strip()
                for value in (
                    pokemon.especie.habilidad1,
                    pokemon.especie.habilidad2,
                    pokemon.especie.habilidad_oculta,
                )
                if isinstance(value, str) and value.strip()
            }
            selected_ability = normalized["habilidad"]
            if selected_ability is not None and selected_ability not in allowed_abilities:
                raise ValueError(
                    "La habilidad seleccionada no pertenece a las habilidades registradas de esta especie."
                )

            if objeto_id is not None and self.repository.buscar_objeto(session, objeto_id) is None:
                raise ValueError("El objeto seleccionado no existe en el catálogo.")

            compatible_ids = self.repository.listar_movimientos_compatibles_ids(
                session, pokemon.num_pokedex
            )
            for entry in normalized_moves:
                if entry["movimiento_id"] not in compatible_ids:
                    raise ValueError(
                        "Uno de los movimientos seleccionados no es compatible con esta especie. "
                        "Comprueba el catálogo de aprendizajes."
                    )

            pokemon.nivel = normalized["nivel"]
            pokemon.habilidad = normalized["habilidad"]
            pokemon.naturaleza = normalized["naturaleza"]
            for stat in STAT_KEYS:
                setattr(pokemon, f"iv_{stat}", normalized["ivs"][stat])
                setattr(pokemon, f"ev_{stat}", normalized["evs"][stat])
            pokemon.objeto_id = objeto_id
            self.repository.reemplazar_movimientos(session, pokemon, normalized_moves)
            session.flush()
            return {"id": pokemon.id}

        self.ejecutar(operation, commit=True)
        updated = self.obtener_configuracion(pokemon_id)
        self.registrar_actividad("PokemonConfiguracionActualizada", "PokemonConfigurado", pokemon_id, {
            "num_pokedex": updated["num_pokedex"],
            "pokemon_nombre": updated["nombre"],
            "nivel": updated["nivel"],
        })
        old_object = previous.get("objeto_id")
        new_object = updated.get("objeto_id")
        if old_object != new_object:
            if updated.get("objeto_nombre"):
                self.registrar_actividad("ObjetoEquipado", "Objeto", new_object, {
                    "objeto_nombre": updated["objeto_nombre"],
                    "num_pokedex": updated["num_pokedex"],
                    "pokemon_nombre": updated["nombre"],
                })
            elif old_object is not None:
                self.registrar_actividad("ObjetoRetirado", "Objeto", old_object, {
                    "num_pokedex": updated["num_pokedex"],
                    "pokemon_nombre": updated["nombre"],
                })
        old_moves = {entry["movimiento_id"]: entry for entry in previous.get("movimientos", [])}
        new_moves = {entry["movimiento_id"]: entry for entry in updated.get("movimientos", [])}
        for move_id, entry in new_moves.items():
            if move_id not in old_moves:
                self.registrar_actividad("MovimientoEquipado", "Movimiento", move_id, {
                    "movimiento_nombre": entry["nombre"],
                    "num_pokedex": updated["num_pokedex"],
                    "pokemon_nombre": updated["nombre"],
                })
        for move_id, entry in old_moves.items():
            if move_id not in new_moves:
                self.registrar_actividad("MovimientoRetirado", "Movimiento", move_id, {
                    "movimiento_nombre": entry["nombre"],
                    "num_pokedex": updated["num_pokedex"],
                    "pokemon_nombre": updated["nombre"],
                })
        return updated


    def filtrar_pokemon_configurados(
        self,
        *,
        generacion: int | None = None,
        tipo: str | None = None,
        nivel_minimo: int | None = None,
        nivel_maximo: int | None = None,
        busqueda: str | None = None,
    ) -> list[dict]:
        """Devuelve Pokémon de equipos que cumplen todos los filtros indicados."""
        if generacion is not None and (isinstance(generacion, bool) or not isinstance(generacion, int) or generacion <= 0):
            raise ValueError("La generación debe ser un entero positivo.")
        if nivel_minimo is not None and (isinstance(nivel_minimo, bool) or not isinstance(nivel_minimo, int) or nivel_minimo < 1):
            raise ValueError("El nivel mínimo debe ser un entero mayor o igual que 1.")
        if nivel_maximo is not None and (isinstance(nivel_maximo, bool) or not isinstance(nivel_maximo, int) or nivel_maximo < 1):
            raise ValueError("El nivel máximo debe ser un entero mayor o igual que 1.")
        if nivel_minimo is not None and nivel_maximo is not None and nivel_minimo > nivel_maximo:
            raise ValueError("El nivel mínimo no puede superar al nivel máximo.")
        if tipo is not None and not tipo.strip():
            tipo = None

        def operation(session: Session) -> list[dict]:
            pokemon_list = self.repository.filtrar_configurados(
                session,
                generacion=generacion,
                tipo=tipo,
                nivel_minimo=nivel_minimo,
                nivel_maximo=nivel_maximo,
                busqueda=busqueda,
            )
            return [
                {
                    "id": pokemon.id,
                    "num_pokedex": pokemon.num_pokedex,
                    "nombre": pokemon.especie.nombre,
                    "tipo1": pokemon.especie.tipo1,
                    "tipo2": pokemon.especie.tipo2,
                    "generacion": pokemon.especie.generacion,
                    "nivel": pokemon.nivel,
                    "equipo_id": pokemon.equipo_id,
                    "equipo": pokemon.equipo.nombre,
                    "entrenador": pokemon.equipo.entrenador.nombre,
                }
                for pokemon in pokemon_list
            ]

        return self.ejecutar(operation)

    def comparar_especies(self, num_pokedex_1: int, num_pokedex_2: int) -> dict:
        """Compara las seis estadísticas base de dos especies de la Pokédex."""
        for value in (num_pokedex_1, num_pokedex_2):
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError("Selecciona dos números de Pokédex válidos.")
        if num_pokedex_1 == num_pokedex_2:
            raise ValueError("Selecciona dos especies diferentes para compararlas.")

        labels = {
            "hp": "PS",
            "ataque": "Ataque",
            "defensa": "Defensa",
            "ataque_especial": "Ataque especial",
            "defensa_especial": "Defensa especial",
            "velocidad": "Velocidad",
        }

        def operation(session: Session) -> dict:
            first = self.repository.buscar_especie(session, num_pokedex_1)
            second = self.repository.buscar_especie(session, num_pokedex_2)
            if first is None:
                raise ValueError(f"La especie N.º {num_pokedex_1} no existe en la Pokédex.")
            if second is None:
                raise ValueError(f"La especie N.º {num_pokedex_2} no existe en la Pokédex.")
            first_stats = first.estadisticas_base
            second_stats = second.estadisticas_base
            comparisons = [
                {
                    "clave": key,
                    "estadistica": labels[key],
                    "pokemon1": first_stats[key],
                    "pokemon2": second_stats[key],
                    "diferencia": first_stats[key] - second_stats[key],
                }
                for key in labels
            ]
            return {
                "pokemon1": {
                    "num_pokedex": first.num_pokedex,
                    "nombre": first.nombre,
                    "tipo1": first.tipo1,
                    "tipo2": first.tipo2,
                },
                "pokemon2": {
                    "num_pokedex": second.num_pokedex,
                    "nombre": second.nombre,
                    "tipo1": second.tipo1,
                    "tipo2": second.tipo2,
                },
                "estadisticas": comparisons,
            }

        result = self.ejecutar(operation)
        self.registrar_actividad("PokemonComparados", "EspeciePokemon", None, {
            "pokemon1_num_pokedex": num_pokedex_1,
            "pokemon2_num_pokedex": num_pokedex_2,
            "pokemon1_nombre": result["pokemon1"]["nombre"],
            "pokemon2_nombre": result["pokemon2"]["nombre"],
        })
        return result

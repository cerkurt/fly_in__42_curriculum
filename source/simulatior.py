from pydantic import BaseModel
from typing import Literal
from . import data_classes, graph


class DroneTurnState(BaseModel):
    drone_id: int
    current_location: data_classes.Zone | data_classes.Connection
    current_situation: Literal["moved", "in_transit", "waiting", "delivered"]


class TurnResult(BaseModel):
    drone_states: list[DroneTurnState]
    turn_round_number: int


class SimulationEngine:
    """Manages the tours, drone movements, waits and capacity controls."""

    type Departure = tuple[
        int, data_classes.Zone, data_classes.Zone, data_classes.Connection
    ]

    type Move = tuple[
        int,
        data_classes.Zone | data_classes.Connection,
        data_classes.Zone,
        data_classes.Connection,
    ]

    def __init__(
        self,
        graphic_object: graph.Graph,
        drone_list: list[data_classes.Drone],
        end_zone: data_classes.Zone,
    ) -> None:
        self.round_counter = 0
        self.graph = graphic_object
        self.drone_list = drone_list
        self.end_zone = end_zone

    @staticmethod
    def connection_key(
        connection: data_classes.Connection,
    ) -> tuple[str, str]:
        first, second = sorted(
            (connection.zone_a.name, connection.zone_b.name)
        )
        return (first, second)

    def collect_movements(
        self,
    ) -> tuple[
        list[SimulationEngine.Departure],
        list[SimulationEngine.Move],
        dict[str, int],
        dict[tuple[str, str], int],
        dict[int, data_classes.Drone],
    ]:
        move_candidates: list[SimulationEngine.Departure] = []
        arrivals: list[SimulationEngine.Move] = []
        drone_by_id: dict[int, data_classes.Drone] = {}
        zone_counts: dict[str, int] = {}
        connection_counts: dict[tuple[str, str], int] = {}
        for drone in self.drone_list:
            drone_by_id[drone.drone_id] = drone
            position = drone.position

            if isinstance(position, data_classes.Connection):
                key = self.connection_key(position)
                connection_counts[key] = connection_counts.get(key, 0) + 1
                destination = drone.transit_destination
                if destination is None:
                    raise ValueError(
                        f"Missing destination for drone {drone.drone_id}"
                    )
                arrivals.append(
                    (drone.drone_id, position, destination, position)
                )
                continue

            zone_counts[position.name] = zone_counts.get(position.name, 0) + 1
            if position.hub_type == data_classes.HubType.END:
                continue

            next_index = drone.route_index + 1
            if not drone.route or not 0 <= next_index < len(drone.route):
                raise ValueError(f"Invalid route for {drone.drone_id}")
            next_zone = drone.route[next_index]
            if next_zone.zone_type == data_classes.ZoneType.BLOCKED:
                raise ValueError(f"Route enters blocked zone {next_zone.name}")

            for connection in self.graph.get_connections(position.name):
                if next_zone.name in (
                    connection.zone_a.name,
                    connection.zone_b.name,
                ):
                    move_candidates.append(
                        (drone.drone_id, position, next_zone, connection)
                    )
                    break
            else:
                raise ValueError(
                    f"No connection from {position.name} to {next_zone.name}"
                )

        return (
            move_candidates,
            arrivals,
            zone_counts,
            connection_counts,
            drone_by_id,
        )

    def approve_moves(
        self,
        move_candidates: list[SimulationEngine.Departure],
        arrivals_list: list[SimulationEngine.Move],
        zone_counts_dict: dict[str, int],
        connection_counts_dict: dict[tuple[str, str], int],
    ) -> list[SimulationEngine.Move]:
        approved_moves = arrivals_list.copy()
        planned_zone_counts = zone_counts_dict.copy()
        planned_connection_counts = connection_counts_dict.copy()

        for _, _, destination, connection in arrivals_list:
            key = self.connection_key(connection)
            planned_connection_counts[key] -= 1
            count = planned_zone_counts.get(destination.name, 0)
            planned_zone_counts[destination.name] = count + 1

        pending_moves = move_candidates
        while pending_moves:
            deferred_moves: list[SimulationEngine.Departure] = []
            for move in pending_moves:
                _, current_zone, next_zone, connection = move
                key = self.connection_key(connection)
                connection_count = planned_connection_counts.get(key, 0)
                zone_count = planned_zone_counts.get(next_zone.name, 0)

                has_space_on_connection = (
                    connection_count < connection.max_link_capacity
                )
                has_space_in_next_zone = (
                    next_zone.max_drones is None
                    or zone_count < next_zone.max_drones
                )
                if has_space_on_connection and has_space_in_next_zone:
                    approved_moves.append(move)
                    planned_connection_counts[key] = connection_count + 1
                    planned_zone_counts[current_zone.name] -= 1
                    # For a restricted zone, reserve the next-turn arrival.
                    planned_zone_counts[next_zone.name] = zone_count + 1
                else:
                    deferred_moves.append(move)

            deferred_moves_by_origin: dict[
                str, list[SimulationEngine.Departure]
            ] = {}
            if len(deferred_moves) == len(pending_moves):
                for move in deferred_moves:
                    drone_id, current_zone, next_zone, connection = move
                    if (
                        current_zone.name
                        not in deferred_moves_by_origin.keys()
                    ):
                        deferred_moves_by_origin[current_zone.name] = []
                    deferred_moves_by_origin[current_zone.name].append(move)

                cycle_moves: list[SimulationEngine.Departure] = []

                for move in deferred_moves:
                    _, current_zone, _, _ = move
                    movement_chain = [move]
                    zone_index_in_chain = {current_zone.name: 0}

                    while True:
                        _, _, target_zone, _ = movement_chain[-1]
                        target_name = target_zone.name

                        cycle_start = zone_index_in_chain.get(target_name)
                        if cycle_start is not None:
                            cycle_moves = movement_chain[cycle_start:]
                            break

                        next_moves = deferred_moves_by_origin.get(
                            target_name, []
                        )
                        if len(next_moves) != 1:
                            break

                        zone_index_in_chain[target_name] = len(movement_chain)
                        movement_chain.append(next_moves[0])

                    if cycle_moves:
                        break
                break

            pending_moves = deferred_moves

        for _, _, destination, _ in arrivals_list:
            capacity = destination.max_drones
            if (
                capacity is not None
                and planned_zone_counts[destination.name] > capacity
            ):
                raise ValueError(f"No arrival space in {destination.name}")

        return approved_moves

    def apply_approved_moves(
        self,
        approved_moves: list[SimulationEngine.Move],
        drone_by_id: dict[int, data_classes.Drone],
    ) -> set[int]:
        moved_ids: set[int] = set()
        for drone_id, position, next_zone, connection in approved_moves:
            drone = drone_by_id[drone_id]
            if (
                isinstance(position, data_classes.Zone)
                and next_zone.zone_type == data_classes.ZoneType.RESTRICTED
            ):
                drone.position = connection
                drone.transit_destination = next_zone
            else:
                drone.position = next_zone
                drone.route_index += 1
                drone.transit_destination = None
                moved_ids.add(drone_id)

        return moved_ids

    def create_final_results(self, moved_ids: set[int]) -> TurnResult:
        turn_drone_list: list[DroneTurnState] = []

        for drone in self.drone_list:
            position = drone.position
            situation: Literal["moved", "in_transit", "waiting", "delivered"]
            if isinstance(position, data_classes.Connection):
                situation = "in_transit"
            elif position.hub_type == data_classes.HubType.END:
                situation = "delivered"
            elif drone.drone_id in moved_ids:
                situation = "moved"
            else:
                situation = "waiting"

            turn_drone_list.append(
                DroneTurnState(
                    drone_id=drone.drone_id,
                    current_location=position,
                    current_situation=situation,
                )
            )

        self.round_counter += 1

        return TurnResult(
            drone_states=turn_drone_list,
            turn_round_number=self.round_counter,
        )

    def run_move_turn(self) -> TurnResult:
        (
            move_candidates,
            arrivals,
            zone_counts,
            connection_counts,
            drone_by_id,
        ) = self.collect_movements()

        approved_moves = self.approve_moves(
            move_candidates, arrivals, zone_counts, connection_counts
        )
        moved_ids = self.apply_approved_moves(approved_moves, drone_by_id)
        final_results = self.create_final_results(moved_ids)

        return final_results

    def run_simulation(self) -> None:
        while True:
            delivered_counter = 0

            turn_result = self.run_move_turn()
            for drone in turn_result.drone_states:
                if drone.current_situation == "delivered":
                    delivered_counter += 1

            if delivered_counter == len(turn_result.drone_states):
                return

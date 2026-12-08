from pydantic import BaseModel
from typing import Literal
from . import data_classes, graph

from collections.abc import Iterator


class DroneTurnState(BaseModel):
    """Record one drone's location and status at the end of a turn."""

    drone_id: int
    current_location: data_classes.Zone | data_classes.Connection
    current_situation: Literal["moved", "in_transit", "waiting", "delivered"]


class TurnResult(BaseModel):
    """Identify a completed turn and record the state of every drone."""

    drone_states: list[DroneTurnState]
    turn_round_number: int


class SimulationEngine:
    """Plan and apply one turn at a time for drones with assigned routes.

    Read start-of-turn positions to collect moves and resolve capacity
    conflicts. Apply the approved moves together and report the new state.
    """

    def __init__(
        self,
        graphic_object: graph.Graph,
        drone_list: list[data_classes.Drone],
        end_zone: data_classes.Zone,
    ) -> None:
        """Initialize a simulation with the map, drones, and final hub."""
        self.round_counter = 0
        self.graph = graphic_object
        self.drone_list = drone_list
        self.end_zone = end_zone

    @staticmethod
    def connection_key(
        connection: data_classes.Connection,
    ) -> tuple[str, str]:
        """Return a shared capacity key for both directions of a link."""
        first, second = sorted(
            (connection.zone_a.name, connection.zone_b.name)
        )
        return (first, second)

    def collect_movements(
        self,
    ) -> tuple[
        list[data_classes.Move],
        list[data_classes.Move],
        dict[str, int],
        dict[tuple[str, str], int],
    ]:
        """Collect proposed departures, mandatory arrivals, and occupancy.

        Return the departure and arrival lists, followed by the start-of-turn
        counts by zone name and by connection key.
        """
        move_candidates: list[data_classes.Move] = []
        arrivals: list[data_classes.Move] = []
        zone_counts: dict[str, int] = {}
        connection_counts: dict[tuple[str, str], int] = {}
        for drone in self.drone_list:
            position = drone.position

            if isinstance(position, data_classes.Connection):
                # A drone already in transit must reach its zone this turn.
                key = self.connection_key(position)
                connection_counts[key] = connection_counts.get(key, 0) + 1
                destination = drone.transit_destination
                if destination is None:
                    raise ValueError(
                        f"Missing destination for drone {drone.drone_id}"
                    )
                move_instance = data_classes.Move(
                    drone=drone,
                    origin=position,
                    destination=destination,
                    connection=position,
                )
                arrivals.append(move_instance)
                continue

            zone_counts[position.name] = zone_counts.get(position.name, 0) + 1
            if position.hub_type == data_classes.HubType.END:
                continue

            # The route index points to the last zone the drone reached.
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
                    move_instance = data_classes.Move(
                        drone=drone,
                        origin=position,
                        destination=next_zone,
                        connection=connection,
                    )
                    move_candidates.append(move_instance)
                    break
            else:
                # The connection search exhausted the current zone's links.
                raise ValueError(
                    f"No connection from {position.name} to {next_zone.name}"
                )

        return (
            move_candidates,
            arrivals,
            zone_counts,
            connection_counts,
        )

    def approve_moves(
        self,
        move_candidates: list[data_classes.Move],
        arrivals_list: list[data_classes.Move],
        zone_counts_dict: dict[str, int],
        connection_counts_dict: dict[tuple[str, str], int],
    ) -> list[data_classes.Move]:
        """Select moves for this turn by accounting for zone and link capacity.

        Start with the mandatory arrivals. Retry deferred departures when
        approved moves free space, then return the full list of approved moves.
        """
        approved_moves = arrivals_list.copy()
        planned_zone_counts = zone_counts_dict.copy()
        planned_connection_counts = connection_counts_dict.copy()

        # An arrival frees its link for this turn and takes a destination slot.
        for move in arrivals_list:
            key = self.connection_key(move.connection)
            planned_connection_counts[key] -= 1

            zone_name = move.destination.name
            count = planned_zone_counts.get(zone_name, 0)
            planned_zone_counts[zone_name] = count + 1

        pending_moves = move_candidates
        while pending_moves:
            deferred_moves: list[data_classes.Move] = []
            for move in pending_moves:
                current_zone = move.origin
                if not isinstance(current_zone, data_classes.Zone):
                    raise ValueError(
                        f"Departure must start in a zone for drone "
                        f"{move.drone.drone_id}"
                    )
                next_zone = move.destination
                connection = move.connection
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
                    # Every new crossing uses one link slot during this turn.
                    planned_connection_counts[key] = connection_count + 1
                    planned_zone_counts[current_zone.name] -= 1

                    # Count a direct arrival or reserve a restricted arrival
                    # for the following turn.
                    planned_zone_counts[next_zone.name] = zone_count + 1
                else:
                    deferred_moves.append(move)

            # A pass with no approvals freed no space for the pending moves.
            if len(deferred_moves) == len(pending_moves):
                break

            pending_moves = deferred_moves

        # Check mandatory arrivals after accounting for same-turn departures.
        for move in arrivals_list:
            destination = move.destination
            capacity = destination.max_drones
            if (
                capacity is not None
                and planned_zone_counts[destination.name] > capacity
            ):
                raise ValueError(f"No arrival space in {destination.name}")

        return approved_moves

    def apply_approved_moves(
        self,
        approved_moves: list[data_classes.Move],
    ) -> set[int]:
        """Apply the approved moves and return IDs that reached a zone."""
        moved_ids: set[int] = set()
        for move in approved_moves:
            drone = move.drone
            destination = move.destination
            if (
                isinstance(move.origin, data_classes.Zone)
                and destination.zone_type == data_classes.ZoneType.RESTRICTED
            ):
                drone.position = move.connection
                drone.transit_destination = destination
            else:
                # Advance the route index when the drone reaches a zone.
                drone.position = destination
                drone.route_index += 1
                drone.transit_destination = None
                moved_ids.add(drone.drone_id)

        return moved_ids

    def create_final_results(self, moved_ids: set[int]) -> TurnResult:
        """Advance the turn counter and report each drone's final state."""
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
        """Collect, approve, and apply one turn's moves, then report them."""
        (
            move_candidates,
            arrivals,
            zone_counts,
            connection_counts,
        ) = self.collect_movements()

        approved_moves = self.approve_moves(
            move_candidates, arrivals, zone_counts, connection_counts
        )
        moved_ids = self.apply_approved_moves(approved_moves)
        final_results = self.create_final_results(moved_ids)

        return final_results

    def run_simulation(self) -> Iterator[TurnResult]:
        """Run turns until every drone has reached the end hub."""
        previous_delivered_drones = 0

        while True:
            current_delivered_drones = 0
            is_progress = False

            turn_result = self.run_move_turn()
            for drone_state in turn_result.drone_states:
                if drone_state.current_situation == "delivered":
                    current_delivered_drones += 1
                elif drone_state.current_situation in ["moved", "in_transit"]:
                    is_progress = True

            is_deliver = current_delivered_drones > previous_delivered_drones
            previous_delivered_drones = current_delivered_drones

            if is_progress or is_deliver:
                yield turn_result

            else:
                raise RuntimeError(
                    f"No progress recorded at turn "
                    f"{turn_result.turn_round_number}"
                )

            # print(turn_result.turn_round_number)
            if current_delivered_drones == len(turn_result.drone_states):
                return

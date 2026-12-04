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

    def run_move_turn(self) -> TurnResult:
        drone_list = self.drone_list

        self.round_counter += 1
        turn_drone_list: list[DroneTurnState] = []

        for drone in drone_list:
            if isinstance(drone.position, data_classes.Zone):
                if drone.position.hub_type == data_classes.HubType.END:
                    drone_state_instance = DroneTurnState(
                        drone_id=drone.drone_id,
                        current_location=drone.position,
                        current_situation="delivered",
                    )
                    turn_drone_list.append(drone_state_instance)
                    continue

                elif drone.position.hub_type in [
                    data_classes.HubType.REGULAR,
                    data_classes.HubType.START,
                ]:
                    if not drone.route:
                        raise ValueError(
                            f"No route assigned for drone with ID "
                            f"{drone.drone_id!r}"
                        )

                    if drone.route_index + 1 < len(drone.route):
                        next_zone = drone.route[drone.route_index + 1]

                        if (
                            next_zone.zone_type
                            == data_classes.ZoneType.RESTRICTED
                        ):
                            zone_connections = self.graph.get_connections(
                                drone.position.name
                            )

                            assigned_route_connection = None
                            for connection in zone_connections:
                                if (
                                    next_zone.name == connection.zone_a.name
                                    or next_zone.name == connection.zone_b.name
                                ):
                                    assigned_route_connection = connection
                                    break

                            if assigned_route_connection is None:
                                raise ValueError(
                                    f"No connections found for given route "
                                    f"for drone with ID {drone.drone_id!r}"
                                )

                            drone.position = assigned_route_connection
                            drone.transit_destination = next_zone

                            drone_state_instance = DroneTurnState(
                                drone_id=drone.drone_id,
                                current_location=drone.position,
                                current_situation="in_transit",
                            )
                            turn_drone_list.append(drone_state_instance)
                            continue

                        drone.position = next_zone

                        if next_zone.hub_type in [
                            data_classes.HubType.REGULAR,
                            data_classes.HubType.START,
                        ]:
                            drone_state_instance = DroneTurnState(
                                drone_id=drone.drone_id,
                                current_location=drone.position,
                                current_situation="moved",
                            )
                            drone.route_index += 1
                            turn_drone_list.append(drone_state_instance)

                        elif next_zone.hub_type == data_classes.HubType.END:
                            drone_state_instance = DroneTurnState(
                                drone_id=drone.drone_id,
                                current_location=drone.position,
                                current_situation="delivered",
                            )
                            drone.route_index += 1
                            turn_drone_list.append(drone_state_instance)

                        else:
                            raise ValueError(
                                f"Invalid hub type for drone with id "
                                f"{drone.drone_id!r}"
                            )
                    else:
                        raise ValueError(
                            f"Route out of bonds. Invalid route entry for "
                            f"drone with id {drone.drone_id!r}"
                        )
                else:
                    raise ValueError(
                        f"Invalid hub type for drone with id "
                        f"{drone.drone_id!r}"
                    )

            elif isinstance(drone.position, data_classes.Connection):
                if drone.transit_destination is None:
                    raise ValueError(
                        f"Invalid entry for drone with ID "
                        f"{drone.drone_id!r}"
                    )

                drone.position = drone.transit_destination
                drone.route_index += 1

                drone.transit_destination = None

                if drone.position.hub_type in [
                    data_classes.HubType.REGULAR,
                    data_classes.HubType.START,
                ]:
                    drone_state_instance = DroneTurnState(
                        drone_id=drone.drone_id,
                        current_location=drone.position,
                        current_situation="moved",
                    )
                    turn_drone_list.append(drone_state_instance)
                elif drone.position.hub_type == data_classes.HubType.END:
                    drone_state_instance = DroneTurnState(
                        drone_id=drone.drone_id,
                        current_location=drone.position,
                        current_situation="delivered",
                    )
                    turn_drone_list.append(drone_state_instance)
                else:
                    raise ValueError(
                        f"Invalid hub type for drone with id "
                        f"{drone.drone_id!r}"
                    )

        return TurnResult(
            drone_states=turn_drone_list, turn_round_number=self.round_counter
        )

    def run_simulation(self) -> None:
        while True:
            delivered_counter = 0

            turn_result = self.run_move_turn()
            for drone in turn_result.drone_states:
                if drone.current_situation == "delivered":
                    delivered_counter += 1

            if delivered_counter == len(turn_result.drone_states):
                return

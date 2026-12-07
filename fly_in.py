from source import parser, simulator, pathfinder, data_classes

import time

parser_instance = parser.Parser()


def fly_in(map_path: str) -> None:
    parsed_map = parser_instance.parse_map(map_path)

    drone_count, map_graph = parsed_map

    start_zone = None
    end_zone = None
    for zone in map_graph.zones_dictionary.values():
        if zone.hub_type == data_classes.HubType.START:
            start_zone = zone

        if zone.hub_type == data_classes.HubType.END:
            end_zone = zone

    if (start_zone is None) and (end_zone is None):
        raise ValueError(
            "Error with map input. Map does not contain start and end zones."
        )

    if (start_zone is None) or (end_zone is None):
        if start_zone is None:
            raise ValueError(
                "Error with map input. Map does not contain start zone."
            )
        elif end_zone is None:
            raise ValueError(
                "Error with map input. Map does not contain end zone."
            )

    pathfinder_instance = pathfinder.Pathfinder(map_graph)

    _, main_route = pathfinder_instance.find_route(start_zone, end_zone)

    # connections: list[data_classes.Connection] = []
    # for connection_list in map_graph.connections_by_zone.values():
    #     connections.extend(connection_list)

    # alternative_routes = pathfinder_instance.find_alternative_routes(
    #     main_route, connections
    # )

    drone_list: list[data_classes.Drone] = []
    for drone_id in range(1, drone_count + 1):
        drone_instance = data_classes.Drone(
            drone_id=drone_id,
            position=start_zone,
            route=main_route,
        )
        drone_list.append(drone_instance)

    simulation_engine_instance = simulator.SimulationEngine(
        graphic_object=map_graph, drone_list=drone_list, end_zone=end_zone
    )

    delivered_drones: set[int] = set()

    for turn_result in simulation_engine_instance.run_simulation():
        turn_moves: list[str] = []

        for drone in turn_result.drone_states:
            if drone.current_situation == "waiting":
                continue

            if drone.current_situation == "delivered":
                if drone.drone_id in delivered_drones:
                    continue
                delivered_drones.add(drone.drone_id)

            location = drone.current_location
            if isinstance(location, data_classes.Zone):
                location_name = location.name
            else:
                location_name = (
                    f"{location.zone_a.name}-{location.zone_b.name}"
                )

            turn_moves.append(f"D{drone.drone_id}-{location_name}")

        print(" ".join(turn_moves), flush=True)
        time.sleep(0.42)


if __name__ == "__main__":
    fly_in("maps/hard/01_maze_nightmare.txt")

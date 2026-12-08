from source import parser, simulator, pathfinder, data_classes, colors as C

from pydantic import ValidationError
from pathlib import Path

import time
import sys
import traceback

parser_instance = parser.Parser()


def get_error_location(error: BaseException) -> str:
    """Return the source file, function, and line of an exception."""
    locations = traceback.extract_tb(error.__traceback__)

    if not locations:
        return "Unknown error location"

    # The last traceback frame is where the exception was originally raised.
    last_location = locations[-1]
    file_name = Path(last_location.filename).name

    return (
        f"{C.ANSI_COLORS['red']}File name:{C.RESET} {file_name}\n"
        f"{C.ANSI_COLORS['red']}Function name:{C.RESET} {last_location.name}\n"
        f"{C.ANSI_COLORS['red']}Line no:{C.RESET} {last_location.lineno}"
    )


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

    simulator_instance = simulator.SimulationEngine(
        graphic_object=map_graph, drone_list=drone_list, end_zone=end_zone
    )

    delivered_drones: set[int] = set()

    for turn_result in simulator_instance.run_simulation():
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
                if (
                    location.color is not None
                    and location.color in C.ANSI_COLORS.keys()
                ):
                    zone_color = C.ANSI_COLORS[location.color]
                else:
                    zone_color = C.DEFAULT_COLOR
                location_name = location.name
            else:
                location_name = (
                    f"{location.zone_a.name}-{location.zone_b.name}"
                )

            turn_moves.append(
                f"D{drone.drone_id}-{zone_color}{location_name}{C.RESET}"
            )

        print(" ".join(turn_moves), flush=True)
        time.sleep(0.42)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: uv run python fly_in.py <map_file_path>")

    try:
        fly_in(sys.argv[1])

    except KeyboardInterrupt as e:
        print(
            f"\n{C.ERROR_BG_RED}[{type(e).__name__}]{C.RESET}\n"
            "Simulation inturrupted by user",
            file=sys.stderr,
        )
        sys.exit(130)

    except Exception as e:
        error_location = get_error_location(e)

        if isinstance(e, FileNotFoundError):
            error_message = f"File not found: {e.filename}"

        elif isinstance(e, ValidationError):
            error_message = f"Input validation failed: {e}"

        elif isinstance(e, TypeError):
            error_message = f"Invalid data type: {e}"

        elif isinstance(e, OSError):
            error_message = f"Operating system error: {e}"

        elif isinstance(e, ValueError):
            error_message = f"{e}"
        else:
            error_message = f"Unexpected error: {e}"
            traceback.print_exception(e)

        print(
            f"{C.ERROR_BG_RED}[{type(e).__name__}]{C.RESET}\n"
            f"{error_location}\n"
            f"{C.ANSI_COLORS['red']}Error message:{C.RESET} {error_message}",
            file=sys.stderr,
        )
        sys.exit(1)

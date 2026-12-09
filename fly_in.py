from source import (
    parser,
    simulator,
    pathfinder,
    data_classes,
    scheduler,
    visualizator,
    colors as C,
)

from pydantic import ValidationError
from pathlib import Path

import sys
import traceback

parser_instance = parser.Parser()
scheduler_instance = scheduler.Scheduler()
visualizator_instance = visualizator.Visualizator()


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


def fly_in(map_path: str, threshold: int | None) -> None:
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

    route_connections: list[data_classes.Connection] = []
    for zone, next_zone in zip(main_route, main_route[1:]):
        zone_connections = map_graph.get_connections(zone.name)
        for connection in zone_connections:
            if next_zone.name in [
                connection.zone_a.name,
                connection.zone_b.name,
            ]:
                route_connections.append(connection)
                break

    alternative_routes = pathfinder_instance.find_alternative_routes(
        main_route, route_connections
    )

    named_routes = scheduler_instance.name_the_routes(alternative_routes)
    best_route_plan = scheduler_instance.select_best_route_plan(
        main_route, map_graph, drone_count, end_zone, named_routes
    )
    drones_with_assigned_routes = scheduler_instance.create_drones_with_routes(
        drone_count, main_route, best_route_plan
    )

    simulator_instance = simulator.SimulationEngine(
        graphic_object=map_graph,
        drone_list=drones_with_assigned_routes,
        end_zone=end_zone,
    )

    visualizator_instance.color_the_terminal(simulator_instance)

    if threshold is not None:
        if simulator_instance.round_counter <= threshold:
            print(
                f"\n{C.BELOW_THRESHOLD}Total turns: "
                f"{simulator_instance.round_counter} / {threshold}{C.RESET}",
                file=sys.stderr,
            )
        else:
            print(
                f"\n{C.ABOVE_THRESHOLD}Total turns: "
                f"{simulator_instance.round_counter} / {threshold}{C.RESET}",
                file=sys.stderr,
            )
    else:
        print(
            f"\n{C.DEFAULT_COLOR}Total turns: "
            f"{simulator_instance.round_counter} / "
            f"(No threshold info){C.RESET}",
            file=sys.stderr,
        )


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage: uv run python fly_in.py <map_file_path>")

    map_path = sys.argv[1]

    turn_limits = {
        # Easy
        "01_linear_path.txt": 6,
        "02_simple_fork.txt": 8,
        "03_basic_capacity.txt": 6,
        # Medium
        "01_dead_end_trap.txt": 12,
        "02_circular_loop.txt": 15,
        "03_priority_puzzle.txt": 12,
        # Hard
        "01_maze_nightmare.txt": 30,
        "02_capacity_hell.txt": 35,
        "03_ultimate_challenge.txt": 26 * 5 // 4,
        # Challenger
        "01_the_impossible_dream.txt": 43 * 5 // 4,
    }

    threshold: int | None = None
    threshold = turn_limits.get(Path(map_path).name)

    try:
        fly_in(sys.argv[1], threshold)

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


if __name__ == "__main__":
    main()

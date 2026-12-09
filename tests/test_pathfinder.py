#  run the file with 'uv run python -m pytest -s -q' from the root

from source import colors as C, graph, parser, pathfinder

import pytest

parser_instance = parser.Parser()
graph_instance = graph.Graph()


def test_route_finder() -> None:
    print(
        f"{C.ANSI_COLORS["yellow"]}==== Test pathfinder route find "
        f"===={C.RESET}"
    )
    parsed_map = parser_instance.parse_map(
        "maps/hard/03_ultimate_challenge.txt"
    )

    drone_count, map_graph = parsed_map
    pathfinder_instance = pathfinder.Pathfinder(map_graph)

    for zone in map_graph.zones_dictionary.values():
        if zone.hub_type == "start_hub":
            start_zone = zone
        elif zone.hub_type == "end_hub":
            end_zone = zone

    route_cost, solved_path = pathfinder_instance.find_route(
        start_zone, end_zone
    )

    print(f"Shortest route move cost: {route_cost}")
    print(*solved_path, sep="\n")
    print()


def test_dijkstra_pathfinder() -> None:
    print(
        f"{C.ANSI_COLORS["yellow"]}==== Test dijkstra route find "
        f"===={C.RESET}"
    )
    parsed_map = parser_instance.parse_map(
        "tests/test_maps/weighted_route.txt"
    )

    _, map_graph = parsed_map
    pathfinder_instance = pathfinder.Pathfinder(map_graph)

    for zone in map_graph.zones_dictionary.values():
        if zone.hub_type == "start_hub":
            start_zone = zone
        elif zone.hub_type == "end_hub":
            end_zone = zone

    route_cost, solved_path = pathfinder_instance.find_route(
        start_zone, end_zone
    )

    assert route_cost == 4
    route_names = [zone.name for zone in solved_path]
    assert route_names == ["start", "a", "b", "c", "goal"]

    print(f"Shortest route move cost (with dijkstra): {route_cost}")
    print(route_names)
    print()


def test_disconnected_map() -> None:
    print(
        f"{C.ANSI_COLORS["yellow"]}==== Test disconnected map ===={C.RESET}\n"
    )
    parsed_map = parser_instance.parse_map("tests/test_maps/disconnected.txt")

    _, map_graph = parsed_map
    pathfinder_instance = pathfinder.Pathfinder(map_graph)

    with pytest.raises(ValueError, match="Cannot reach the end zone"):
        pathfinder_instance.find_route(
            map_graph.zones_dictionary["start"],
            map_graph.zones_dictionary["goal"],
        )


def test_cycle_map() -> None:
    print(f"{C.ANSI_COLORS["yellow"]}==== Test cycle map ===={C.RESET}")
    parsed_map = parser_instance.parse_map("tests/test_maps/cycle.txt")

    _, map_graph = parsed_map
    pathfinder_instance = pathfinder.Pathfinder(map_graph)

    for zone in map_graph.zones_dictionary.values():
        if zone.hub_type == "start_hub":
            start_zone = zone
        elif zone.hub_type == "end_hub":
            end_zone = zone

    route_cost, solved_path = pathfinder_instance.find_route(
        start_zone, end_zone
    )

    route_names = [zone.name for zone in solved_path]

    print(f"Shortest route move cost (with dijkstra): {route_cost}")
    print(route_names)
    print()


def test_dead_end_map() -> None:
    print(f"{C.ANSI_COLORS["yellow"]}==== Test dead-end map ===={C.RESET}")
    parsed_map = parser_instance.parse_map("tests/test_maps/dead_end.txt")

    _, map_graph = parsed_map
    pathfinder_instance = pathfinder.Pathfinder(map_graph)

    for zone in map_graph.zones_dictionary.values():
        if zone.hub_type == "start_hub":
            start_zone = zone
        elif zone.hub_type == "end_hub":
            end_zone = zone

    route_cost, solved_path = pathfinder_instance.find_route(
        start_zone, end_zone
    )

    route_names = [zone.name for zone in solved_path]

    print(f"Shortest route move cost (with dijkstra): {route_cost}")
    print(route_names)
    print()


def test_single_connection_map() -> None:
    print(
        f"{C.ANSI_COLORS["yellow"]}==== Test single connection map "
        f"===={C.RESET}"
    )
    parsed_map = parser_instance.parse_map(
        "tests/test_maps/single_connection.txt"
    )

    _, map_graph = parsed_map
    pathfinder_instance = pathfinder.Pathfinder(map_graph)

    for zone in map_graph.zones_dictionary.values():
        if zone.hub_type == "start_hub":
            start_zone = zone
        elif zone.hub_type == "end_hub":
            end_zone = zone

    route_cost, solved_path = pathfinder_instance.find_route(
        start_zone, end_zone
    )

    route_names = [zone.name for zone in solved_path]

    print(f"Shortest route move cost (with dijkstra): {route_cost}")
    print(route_names)
    print()

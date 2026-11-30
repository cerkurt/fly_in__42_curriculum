#  run the file with 'uv run python -m pytest -s -q' from the root

from source import parser, graph, pathfinder

parser_instance = parser.Parser()
graph_instance = graph.Graph()


def test_route_finder() -> None:
    print("==== Test pathfinder route find ====\n")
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
    print("==== Test dijkstra route find ====\n")
    parsed_map = parser_instance.parse_map(
        "tests/test_maps/weighted_route.txt"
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

    assert route_cost == 4
    route_names = [zone.name for zone in solved_path]
    assert route_names == ["start", "a", "b", "c", "goal"]

    print(f"Shortest route move cost (with dijkstra): {route_cost}")
    print(route_names)
    print()

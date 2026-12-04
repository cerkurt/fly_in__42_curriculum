#  run the file with 'uv run python -m pytest -s -q' from the root

from source import data_classes, parser, pathfinder, simulatior


def test_run_move_turn_advances_one_zone() -> None:
    _, graph = parser.Parser().parse_map("maps/easy/01_linear_path.txt")
    start = graph.zones_dictionary["start"]
    goal = graph.zones_dictionary["goal"]
    _, route = pathfinder.Pathfinder(graph).find_route(start, goal)

    drone = data_classes.Drone(drone_id=1, position=start, route=route)
    engine = simulatior.SimulationEngine(graph, [drone], goal)

    expected_turns = [
        ("waypoint1", "moved"),
        ("waypoint2", "moved"),
        ("goal", "delivered"),
    ]

    for turn_number, (zone_name, situation) in enumerate(
        expected_turns, start=1
    ):
        result = engine.run_move_turn()

        assert result.turn_round_number == turn_number
        assert drone.route_index == turn_number
        assert drone.position == graph.zones_dictionary[zone_name]
        assert len(result.drone_states) == 1

        state = result.drone_states[0]
        assert state.current_location == drone.position
        assert state.current_situation == situation


def test_run_move_turn_completes_transit() -> None:
    _, graph = parser.Parser().parse_map("maps/easy/01_linear_path.txt")
    start = graph.zones_dictionary["start"]
    goal = graph.zones_dictionary["goal"]
    _, route = pathfinder.Pathfinder(graph).find_route(start, goal)

    connection = next(
        connection
        for connection in graph.get_connections("waypoint1")
        if {connection.zone_a.name, connection.zone_b.name}
        == {"waypoint1", "waypoint2"}
    )
    destination = graph.zones_dictionary["waypoint2"]

    drone = data_classes.Drone(
        drone_id=1,
        position=connection,
        transit_destination=destination,
        route=route,
        route_index=1,
    )
    engine = simulatior.SimulationEngine(graph, [drone], goal)

    result = engine.run_move_turn()

    assert drone.position == destination
    assert drone.route_index == 2
    assert drone.transit_destination is None
    assert len(result.drone_states) == 1
    assert result.drone_states[0].current_location == destination
    assert result.drone_states[0].current_situation == "moved"

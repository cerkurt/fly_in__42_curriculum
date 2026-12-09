#  run the file with 'uv run python -m pytest -s -q' from the root

from source import colors as C, data_classes, parser, pathfinder, simulator

import pytest


def test_run_move_turn_advances_one_zone() -> None:
    print(f"{C.ANSI_COLORS["yellow"]}==== Test zone advance ===={C.RESET}\n")

    _, graph = parser.Parser().parse_map("maps/easy/01_linear_path.txt")
    start = graph.zones_dictionary["start"]
    goal = graph.zones_dictionary["goal"]
    _, route = pathfinder.Pathfinder(graph).find_route(start, goal)

    drone = data_classes.Drone(drone_id=1, position=start, route=route)
    engine = simulator.SimulationEngine(graph, [drone], goal)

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
    print(
        f"{C.ANSI_COLORS["yellow"]}==== Test transit complete ===={C.RESET}\n"
    )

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
    engine = simulator.SimulationEngine(graph, [drone], goal)

    result = engine.run_move_turn()

    assert drone.position == destination
    assert drone.route_index == 2
    assert drone.transit_destination is None
    assert len(result.drone_states) == 1
    assert result.drone_states[0].current_location == destination
    assert result.drone_states[0].current_situation == "moved"


def test_head_on_movement() -> None:
    print(
        f"{C.ANSI_COLORS["yellow"]}==== Test head_on movement ===={C.RESET}\n"
    )

    _, graph = parser.Parser().parse_map("tests/test_maps/head_on.txt")
    goal = graph.zones_dictionary["goal"]

    zones = graph.zones_dictionary

    drone_1 = data_classes.Drone(
        drone_id=1,
        position=zones["A"],
        transit_destination=None,
        route=[zones["A"], zones["B"], goal],
        route_index=0,
    )

    drone_2 = data_classes.Drone(
        drone_id=2,
        position=zones["B"],
        transit_destination=None,
        route=[zones["B"], zones["A"], goal],
        route_index=0,
    )

    engine = simulator.SimulationEngine(graph, [drone_1, drone_2], goal)
    turn_result = engine.run_move_turn()

    situations = []
    for drone_state in turn_result.drone_states:
        situations.append(drone_state.current_situation)

    assert sorted(situations) == ["moved", "waiting"]


def test_head_on_deadlock() -> None:
    print(
        f"{C.ANSI_COLORS["yellow"]}==== Test head_on deadlock ===={C.RESET}\n"
    )

    _, graph = parser.Parser().parse_map(
        "tests/test_maps/head_on deadlock.txt"
    )
    goal = graph.zones_dictionary["goal"]

    zones = graph.zones_dictionary

    drone_1 = data_classes.Drone(
        drone_id=1,
        position=zones["A"],
        transit_destination=None,
        route=[zones["A"], zones["B"], goal],
        route_index=0,
    )

    drone_2 = data_classes.Drone(
        drone_id=2,
        position=zones["B"],
        transit_destination=None,
        route=[zones["B"], zones["A"], goal],
        route_index=0,
    )

    engine = simulator.SimulationEngine(graph, [drone_1, drone_2], goal)
    with pytest.raises(RuntimeError, match="No progress recorded at turn 1"):
        next(engine.run_simulation())

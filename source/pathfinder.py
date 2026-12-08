from . import data_classes, graph

import heapq


class Pathfinder:
    """Calculates the available routes and their costs on graph"""

    def __init__(self, graphic_object: graph.Graph) -> None:
        self.graph = graphic_object

    def find_route(
        self,
        start_zone: data_classes.Zone,
        end_zone: data_classes.Zone,
        excluded_object: (
            data_classes.Zone | data_classes.Connection | None
        ) = None,
    ) -> tuple[int, list[data_classes.Zone]]:
        zones_to_visit: list[tuple[int, int, str]] = [(0, 0, start_zone.name)]

        path_family_tree: dict[str, data_classes.Zone | None] = {
            start_zone.name: None,
        }

        best_score_by_zone: dict[str, tuple[int, int]] = {
            start_zone.name: (0, 0),
        }

        while len(zones_to_visit) != 0:
            zone_cost, negative_priority_count, current_zone_name = (
                heapq.heappop(zones_to_visit)
            )
            current_zone = self.graph.get_zone(current_zone_name)

            if current_zone_name == end_zone.name:
                break

            current_neighbors = self.graph.get_neighbors(current_zone_name)

            for neighbor in current_neighbors:
                if neighbor.zone_type == data_classes.ZoneType.BLOCKED:
                    continue

                if excluded_object is not None:
                    if isinstance(excluded_object, data_classes.Zone):
                        if neighbor.name == excluded_object.name:
                            continue

                    elif isinstance(excluded_object, data_classes.Connection):
                        zone_a_name = excluded_object.zone_a.name
                        zone_b_name = excluded_object.zone_b.name

                        if (
                            current_zone_name == excluded_object.zone_a.name
                            and neighbor.name == zone_b_name
                        ) or (
                            current_zone_name == excluded_object.zone_b.name
                            and neighbor.name == zone_a_name
                        ):
                            continue

                move_to_neighbor_cost = 1
                if neighbor.zone_type == data_classes.ZoneType.RESTRICTED:
                    move_to_neighbor_cost = 2

                priority_score = negative_priority_count
                if neighbor.zone_type == data_classes.ZoneType.PRIORITY:
                    priority_score -= 1

                candidate_score: tuple[int, int] = (
                    (zone_cost + move_to_neighbor_cost),
                    priority_score,
                )

                if (
                    neighbor.name not in best_score_by_zone
                    or candidate_score < best_score_by_zone[neighbor.name]
                ):
                    best_score_by_zone[neighbor.name] = candidate_score

                    if current_zone is not None:
                        path_family_tree[neighbor.name] = current_zone

                    heapq.heappush(
                        zones_to_visit,
                        (
                            candidate_score[0],
                            candidate_score[1],
                            neighbor.name,
                        ),
                    )

        if end_zone.name not in path_family_tree.keys():
            raise ValueError(
                f"Invalid route. Cannot reach the end zone named as "
                f"{end_zone.name}"
            )
        else:
            last_zone: data_classes.Zone | None = end_zone
            backtrace_path_list: list[data_classes.Zone] = []

            while last_zone is not None:
                backtrace_path_list.append(last_zone)
                last_zone = path_family_tree[last_zone.name]

        solved_route = list(reversed(backtrace_path_list))

        route_cost = best_score_by_zone[end_zone.name][0]

        return (route_cost, solved_route)

    def find_alternative_routes(
        self,
        main_route_list: list[data_classes.Zone],
        main_connection_list: list[data_classes.Connection],
    ) -> list[tuple[int, list[data_classes.Zone]]]:
        if len(main_route_list) == 0 or len(main_connection_list) == 0:
            raise ValueError(
                "There is no main route or connection list created. "
                "Cannot generate alternative routes without the main route "
                "and connections."
            )

        start_zone = main_route_list[0]
        end_zone = main_route_list[len(main_route_list) - 1]

        alternative_routes: list[tuple[int, list[data_classes.Zone]]] = []
        for zone in main_route_list:
            if zone.name not in [start_zone.name, end_zone.name]:
                try:
                    alternative_route = self.find_route(
                        start_zone, end_zone, zone
                    )
                except ValueError:
                    continue

                if alternative_route not in alternative_routes:
                    alternative_routes.append(alternative_route)

        for connection in main_connection_list:
            try:
                alternative_route = self.find_route(
                    start_zone, end_zone, connection
                )
            except ValueError:
                continue

            if alternative_route not in alternative_routes:
                alternative_routes.append(alternative_route)

        return alternative_routes

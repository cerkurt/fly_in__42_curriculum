from . import data_classes, graph

import heapq


class Pathfinder:
    """Calculates the available routes and their costs on graph"""

    def __init__(self, graphic_object: graph.Graph) -> None:
        self.graph = graphic_object

    def find_route(
        self, start_zone: data_classes.Zone, end_zone: data_classes.Zone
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

        route_cost = 0
        for zone in solved_route[1:]:
            if zone.zone_type in [
                data_classes.ZoneType.NORMAL,
                data_classes.ZoneType.PRIORITY,
            ]:
                route_cost += 1
            elif zone.zone_type == data_classes.ZoneType.RESTRICTED:
                route_cost += 2

        return (route_cost, solved_route)

    def find_alternative_routes(
        self,
        zone_list: list[data_classes.Zone],
        connection_list: list[data_classes.Connection],
        drone_count: int,
    ) -> list[list[data_classes.Zone]]:
        if len(zone_list) == 0 or len(connection_list) == 0:
            raise ValueError

        remove_index = 0
        zone_list_lenght = len(zone_list)
        while remove_index in range(zone_list_lenght - 1):
            zone_list.remove(remove_index)

            start_zone = zone_list[0]
            end_zone = zone_list[zone_list_lenght - 1]

            start_zone_drone_cap = start_zone.max_drones
            start_zone_connection_cap = self.graph.get_connections(
                start_zone.name
            )
            end_zone_drone_cap = end_zone.max_drones
            end_zone_connection_cap = self.graph.get_connections(end_zone.name)

            if start_zone_drone_cap > start_zone_connection_cap:

            route_cost, solved_path = self.find_route(start_zone, end_zone)

        raise NotImplementedError

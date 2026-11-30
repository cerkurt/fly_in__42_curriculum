from . import data_classes, graph

from collections import deque
import heapq


class Pathfinder:
    """Calculates the available routes and their costs on graph"""

    def __init__(self, graphic_object: graph.Graph) -> None:
        self.graph = graphic_object

    def find_route(
        self, start_zone: data_classes.Zone, end_zone: data_classes.Zone
    ) -> tuple[int, list[data_classes.Zone]]:
        zones_to_visit: list[tuple[int, str]] = []
        heapq.heappush(zones_to_visit, (0, start_zone.name))

        path_family_tree: dict[str, data_classes.Zone | None] = {}
        path_family_tree[start_zone.name] = None

        best_cost: dict[str, int] = {}
        best_cost[start_zone.name] = 0

        while len(zones_to_visit) != 0:
            zone_cost, current_zone_name = heapq.heappop(zones_to_visit)

            if current_zone_name == end_zone.name:
                break

            current_neighbors = self.graph.get_neighbors(current_zone_name)

            for neighbor in current_neighbors:
                if neighbor.zone_type == data_classes.ZoneType.BLOCKED:
                    continue

                if (neighbor.name not in best_cost.keys()) or (
                    zone_cost < min(best_cost.values())
                ):
                    best_cost[current_zone_name] = zone_cost
                    path_family_tree[neighbor.name] = current_zone_name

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


"""Dijkstra’da discovered_zone_names set’ine ayrıca ihtiyacın yok. best_cost 
sözlüğü zaten bir zone’u keşfedip keşfetmediğini de söylüyor. Zone’un adı 
sözlükte varsa, ona ulaşan bir rota bulmuşsun demektir.

Komşu döngüsünde de eski neighbor.name not in discovered_zone_names 
kontrolünü değiştiriyorsun. Komşuyu ilk kez gördüysen veya ona daha 
düşük cost’la ulaşabiliyorsan best_cost ve parent kaydını güncelleyip 
queue’ya eklersin. Asıl fark bu ikinci koşul."""

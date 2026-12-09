from source import (
    simulator,
    graph,
    data_classes,
)


class Scheduler:
    def name_the_routes(
        self,
        alternative_routes: list[tuple[int, list[data_classes.Zone]]],
    ) -> dict[str, list[list[data_classes.Zone]]]:
        routes = [route for _, route in alternative_routes]

        route_plans: dict[str, list[list[data_classes.Zone]]] = {"main": []}
        for index, route in enumerate(routes, start=1):
            route_plans[f"alternative_{index}"] = [route]

        if len(routes) > 1:
            route_plans["all_alternatives"] = routes

        return route_plans

    def select_best_route_plan(
        self,
        main_route: list[data_classes.Zone],
        map_graph: graph.Graph,
        drone_count: int,
        end_zone: data_classes.Zone,
        route_plans: dict[str, list[list[data_classes.Zone]]],
    ) -> list[list[data_classes.Zone]]:
        turns_by_plan: dict[str, int] = {}

        for name, alternatives in route_plans.items():
            trial = simulator.SimulationEngine(
                map_graph,
                self.create_drones_with_routes(
                    drone_count, main_route, alternatives
                ),
                end_zone,
            )
            try:
                for _ in trial.run_simulation():
                    pass
            except RuntimeError:
                continue

            turns_by_plan[name] = trial.round_counter

        if not turns_by_plan:
            raise RuntimeError("No route assignment delivered all drones.")

        best_round_count = min(turns_by_plan.values())
        for route_name, round_count in turns_by_plan.items():
            if round_count == best_round_count:
                best_route_name = route_name

        return route_plans[best_route_name]

    def create_drones_with_routes(
        self,
        drone_count: int,
        main_route: list[data_classes.Zone],
        alternative_routes: list[list[data_classes.Zone]],
    ) -> list[data_classes.Drone]:
        """Build fresh drones for a simulation."""
        drones: list[data_classes.Drone] = []
        assigned_alternative_count = 0

        for drone_id in range(1, drone_count + 1):
            assigned_route = main_route

            if drone_id % 2 == 0 and alternative_routes:
                route_index = assigned_alternative_count % len(
                    alternative_routes
                )
                assigned_route = alternative_routes[route_index]
                assigned_alternative_count += 1

            drones.append(
                data_classes.Drone(
                    drone_id=drone_id,
                    position=main_route[0],
                    route=assigned_route,
                )
            )

        return drones

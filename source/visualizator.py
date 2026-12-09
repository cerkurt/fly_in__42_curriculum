from source import simulator, data_classes, colors as C

import sys
import time


class Visualizator:
    def color_the_terminal(
        self,
        simulator_instance: simulator.SimulationEngine,
    ) -> None:
        is_color = sys.stdout.isatty()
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
                    location_name = location.name
                    if is_color and location.color is not None:
                        zone_color = C.ANSI_COLORS.get(
                            location.color, C.DEFAULT_COLOR
                        )
                        location_name = f"{zone_color}{location_name}{C.RESET}"

                else:
                    location_name = (
                        f"{location.zone_a.name}-{location.zone_b.name}"
                    )

                turn_moves.append(f"D{drone.drone_id}-{location_name}")

            print(" ".join(turn_moves), flush=True)
            time.sleep(0.42)

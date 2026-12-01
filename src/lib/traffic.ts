export type Route = { offset: number; length: number; entry: number; exit: number };
export type Vehicle = { route: number; pose: number; speed: number; laps: number; parked: number };

// Baked lane order: L 265 outbound/return, residential approach, K 8043 outbound/return.
export const carsPerLane = [14, 14, 1, 8, 8] as const;
const cruiseMetresPerSecond = [7.1, 7.1, 4.4, 6.6, 7.0];
const stagger = [0.12, -0.21, 0.18, -0.09, -0.23, 0.14, 0.03];

export function vehicleOpacity(lane: number, pose: number, length: number, step: number) {
  // The K 8043 terminates at the L 265. Fade on the approach while both car bodies
  // still clear either through lane, including their roofs in the oblique projection.
  const junctionSetback = 13; // metres from the shared endpoint
  const fromStart = pose * step - (lane === 4 ? junctionSetback : 0);
  const fromEnd = (length - 1 - pose) * step - (lane === 3 ? junctionSetback : 0);
  return Math.max(0, Math.min(1, fromStart / 7, fromEnd / 7));
}

// Distances along a lane are measured in baked poses. Opposing directions have separate lanes.
export class Traffic {
  readonly cars: Vehicle[];
  private readonly leaders: number[] = [];
  private readonly previous: Float64Array;
  private owner: number | null = null;
  private queue = new Set<number>();
  constructor(
    private readonly routes: Route[],
    private readonly step: number,
  ) {
    this.cars = routes.flatMap((route, lane) => {
      const count = carsPerLane[lane];
      const firstId = this.leaders.length;
      const firstPose =
        route.entry < 0 ? route.length / (2 * count) : route.entry - (lane + 1) * 7 - 48;
      return Array.from({ length: count }, (_, i) => {
        // Cars cannot overtake. The next car in this lane stays the leader across wraps.
        this.leaders.push(firstId + ((i + 1) % count));
        // Keep the first arrival at each stop line, vary the gaps between subsequent cars.
        const offset = i === 0 ? 0 : i + stagger[(i + lane) % stagger.length];
        return {
          route: lane,
          pose: (firstPose + route.length + (offset * route.length) / count) % route.length,
          speed: cruiseMetresPerSecond[lane] / step,
          laps: 0,
          parked: 0,
        };
      });
    });
    this.previous = new Float64Array(this.cars.length);
  }

  advance(seconds: number) {
    const dt = Math.min(Math.max(0, seconds), 0.15);
    if (!dt) return;
    if (this.owner !== null) {
      const car = this.cars[this.owner];
      if (car.pose > this.routes[car.route].exit + 2.5 / this.step) this.owner = null;
    }
    for (const [id, car] of this.cars.entries()) {
      this.previous[id] = car.pose;
      const { entry } = this.routes[car.route];
      if (car.pose <= entry && car.pose + car.speed * dt >= entry && this.owner !== id) {
        this.queue.add(id);
      }
    }
    if (this.owner === null) {
      this.owner = this.queue.values().next().value ?? null;
      if (this.owner !== null) this.queue.delete(this.owner);
    }
    for (const [id, car] of this.cars.entries()) {
      const route = this.routes[car.route];
      if (car.parked > 0) {
        car.parked = Math.max(0, car.parked - dt);
        continue;
      }
      let advance = car.speed * dt;
      if (id !== this.owner && car.pose <= route.entry)
        advance = Math.min(advance, route.entry - car.pose);
      const leader = this.leaders[id];
      if (leader !== id) {
        const ahead = (this.previous[leader] - car.pose + route.length) % route.length;
        advance = Math.min(advance, Math.max(0, ahead - 7 / this.step));
      }
      car.pose += advance;
      if (car.pose >= route.length) {
        car.pose -= route.length;
        car.laps++;
        // Leave the residential approach quiet between local trips.
        if (car.route === 2) {
          car.pose = 0;
          car.parked = 90;
        }
      }
    }
  }
}

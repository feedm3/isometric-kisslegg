export type Route = { offset: number; length: number; entry: number; exit: number };
export type Vehicle = { route: number; pose: number; speed: number; laps: number; parked: number };

// Distances along a lane are measured in baked poses. Opposing directions have separate lanes.
export class Traffic {
  readonly cars: Vehicle[];
  private owner: number | null = null;
  private queue = new Set<number>();
  constructor(
    private readonly routes: Route[],
    private readonly step: number,
  ) {
    this.cars = routes.flatMap((route, lane) => {
      const count = lane === 2 ? 1 : lane < 2 ? 5 : 3;
      const firstPose =
        route.entry < 0 ? route.length / (2 * count) : route.entry - (lane + 1) * 7 - 48;
      return Array.from({ length: count }, (_, i) => ({
        route: lane,
        // Three approaches arrive together shortly after opening the map.
        pose: (firstPose + route.length + (i * route.length) / count) % route.length,
        speed: (lane === 2 ? 4.4 : 7.1) / step,
        laps: 0,
        parked: 0,
      }));
    });
  }

  advance(seconds: number) {
    const dt = Math.min(Math.max(0, seconds), 0.15);
    if (!dt) return;
    if (this.owner !== null) {
      const car = this.cars[this.owner];
      if (car.pose > this.routes[car.route].exit + 2.5 / this.step) this.owner = null;
    }
    const previous = this.cars.map((car) => car.pose);
    for (const [id, car] of this.cars.entries()) {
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
      for (const [otherId, other] of this.cars.entries()) {
        if (other.route !== car.route || otherId === id) continue;
        const ahead = (previous[otherId] - previous[id] + route.length) % route.length;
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

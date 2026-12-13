"""Original metre-scale sailplanes, with paint details from the club photographs."""

import itertools
import math


def model(
    name,
    registration,
    span,
    length,
    height,
    seats,
    *,
    classic=False,
    fuselage=None,
    wheel_radius=0.26,
):
    twin = name == "Twin Astir II Acro"
    hull = "#f3b936" if classic else "#f5f4e9"
    shade = "#d59624" if classic else "#c0cec9"
    blue = "#365a87"
    red = "#ba4837"
    vertices, faces, indices = [], [], {}
    tailplane_z = 1.07 if classic else 2.33
    fin_base, fin_rise = 1, 1.28
    outline_top = max(fin_base + fin_rise, tailplane_z + 0.06)
    cabin_base, canopy_top = 0.35, 1.60
    hull_width_scale = fuselage[0] / 1.12 if fuselage else 1
    body_scale = (
        fuselage[1] / (canopy_top - cabin_base) if fuselage else height / outline_top
    )
    tail_scale = (height - canopy_top * body_scale) / (outline_top - canopy_top)

    def face(color, *points, surface=None, wheel=False):
        ids = []
        for x, y, z in points:
            if not wheel:
                # Meet the DG's measured cabin height with a continuous
                # transition to the measured overall height at the tail.
                z = (
                    min(z, canopy_top) * body_scale
                    + max(0, z - canopy_top) * tail_scale
                )
            key = (round(x, 3), round(y, 3), round(z, 3))
            if key not in indices:
                indices[key] = len(vertices)
                vertices.append(key)
            ids.append(indices[key])
        faces.append([color, ids, surface] if surface else [color, ids])

    def loft(stations, colors):
        rings = []
        for x, width, mid, depth in stations:
            rings.append(
                [
                    (
                        x,
                        width * hull_width_scale * math.cos(i * math.tau / 12),
                        mid + depth * math.sin(i * math.tau / 12),
                    )
                    for i in range(12)
                ]
            )
        for k, (a, b) in enumerate(itertools.pairwise(rings)):
            for i in range(12):
                j = (i + 1) % 12
                face(colors(k, i), b[i], b[j], a[j], a[i], surface=True)

    nose = length * 0.39
    tail = nose - length + 0.16  # The rear edge of the elevator defines the length.
    loft(
        [
            (nose, 0.015, 0.77, 0.018),
            (nose - 0.08, 0.17, 0.77, 0.17),
            (nose - 0.28, 0.34, 0.78, 0.32),
            (nose - 1.0, 0.51, 0.83, 0.46),
            (0.65, 0.56, 0.86, 0.86 - cabin_base),
            (-0.45, 0.49, 0.85, 0.45),
            (-1.6, 0.32, 0.91, 0.30),
            (-2.62, 0.25, 0.95, 0.24),
            (tail + 0.65, 0.13, 1.01, 0.15),
            (tail, 0.06, 1.05, 0.08),
        ],
        lambda k, i: (
            (blue if i < 6 else "#2b466a")
            if classic and k < 3
            else ((hull, "#ffcb52" if classic else "#fffdf3", hull, shade)[(i // 3)])
        ),
    )
    # A two-bay greenhouse on the trainers and a single long bubble on the DG.
    rear = -0.38 if seats == 2 else 0.65
    front = nose - 0.55
    stations = [
        (front, 0.07, 1.08, 0.04),
        (front - 0.45, 0.43, 1.15, 0.28),
        ((front + rear) / 2, 0.48, 1.17, canopy_top - 1.17),
        (rear + 0.26, 0.43, 1.16, 0.33),
        (rear, 0.12, 1.12, 0.10),
    ]
    loft(
        stations,
        lambda k, i: [
            "#6e98aa",
            "#9bbdcc",
            "#c5d9d8",
            "#8eafbe",
            "#678698",
            "#54758a",
            "#475e6c",
            "#475e6c",
            "#475e6c",
            "#475e6c",
            "#475e6c",
            "#475e6c",
        ][i],
    )
    # Small shapes read as occupants through the tinted bubble. Follow the
    # upper glazing rather than placing an opaque sphere outside the cockpit.
    for fraction in [0.36, 0.74] if seats == 2 else [0.53]:
        centre = front + (rear - front) * fraction
        points = []
        for i in range(12):
            angle = math.tau * i / 12
            x = centre + 0.21 * math.cos(angle)
            y = 0.17 * math.sin(angle)
            a, b = next(
                (a, b) for a, b in itertools.pairwise(stations) if b[0] <= x <= a[0]
            )
            f = (x - a[0]) / (b[0] - a[0])
            w, z, h = [a[j] + (b[j] - a[j]) * f for j in (1, 2, 3)]
            points.append(
                (
                    x,
                    y * hull_width_scale,
                    z + h * math.sqrt(max(0, 1 - (y / w) ** 2)) + 0.008,
                )
            )
        face("#79949a", *points)
    if seats == 2:
        x, w, z, h = stations[2]
        loft(
            [(x - 0.04, w + 0.009, z, h + 0.012), (x + 0.04, w + 0.009, z, h + 0.012)],
            lambda k, i: hull,
        )

    def sides(sign):
        half = span / 2
        wing_z = 1.08 if classic else 0.94
        # The K13's forward sweep and the modern tapered planforms read even at overview zoom.
        sections = [
            (0, 0.45, 1.68, 0),
            (0.5, 0.53 if classic else 0.11, 1.28, 0.14),
            (0.89, 0.68 if classic else -0.41, 0.69, 0.32),
            (1, 0.62 if classic else -0.65, 0.26, 0.4),
        ]

        cuts = sorted(
            {0, 0.5, 0.55, 0.88, 0.89, 1}
            | ({0.91} if classic else {0.80, 0.83, 0.85, 0.89})
        )

        def surface(u, v, under=False):
            inner, outer = next(
                (p, q) for p, q in itertools.pairwise(sections) if p[0] <= u <= q[0]
            )
            t = (u - inner[0]) / (outer[0] - inner[0])
            lead, chord, rise = [
                inner[i] + (outer[i] - inner[i]) * t for i in (1, 2, 3)
            ]
            ridge = -0.07 if under else 0.10
            foil = (
                ridge * v / 0.3
                if v <= 0.3
                else ridge + (-0.025 - ridge) * (v - 0.3) / 0.7
            )
            return (lead - chord * v, sign * u * half, wing_z + rise + foil)

        # Split the wing surface at each paint boundary so both tips retain
        # their markings on a bank, including when the underside comes into view.
        for a, b in itertools.pairwise(cuts):
            tip = classic and a >= 0.91
            stripes = (
                not classic and not twin and (0.80 <= a < 0.83 or 0.85 <= a < 0.89)
            )
            for under in (True, False):
                chords = (0, 0.3, 1) if under else (0, 0.3, 0.76, 0.78, 1)
                for i, j in itertools.pairwise(chords):
                    color = shade if under else hull
                    if tip:
                        color = blue
                    elif stripes:
                        color = "#ee9b27"
                    elif not under and i == 0.76 and 0.55 <= a < 0.88:
                        color = "#ad852f" if classic else "#abb9b8"
                    panel = [
                        surface(a, i, under),
                        surface(b, i, under),
                        surface(b, j, under),
                        surface(a, j, under),
                    ]
                    if (sign < 0) != under:
                        panel.reverse()
                    face(color, *panel, surface=True)
        face(
            hull,
            (tail + 0.94, 0, tailplane_z),
            (tail + 0.48, sign * 1.52, tailplane_z + 0.06),
            (tail - 0.04, sign * 1.52, tailplane_z + 0.04),
            (tail - 0.16, 0, tailplane_z),
        )
        # A tapered fin and rudder, with the Twin's four red bars.
        for bottom, top, color in (
            [
                (0, 0.24, hull),
                (0.24, 0.35, red),
                (0.35, 0.44, hull),
                (0.44, 0.55, red),
                (0.55, 0.76, hull),
                (0.76, 0.84, red),
                (0.84, 0.9, hull),
                (0.9, 1, red),
            ]
            if twin
            else [(0, 1, blue if classic else hull)]
        ):

            def fin(h, trailing):
                x = tail + 0.06 - 0.14 * h if trailing else tail + 1.24 - 0.66 * h
                return (x, sign * 0.066, fin_base + h * fin_rise)

            face(
                color,
                fin(bottom, False),
                fin(top, False),
                fin(top, True),
                fin(bottom, True),
            )
        if classic:
            face(
                hull,
                (tail + 0.63, sign * 0.075, 2.18),
                (tail + 0.31, sign * 0.075, 2.18),
                (tail + 0.28, sign * 0.075, 1.12),
                (tail + 1.18, sign * 0.075, 1.12),
            )
        else:
            for j, color in enumerate(("#cead48", red, "#363938")):
                z = 1.84 + j * 0.052
                face(
                    color,
                    (tail + 0.5, sign * 0.075, z),
                    (tail + 0.8, sign * 0.075, z),
                    (tail + 0.8, sign * 0.075, z + 0.052),
                    (tail + 0.5, sign * 0.075, z + 0.052),
                )
        # The lettering is depth-sorted with the boom. Read nose-to-tail on
        # the port side and tail-to-nose on starboard.
        a, b = (-1.72, -3.56) if sign > 0 else (-3.56, -1.72)

        def label_point(x, z):
            return (x, sign * (0.33 + (x + 1.6) * 0.048) * hull_width_scale, z)

        face(
            "#304967",
            label_point(a, 1.04),
            label_point(b, 1.04),
            label_point(a, 0.79),
            surface=registration,
        )

    for sign in (-1, 1):
        sides(sign)

    # Mainwheel, with two sidewalls and a rounded tyre.
    rings = [
        [
            (
                0.12 + wheel_radius * math.cos(i * math.tau / 12),
                side,
                wheel_radius * (1 + math.sin(i * math.tau / 12)),
            )
            for i in range(12)
        ]
        for side in (-0.11, 0.11)
    ]
    for ring in rings:
        face("#414846", *ring, wheel=True)
    for i in range(12):
        j = (i + 1) % 12
        face("#333d3b", rings[0][i], rings[0][j], rings[1][j], rings[1][i], wheel=True)
    return {"name": name, "vertices": vertices, "faces": faces}


def fleet():
    return [
        model("ASK 13", "D-0806", 16, 8.18, 1.45, 2, classic=True),
        model(
            "DG 300",
            "D-1000",
            15,
            6.8,
            1.39,
            1,
            fuselage=(0.63, 0.81),
            wheel_radius=0.181,
        ),
        model("Twin Astir II Acro", "D-6445", 17.5, 8.18, 1.55, 2),
    ]

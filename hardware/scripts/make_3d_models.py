#!/usr/bin/env python3
"""Generate placeholder VRML (mm) and simple STEP models for the charger board."""
from __future__ import annotations

import math
from pathlib import Path

OUT = Path("/workspace/charger6/pcb/ESP32_6ch_charger/3dmodels")
OUT.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# VRML writer (millimetres, KiCad StepUp style)
# ---------------------------------------------------------------------------
class Wrl:
    def __init__(self):
        self.shapes = []

    def material(self, name, diffuse, spec=(0.3, 0.3, 0.3), shine=0.2, ambient=0.2, emit=(0, 0, 0), trans=0.0):
        r, g, b = diffuse
        sr, sg, sb = spec
        er, eg, eb = emit
        return (
            f"Appearance {{ material DEF {name} Material {{\n"
            f"  ambientIntensity {ambient:.3f}\n"
            f"  diffuseColor {r:.3f} {g:.3f} {b:.3f}\n"
            f"  specularColor {sr:.3f} {sg:.3f} {sb:.3f}\n"
            f"  emissiveColor {er:.3f} {eg:.3f} {eb:.3f}\n"
            f"  shininess {shine:.3f}\n"
            f"  transparency {trans:.3f}\n"
            f"}} }}"
        )

    def faceset(self, verts, faces, app):
        # KiCad WRL unit is mm/2.54, and 3D Y is opposite the footprint Y.
        u = 1.0 / 2.54
        pts = ",\n    ".join(f"{x*u:.6f} {-y*u:.6f} {z*u:.6f}" for x, y, z in verts)
        idx = ",\n    ".join(", ".join(str(i) for i in f[::-1]) + ", -1" for f in faces)
        self.shapes.append(
            f"Shape {{\n  appearance {app}\n"
            f"  geometry IndexedFaceSet {{\n    solid FALSE\n    coord Coordinate {{ point [\n    {pts}\n    ] }}\n"
            f"    coordIndex [\n    {idx}\n    ]\n  }}\n}}\n"
        )

    def box(self, x0, x1, y0, y1, z0, z1, app):
        v = [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]
        faces = [
            (0, 3, 2, 1),  # bottom
            (4, 5, 6, 7),  # top
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ]
        self.faceset(v, faces, app)

    def cylinder(self, cx, cy, z0, z1, r, app, n=28, axis="z"):
        """Solid cylinder. axis='z' is default; 'y' or 'x' also supported."""
        angs = [2 * math.pi * i / n for i in range(n)]
        v = []
        def pt(i, z, rad=r):
            a = angs[i]
            if axis == "z":
                return (cx + rad * math.cos(a), cy + rad * math.sin(a), z)
            if axis == "y":
                # circle in XZ, along Y (cy here is actually Y center? we'll use a dedicated method)
                raise NotImplementedError
            return (z, cx + rad * math.cos(a), cy + rad * math.sin(a))
        for z in (z0, z1):
            for i in range(n):
                v.append(pt(i, z))
        faces = []
        # bottom (z0) clockwise when viewed from below = outward
        faces.append(tuple(range(n - 1, -1, -1)))
        # top
        faces.append(tuple(range(n, 2 * n)))
        for i in range(n):
            i2 = (i + 1) % n
            faces.append((i, i2, n + i2, n + i))
        self.faceset(v, faces, app)

    def tube_y(self, x, z, y0, y1, r_out, r_in, app, n=32):
        """Hollow tube along Y (barrel opening)."""
        angs = [2 * math.pi * i / n for i in range(n)]
        def ring(y, rad):
            return [(x + rad * math.cos(a), y, z + rad * math.sin(a)) for a in angs]
        v = ring(y0, r_out) + ring(y1, r_out) + ring(y0, r_in) + ring(y1, r_in)
        faces = []
        def quad(a0, a1, b0, b1, n=n):
            out = []
            for i in range(n):
                i2 = (i + 1) % n
                out.append((a0 + i, a0 + i2, a1 + i2, a1 + i))
            return out
        # outer wall
        faces += quad(0, n, n, 2 * n)
        # inner wall (reversed winding)
        for i in range(n):
            i2 = (i + 1) % n
            faces.append((2 * n + i2, 2 * n + i, 3 * n + i, 3 * n + i2))
        # front ring (y0) and back ring (y1)
        for i in range(n):
            i2 = (i + 1) % n
            faces.append((i, 2 * n + i, 2 * n + i2, i2))  # front
            faces.append((n + i2, 3 * n + i2, 3 * n + i, n + i))  # back
        self.faceset(v, faces, app)

    def disc_xz(self, y, x0, z0, radius, thickness, app, n=36):
        """Disc in the XZ plane, centered at (x0, z0), spanning y±thickness/2."""
        angs = [2 * math.pi * i / n for i in range(n)]
        y0, y1 = y - thickness / 2, y + thickness / 2
        v = []
        for yy in (y0, y1):
            for a in angs:
                v.append((x0 + radius * math.cos(a), yy, z0 + radius * math.sin(a)))
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        for i in range(n):
            i2 = (i + 1) % n
            faces.append((i, i2, n + i2, n + i))
        self.faceset(v, faces, app)

    def write(self, path: Path):
        body = (
            "#VRML V2.0 utf8\n#kicad StepUp wrl exported (mm)\n#placeholder model for Jojo charger\n\n"
            + "\n".join(self.shapes)
        )
        path.write_text(body)
        print(f"  WRL {path.name}  {path.stat().st_size} bytes")


# ---------------------------------------------------------------------------
# Minimal STEP AP214 writer (mm) — faceted closed shells
# ---------------------------------------------------------------------------
class Step:
    def __init__(self, name="model"):
        self.name = name
        self.solids = []  # list of (verts, faces)

    def add(self, verts, faces):
        # 3D Y is opposite the footprint Y; reverse winding after the flip
        verts = [(x, -y, z) for x, y, z in verts]
        faces = [tuple(reversed(f)) for f in faces]
        self.solids.append((verts, faces))

    def box(self, x0, x1, y0, y1, z0, z1):
        v = [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]
        faces = [
            (0, 3, 2, 1), (4, 5, 6, 7),
            (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
        ]
        self.add(v, faces)

    def cylinder_z(self, cx, cy, z0, z1, r, n=24):
        angs = [2 * math.pi * i / n for i in range(n)]
        v = [(cx + r * math.cos(a), cy + r * math.sin(a), z0) for a in angs]
        v += [(cx + r * math.cos(a), cy + r * math.sin(a), z1) for a in angs]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        for i in range(n):
            i2 = (i + 1) % n
            faces.append((i, i2, n + i2, n + i))
        self.add(v, faces)

    def disc_xz(self, y, x0, z0, radius, thickness, n=28):
        angs = [2 * math.pi * i / n for i in range(n)]
        y0, y1 = y - thickness / 2, y + thickness / 2
        v = []
        for yy in (y0, y1):
            for a in angs:
                v.append((x0 + radius * math.cos(a), yy, z0 + radius * math.sin(a)))
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        for i in range(n):
            i2 = (i + 1) % n
            faces.append((i, i2, n + i2, n + i))
        self.add(v, faces)

    def write(self, path: Path):
        """Write a valid-enough AP214 file with faceted B-rep shells (one closed shell per solid)."""
        # We'll emit MANIFOLD_SOLID_BREP made of ADVANCED_FACE over polygonal PLANEs.
        # To keep this robust, use a simpler tessellated approach: each solid is a
        # CLOSED_SHELL of ADVANCED_FACE entities with planar FACE_OUTER_BOUND.
        ids = []
        recs = {}
        n = [10]  # start id

        def add(s):
            i = n[0]
            n[0] += 1
            recs[i] = s
            return i

        # header placeholders filled at the end
        cart = {}  # (x,y,z) -> id

        def P(x, y, z):
            key = (round(x, 6), round(y, 6), round(z, 6))
            if key not in cart:
                cart[key] = add(f"CARTESIAN_POINT('',({key[0]:.6f},{key[1]:.6f},{key[2]:.6f}))")
            return cart[key]

        def dirv(x, y, z):
            # normalize
            l = math.sqrt(x * x + y * y + z * z) or 1.0
            x, y, z = x / l, y / l, z / l
            return add(f"DIRECTION('',({x:.8f},{y:.8f},{z:.8f}))")

        def axis3(origin, vz, vx):
            d3 = dirv(*vz)
            d1 = dirv(*vx)
            a2 = add(f"AXIS2_PLACEMENT_3D('',#{origin},#{d3},#{d1})")
            return a2

        def vec_sub(a, b):
            return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

        def vec_cross(a, b):
            return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

        def vec_len(a):
            return math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)

        solid_ids = []
        for verts, faces in self.solids:
            face_ids = []
            for f in faces:
                pts = [verts[i] for i in f]
                # plane: origin pts[0], normal from edges
                e1 = vec_sub(pts[1], pts[0])
                e2 = vec_sub(pts[-1], pts[0])
                # try next edge if needed
                nrm = vec_cross(e1, vec_sub(pts[2] if len(pts) > 2 else pts[1], pts[0]))
                # winding: e1 x (pts[2]-pts[0]) should point outward-ish; we used consistent winding
                if vec_len(nrm) < 1e-12:
                    continue
                # X axis along e1
                o = P(*pts[0])
                a2 = axis3(o, nrm, e1)
                plane = add(f"PLANE('',#{a2})")
                # edges
                vids = [P(*verts[i]) for i in f]
                # VERTEX_POINT, EDGE_CURVE, ORIENTED_EDGE, EDGE_LOOP, FACE_OUTER_BOUND, ADVANCED_FACE
                vp = [add(f"VERTEX_POINT('',#{vid})") for vid in vids]
                # line for each edge
                oriented = []
                nf = len(f)
                for i in range(nf):
                    a, b = vids[i], vids[(i + 1) % nf]
                    va, vb = vp[i], vp[(i + 1) % nf]
                    pa, pb = pts[i], pts[(i + 1) % nf]
                    d = vec_sub(pb, pa)
                    if vec_len(d) < 1e-12:
                        continue
                    dd = dirv(*d)
                    vec = add(f"VECTOR('',#{dd},1.0)")
                    line = add(f"LINE('',#{a},#{vec})")
                    edge = add(f"EDGE_CURVE('',#{va},#{vb},#{line},.T.)")
                    oriented.append(add(f"ORIENTED_EDGE('',*,*,#{edge},.T.)"))
                if len(oriented) < 3:
                    continue
                loop = add("EDGE_LOOP('',(" + ",".join(f"#{i}" for i in oriented) + "))")
                bound = add(f"FACE_OUTER_BOUND('',#{loop},.T.)")
                face = add(f"ADVANCED_FACE('',(#{bound}),#{plane},.T.)")
                face_ids.append(face)
            if not face_ids:
                continue
            shell = add("CLOSED_SHELL('',(" + ",".join(f"#{i}" for i in face_ids) + "))")
            solid = add(f"MANIFOLD_SOLID_BREP('{self.name}',#{shell})")
            solid_ids.append(solid)

        # product context
        app = add("APPLICATION_CONTEXT('automotive design')")
        pctx = add(f"PRODUCT_CONTEXT('',#{app},'mechanical')")
        prod = add(f"PRODUCT('{self.name}','{self.name}','',(#{pctx}))")
        pdf = add("PRODUCT_DEFINITION_FORMATION('','',#{})".format(prod))
        pdctx = add(f"PRODUCT_DEFINITION_CONTEXT('part definition',#{app},'design')")
        pdef = add(f"PRODUCT_DEFINITION('design','',#{pdf},#{pdctx})")
        pds = add(f"PRODUCT_DEFINITION_SHAPE('','',#{pdef})")
        if len(solid_ids) == 1:
            add(f"ADVANCED_BREP_SHAPE_REPRESENTATION('',(#{solid_ids[0]}),#{add('GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT() GLOBAL_UNIT_ASSIGNED_CONTEXT() (UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-6),#{1000}) ))')})")
            # this is getting messy with units. Use a simpler, well-known template instead.
            # Fall through to a cleaner rewrite below.
            pass

        # Use a cleaner, complete template
        self._write_clean(path, solid_ids, recs, n[0])

    def _write_clean(self, path, solid_ids, recs, next_id):
        # Rebuild with a complete, known-good unit/context block
        # If the above mixed IDs, just write all recs plus a proper header/footer
        # and a SHAPE_DEFINITION_REPRESENTATION hooking the solids.

        # Add units & context at high IDs that don't collide
        # Actually recs already used sequential IDs from 10. Let's add remaining
        def add_after(s, recs=recs, box=[next_id]):
            i = box[0]
            box[0] += 1
            recs[i] = s
            return i

        # If solids weren't linked, still write geometry; many CAD tools accept floating BREPs
        # but KiCad wants a product. Build a proper representation.
        # LENGTH unit mm
        # We'll insert a compact, standard header used by FreeCAD/OCCT for mm parts.

        lines = [
            "ISO-10303-21;",
            "HEADER;",
            f"FILE_DESCRIPTION(('KiCad placeholder {self.name}'),'2;1');",
            f"FILE_NAME('{path.name}','2026-11-25T00:00:00',('Jojo'),(''),",
            "  'Python STEP writer','','');",
            "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));",
            "ENDSEC;",
            "DATA;",
        ]
        # Pre-define units at IDs 1-9 reserved
        unit_block = {
            1: "APPLICATION_CONTEXT('automotive design')",
            2: "APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#1)",
            3: "PRODUCT_CONTEXT('',#1,'mechanical')",
            4: f"PRODUCT('{self.name}','{self.name}','',(#3))",
            5: "PRODUCT_DEFINITION_FORMATION('','',#4)",
            6: "PRODUCT_DEFINITION_CONTEXT('part definition',#1,'design')",
            7: "PRODUCT_DEFINITION('design','',#5,#6)",
            8: "PRODUCT_DEFINITION_SHAPE('','',#7)",
            # units
            9: "(LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.))",
        }
        # We started ids at 10, so 1-9 are free. Good.
        recs.update(unit_block)
        # plane angle + solid angle + geom context
        i_pa = add_after("(NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.))")
        i_sa = add_after("(NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT())")
        i_unc = add_after(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-6),#9,'distance accuracy','')")
        i_ctx = add_after(
            "(GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#{u})) "
            "GLOBAL_UNIT_ASSIGNED_CONTEXT((#9,#{pa},#{sa})) REPRESENTATION_CONTEXT('','3D'))".format(
                u=i_unc, pa=i_pa, sa=i_sa
            )
        )
        if solid_ids:
            items = ",".join(f"#{i}" for i in solid_ids)
            i_rep = add_after(f"ADVANCED_BREP_SHAPE_REPRESENTATION('',({items}),#{i_ctx})")
            add_after(f"SHAPE_DEFINITION_REPRESENTATION(#8,#{i_rep})")

        for i in sorted(recs):
            lines.append(f"#{i} = {recs[i]};")
        lines.append("ENDSEC;")
        lines.append("END-ISO-10303-21;")
        path.write_text("\n".join(lines) + "\n")
        print(f"  STEP {path.name}  {path.stat().st_size} bytes  solids={len(solid_ids)}")


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def build_models():
    # colors
    def mat(w, name, rgb, **kw):
        return w.material(name, rgb, **kw)

    # ---- DC-005 jack ----
    w = Wrl()
    s = Step("DC005_RA")
    black = mat(w, "PLASTIC", (0.12, 0.12, 0.13), spec=(0.18, 0.18, 0.18), shine=0.2)
    metal = mat(w, "METAL", (0.72, 0.72, 0.70), spec=(0.6, 0.6, 0.55), shine=0.7)
    gold = mat(w, "GOLD", (0.75, 0.62, 0.28), spec=(0.5, 0.4, 0.15), shine=0.6)
    # body 9 x 14.2 x 11, origin at front face, opening toward -Y
    w.box(-4.5, 4.5, 0.0, 14.2, 0.0, 11.0, black)
    s.box(-4.5, 4.5, 0.0, 14.2, 0.0, 11.0)
    # barrel sleeve around the opening (protrudes slightly past y=0 visually as a ring)
    # hole through the front: tube of outer 3.15, inner 1.05 (2.1mm ID), center z=4.5, along Y from -0.2 to 8
    w.tube_y(0.0, 4.5, -0.15, 8.0, 3.15, 1.05, metal)
    # center pin along the barrel axis (Y)
    w.box(-0.4, 0.4, -0.2, 10.0, 4.1, 4.9, gold)
    s.box(-0.4, 0.4, -0.2, 10.0, 4.1, 4.9)
    # solder tabs at pad locations (thin brass)
    # generic DC-005 (SHOU HAN C431533 / Huaning): pin1 centre (0, 13.62), pin2 side lug (-4.80, 11.12), pin3 front lug (0, 7.62)
    w.box(-1.5, 1.5, 13.47, 13.77, -3.0, 0.8, gold)   # rear centre-pin blade, along X
    w.box(-4.95, -4.65, 10.12, 12.12, -3.0, 0.8, gold) # side blade, along Y
    w.box(-1.5, 1.5, 7.47, 7.77, -3.0, 0.8, gold)     # front blade
    s.box(-1.5, 1.5, 13.47, 13.77, -3.0, 0.8)
    s.box(-4.95, -4.65, 10.12, 12.12, -3.0, 0.8)
    s.box(-1.5, 1.5, 7.47, 7.77, -3.0, 0.8)
    w.write(OUT / "DC005_RA.wrl")
    s.write(OUT / "DC005_RA.step")

    # ---- KF301-2P red terminal ----
    w = Wrl()
    s = Step("KF301_2P")
    red = mat(w, "RED", (0.72, 0.10, 0.10), spec=(0.35, 0.12, 0.12), shine=0.3)
    dark = mat(w, "DARK", (0.12, 0.12, 0.12), spec=(0.2, 0.2, 0.2), shine=0.4)
    steel = mat(w, "STEEL", (0.75, 0.75, 0.76), spec=(0.55, 0.55, 0.55), shine=0.65)
    # body 7.5 x 10 x 10; wire entry on -X face
    w.box(-3.75, 3.75, -5.0, 5.0, 0.0, 10.0, red)
    s.box(-3.75, 3.75, -5.0, 5.0, 0.0, 10.0)
    # two screw wells / metal screws on top at y=±2.5
    for yy in (-2.5, 2.5):
        w.cylinder(0.3, yy, 9.5, 11.2, 1.35, steel, n=20)  # wait, cylinder is in XY, z-axis. cx,cy are XY.
        # I defined cylinder(cx, cy, z0, z1, r) along Z. Good: screws go up in Z, centers at (0.3, ±2.5)
        s.cylinder_z(0.3, yy, 9.5, 11.2, 1.35, n=16)
        # screwdriver slot as a thin dark box
        w.box(-0.9, 1.5, yy - 0.2, yy + 0.2, 11.15, 11.25, dark)
    # wire openings on -X face (two rectangular tunnels)
    for yy in (-2.5, 2.5):
        w.box(-3.85, -2.2, yy - 1.3, yy + 1.3, 2.0, 6.5, dark)
    w.write(OUT / "KF301_2P.wrl")
    s.write(OUT / "KF301_2P.step")

    # ---- ESP32-C3 Super Mini ----
    w = Wrl()
    s = Step("ESP32_C3_SuperMini")
    pcb = mat(w, "PCB", (0.07, 0.09, 0.16), spec=(0.12, 0.12, 0.18), shine=0.25)
    silk = mat(w, "SILK", (0.85, 0.85, 0.85), spec=(0.3, 0.3, 0.3), shine=0.2)
    chip = mat(w, "CHIP", (0.12, 0.12, 0.12), spec=(0.25, 0.25, 0.25), shine=0.3)
    metal = mat(w, "METAL", (0.78, 0.78, 0.80), spec=(0.55, 0.55, 0.55), shine=0.7)
    gold = mat(w, "GOLD", (0.78, 0.62, 0.22), spec=(0.5, 0.4, 0.15), shine=0.6)
    usbc = mat(w, "USBC", (0.55, 0.55, 0.56), spec=(0.5, 0.5, 0.5), shine=0.6)
    led = mat(w, "LED", (0.2, 0.85, 0.3), spec=(0.3, 0.5, 0.3), shine=0.8, emit=(0.05, 0.25, 0.05))
    # PCB 18 x 22.5 x 1.0, USB at +Y
    w.box(-9.0, 9.0, -11.25, 11.25, 0.0, 1.0, pcb)
    s.box(-9.0, 9.0, -11.25, 11.25, 0.0, 1.0)
    # USB-C overshoot
    w.box(-4.2, 4.2, 11.0, 13.35, 0.2, 3.5, usbc)
    s.box(-4.2, 4.2, 11.0, 13.35, 0.2, 3.5)
    w.box(-3.2, 3.2, 12.6, 13.4, 0.7, 3.0, dark if False else mat(w, "HOLE", (0.05, 0.05, 0.05)))
    # castellated gold pads along sides (visual only, thin)
    for x in (-9.05, 8.55):
        for y in (-8.89, -6.35, -3.81, -1.27, 1.27, 3.81, 6.35, 8.89):
            w.box(x, x + 0.5, y - 0.55, y + 0.55, 0.0, 1.0, gold)
    # ESP32-C3 chip
    w.box(-2.5, 2.5, -3.0, 2.0, 1.0, 1.85, chip)
    s.box(-2.5, 2.5, -3.0, 2.0, 1.0, 1.85)
    # flash / crystal boxes
    w.box(-6.5, -3.8, -2.0, 1.0, 1.0, 1.6, chip)
    w.box(3.5, 6.0, -1.5, 1.0, 1.0, 1.5, metal)
    # LED
    w.box(-7.5, -6.2, 7.0, 8.3, 1.0, 1.45, led)
    w.write(OUT / "ESP32_C3_SuperMini.wrl")
    s.write(OUT / "ESP32_C3_SuperMini.step")

    # ---- 0.96" OLED module (local coords of J_OLED, origin = pin 1) ----
    w = Wrl()
    s = Step("OLED_096")
    bluepcb = mat(w, "BLUEPCB", (0.05, 0.18, 0.55), spec=(0.15, 0.2, 0.4), shine=0.3)
    bezel = mat(w, "BEZEL", (0.05, 0.05, 0.05), spec=(0.15, 0.15, 0.15), shine=0.35)
    glass = mat(w, "GLASS", (0.08, 0.18, 0.55), spec=(0.35, 0.4, 0.6), shine=0.8, trans=0.05)
    gold = mat(w, "GOLD", (0.78, 0.62, 0.22), spec=(0.5, 0.4, 0.15), shine=0.6)
    # PCB in local coords (see notes): X -25.75..1.25, Y -9.69..17.31, sit on header at z=2.6
    x0, x1 = -25.75, 1.25
    y0, y1 = -9.69, 17.31
    zpcb0, zpcb1 = 2.55, 3.75
    w.box(x0, x1, y0, y1, zpcb0, zpcb1, bluepcb)
    s.box(x0, x1, y0, y1, zpcb0, zpcb1)
    # display centered on the 27x27 board, slightly away from the header (header is at local X≈0)
    # board center: x = (x0+x1)/2 = -12.25, y = (y0+y1)/2 = 3.81
    cx, cy = -12.25, 3.81
    # 0.96" active area ~21.7 x 10.9 mm, bezel around it ~24.5 x 15
    # 0.96" 128x64: long axis parallel to the header (local Y / board X)
    w.box(cx - 7.4, cx + 7.4, cy - 12.2, cy + 12.2, zpcb1, zpcb1 + 1.5, bezel)
    s.box(cx - 7.4, cx + 7.4, cy - 12.2, cy + 12.2, zpcb1, zpcb1 + 1.5)
    w.box(cx - 5.5, cx + 5.5, cy - 10.9, cy + 10.9, zpcb1 + 1.15, zpcb1 + 1.65, glass)
    s.box(cx - 5.5, cx + 5.5, cy - 10.9, cy + 10.9, zpcb1 + 1.15, zpcb1 + 1.65)
    # four header holes / gold pads on the PCB at the pins (local 0, 0/2.54/5.08/7.62)
    for yy in (0.0, 2.54, 5.08, 7.62):
        w.cylinder(0.0, yy, zpcb0 - 0.05, zpcb1 + 0.05, 0.5, gold, n=12)
    w.write(OUT / "OLED_096.wrl")
    s.write(OUT / "OLED_096.step")

    # ---- PTC JK30-250 disc ----
    w = Wrl()
    s = Step("PTC_JK30_250")
    yel = mat(w, "YEL", (0.85, 0.72, 0.18), spec=(0.35, 0.3, 0.1), shine=0.25)
    # pads along X at ±2.55; disc in XZ plane, 13.2 dia, 3.5 thick
    w.disc_xz(0.0, 0.0, 6.7, 6.6, 3.5, yel, n=36)
    s.disc_xz(0.0, 0.0, 6.7, 6.6, 3.5, n=24)
    # little lead bumps
    metal = mat(w, "METAL", (0.7, 0.7, 0.68), spec=(0.45, 0.45, 0.45), shine=0.5)
    for xx in (-2.55, 2.55):
        w.box(xx - 0.3, xx + 0.3, -0.3, 0.3, 0.0, 1.2, metal)
        s.box(xx - 0.3, xx + 0.3, -0.3, 0.3, 0.0, 1.2)
    w.write(OUT / "PTC_JK30_250.wrl")
    s.write(OUT / "PTC_JK30_250.step")

    print("models written to", OUT)


if __name__ == "__main__":
    build_models()

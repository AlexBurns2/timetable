"""Dystopia, Home round 7: the metal plates' markings and the access cover (run by scene7.py inside its own namespace,
after the grille: it uses scene7's plates, plate_surface, mk, M, the barcode's frame b0, bx, by_, blen, bht).

Nothing here is on her skin. All of it is in the metal's own idiom, small, and only reads at a closer look:
  lower plate     under the barcode, its part number, engraved; right of it a data-matrix tag (the machine-readable
                  twin of the barcode), laser-marked; on its left part an access cover over the socket floor's service
                  connector (a screwed-on plate, four of the one screw)
  temple plate    the maker's mark (an invented glyph: a hexagon with a triangle in it, no letters) and the plate's serial
  cheekbone plate an inspection stamp (a ring with the inspector's number)
"""
MARK = principled('mark7', 0.075, 0.5, 0.58, spec=0.3)          # engraved / laser-marked: dark grey, matte
MRNG = np.random.default_rng(71)


def text_tris(txt, size):
    """a line of text (Blender's own font), centred, as 2D triangles (mm)"""
    cu = bpy.data.curves.new('t7', 'FONT'); cu.body = txt; cu.size = size
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 4
    ob_ = bpy.data.objects.new('t7', cu); sc.collection.objects.link(ob_)
    dg_ = bpy.context.evaluated_depsgraph_get()
    ev_ = ob_.evaluated_get(dg_); me_ = ev_.to_mesh(); me_.calc_loop_triangles()
    V_ = np.array([v.co[:2] for v in me_.vertices], float); T_ = [tuple(t.vertices) for t in me_.loop_triangles]
    ev_.to_mesh_clear(); bpy.data.objects.remove(ob_, do_unlink=True); bpy.data.curves.remove(cu)
    return V_, T_


def ring_tris(R, w, n=48, a0=0.0, a1=2 * math.pi):
    a = np.linspace(a0, a1, n + 1)
    V_ = np.vstack([np.stack([R * np.cos(a), R * np.sin(a)], 1), np.stack([(R - w) * np.cos(a), (R - w) * np.sin(a)], 1)])
    T_ = []
    for i in range(n):
        T_ += [(i, i + 1, n + 2 + i), (i, n + 2 + i, n + 1 + i)]
    return V_, T_


def poly_ring_tris(P, w):
    """a stroke of width w inside a closed convex polygon P (its outline)"""
    P = np.asarray(P, float); c = P.mean(0)
    Q = c + (P - c) * (1 - w / np.linalg.norm(P - c, axis=1, keepdims=True))
    n = len(P); V_ = np.vstack([P, Q]); T_ = []
    for i in range(n):
        j = (i + 1) % n; T_ += [(i, j, n + j), (i, n + j, n + i)]
    return V_, T_


def merge(*parts):
    V_, T_ = [], []; o = 0
    for v_, t_ in parts:
        V_.append(np.asarray(v_, float)); T_ += [tuple(o + k for k in t) for t in t_]; o += len(v_)
    return np.vstack(V_), T_


def frame_at(pl_, u, v, ang=0.0):
    """the plate's surface under pixel (u, v): the point, its normal, and the two directions in its tangent plane that
    look like the picture's right and up there (turned ang degrees clockwise in the picture). A mark laid out in this
    frame has its true size on the surface (the plate's mean plane can be turned well away from it where the plate wraps
    round her temple)"""
    a = math.radians(ang)
    def p3(du, dv):
        P_, N_ = plate_surface(pl_, pl_.to_q(u + du, v + dv)[None], 0.0); return P_[0], N_[0]
    P0, N0 = p3(0.0, 0.0)
    r = p3(6 * math.cos(a), 6 * math.sin(a))[0] - P0; w = p3(6 * math.sin(a), -6 * math.cos(a))[0] - P0
    t1 = nrm(r - N0 * (r @ N0)); t2 = w - N0 * (w @ N0); t2 = nrm(t2 - t1 * (t2 @ t1))
    return P0, N0, t1, t2


def on_plate(pl_, fr, V2):
    """2D points of a mark (mm, in the frame's tangent plane) to the plate's plane coordinates (along the camera's rays)"""
    P0, N0, t1, t2 = fr
    X = P0 + V2[:, :1] * t1 + V2[:, 1:2] * t2
    uv = project(X)
    return np.array([pl_.to_q(*p_) for p_ in uv])


def decal(name, pl_, fr, V2, T2, mat, up=0.015):
    Q = on_plate(pl_, fr, V2)
    P_, N_ = plate_surface(pl_, Q, up)
    inner = offset_loop(pl_.Q0, pl_.bev + 0.3)
    ok = bool(inside_poly(Q, inner).all())
    ob_ = mk(name, list(P_), T2, mat, smooth=False)
    print('  mark %-14s on %-9s %5.2f x %5.2f mm, inside the plate\'s flat top: %s' % (
        name, pl_.name, np.ptp(V2[:, 0]), np.ptp(V2[:, 1]), ok))
    return ob_


# ── the lower plate: the part number under the barcode, the data-matrix tag right of it ──
LOW = PLATES['lower']
txt_V, txt_T = text_tris('4417-0362-B', 0.78)               # cap height about 0.55 mm
def frame_q(pl_, q, ax_q):
    """a frame at plane point q whose first direction follows the plane direction ax_q (as the barcode's bars do)"""
    P_, N_ = plate_surface(pl_, np.array([q, q + ax_q * 0.5]), 0.0)
    t1 = P_[1] - P_[0]; t1 = nrm(t1 - N_[0] * (t1 @ N_[0])); t2 = np.cross(N_[0], t1)
    # (t2 must look like the picture's up: the barcode's 'down' is by_)
    Pd, _ = plate_surface(pl_, np.array([q + by_ * 0.5]), 0.0)
    if (Pd[0] - P_[0]) @ t2 > 0: t2 = -t2
    return P_[0], N_[0], t1, t2


q_c = b0 + bx * (blen / 2) + by_ * (bht + 0.35 + 0.3)
decal('mark-partno', LOW, frame_q(LOW, q_c, bx), txt_V, txt_T, MARK)
# the tag: 14 x 14 cells of 0.15 mm; solid left and bottom edges, alternate cells along the top and right (the finder),
# the rest random (it encodes nothing)
NC_, CELL = 14, 0.15
cells = MRNG.random((NC_, NC_)) < 0.5
cells[:, 0] = True; cells[-1, :] = True
cells[0, :] = (np.arange(NC_) % 2 == 0); cells[:, -1] = (np.arange(NC_) % 2 == 1) | (np.arange(NC_) == NC_ - 1)
dmV, dmT = [], []
for r_ in range(NC_):
    for c_ in range(NC_):
        if not cells[r_, c_]: continue
        x0_, y0_ = (c_ - NC_ / 2) * CELL, (NC_ / 2 - r_ - 1) * CELL
        o_ = len(dmV); dmV += [(x0_, y0_), (x0_ + CELL, y0_), (x0_ + CELL, y0_ + CELL), (x0_, y0_ + CELL)]
        dmT += [(o_, o_ + 1, o_ + 2), (o_, o_ + 2, o_ + 3)]
q_t = b0 + bx * (blen + 0.6 + NC_ * CELL / 2) + by_ * (NC_ * CELL / 2)
decal('mark-datamatrix', LOW, frame_q(LOW, q_t, bx), np.array(dmV), dmT, MARK)

# ── the temple plate: the maker's mark and the plate's serial ──
TMP = PLATES['temple']
hexP = np.array([(math.cos(math.radians(90 + 60 * k)), math.sin(math.radians(90 + 60 * k))) for k in range(6)]) * 1.0
tri = np.array([(math.cos(math.radians(-90 + 120 * k)), math.sin(math.radians(-90 + 120 * k))) for k in range(3)]) * 0.5
gV, gT = merge(poly_ring_tris(hexP, 0.17), (tri + np.array([0.0, 0.08]), [(0, 1, 2)]))
decal('mark-maker', TMP, frame_at(TMP, 3112, 515), gV, gT, MARK)
sV, sT = text_tris('S/N 07Y2-1184', 0.7)
decal('mark-serial', TMP, frame_at(TMP, 3128, 585), sV, sT, MARK)

# ── the lower plate's left part: the access cover (over the socket floor's service connector), long side along the lip;
#    the cheekbone plate: the inspection stamp ──
CB = PLATES['lower']
o8, o7 = np.array(O[8], float), np.array(O[7], float)
ang_lw = math.degrees(math.atan2((o7 - o8)[1], (o7 - o8)[0]))
FR_AC = frame_at(CB, 2330, 1612, ang_lw)
AC_W, AC_H, AC_R, AC_T = 5.2, 3.4, 0.5, 0.32
outer_ = []
for cx_, cy_, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
    for a in np.linspace(a0, a0 + 90, 6):
        outer_.append((cx_ * (AC_W / 2 - AC_R) + AC_R * math.cos(math.radians(a)),
                       cy_ * (AC_H / 2 - AC_R) + AC_R * math.sin(math.radians(a))))
outer_ = densify(np.array(outer_), 0.4)
cp_, ct_, bid_ = tri_fill(outer_, 0.4)
Qa = on_plate(CB, FR_AC, cp_)
Pb_, Na_ = plate_surface(CB, Qa, 0.02)
Pt_ = Pb_ + Na_ * AC_T
nv_ = len(cp_)
AV = list(Pt_) + list(Pb_)
AF = [tuple(t_) for t_ in ct_] + [(t_[2] + nv_, t_[1] + nv_, t_[0] + nv_) for t_ in ct_]
for i_ in range(len(bid_)):
    a_, b_ = bid_[i_], bid_[(i_ + 1) % len(bid_)]
    AF.append((a_, b_, b_ + nv_, a_ + nv_))
ac_ob = mk('access-cover', AV, AF, M['metal2'], sharp=40.0); P5.clean(ac_ob, sharp=40.0)
inner_cb = offset_loop(CB.Q0, CB.bev + 0.4)
print('  access cover %.1f x %.1f mm on the lower plate, inside its flat top: %s' % (
    AC_W, AC_H, bool(inside_poly(Qa, inner_cb).all())))
for sx_ in (-1, 1):
    for sy_ in (-1, 1):
        q_ = on_plate(CB, FR_AC, np.array([[sx_ * (AC_W / 2 - 0.75), sy_ * (AC_H / 2 - 0.75)]]))
        Ps_, Ns_ = plate_surface(CB, q_, 0.02 + AC_T)
        P6.screw6('cover-screw', tuple(Ps_[0] - Ns_[0] * 0.01), tuple(Ns_[0]), M, 1.0)
# the stamp: a ring and the inspector's number, below the cover
rV, rT = ring_tris(0.8, 0.11)
nV, nT = text_tris('07', 0.8)
stV, stT = merge((rV, rT), (nV, nT))
CBP = PLATES['cheekbone']
o6, o7 = np.array(O[6], float), np.array(O[7], float)
ang_cb = math.degrees(math.atan2((o7 - o6)[1], (o7 - o6)[0])) - 90.0
decal('mark-stamp', CBP, frame_at(CBP, 3200, 1500, ang_cb), stV, stT, MARK)

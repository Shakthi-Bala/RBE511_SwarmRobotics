import os
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, KeepTogether

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
OUT = os.path.join(HERE, "report.pdf")
W = 6.9 * inch

ss = getSampleStyleSheet()
body = ParagraphStyle("b", parent=ss["BodyText"], fontName="Times-Roman", fontSize=10.5, leading=13, spaceAfter=5)
h1 = ParagraphStyle("h1", parent=ss["Heading2"], fontName="Times-Bold", fontSize=12.5, spaceBefore=5, spaceAfter=3)
title = ParagraphStyle("t", parent=ss["Title"], fontName="Times-Bold", fontSize=15, leading=18, spaceAfter=2)
cap = ParagraphStyle("c", parent=body, fontSize=9, leading=11, alignment=1)


def p(text):
    return Paragraph(text, body)


def sweep(name):
    return Image(os.path.join(RES, name), width=W, height=W * 4 / 18)


def table(rows, widths):
    t = Table(rows, colWidths=widths)
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Times-Roman", 9.5),
        ("FONT", (0, 0), (-1, 0), "Times-Bold", 9.5),
        ("LINEABOVE", (0, 0), (-1, 0), 0.8, colors.black),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
        ("LINEBELOW", (0, -1), (-1, -1), 0.8, colors.black),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    return t


s = []
s += [Paragraph("RBE511: Swarm Intelligence<br/>Homework 9: ORCA vs. CBF", title), Spacer(1, 2)]

s.append(Paragraph("Exercise 1: First look", h1))
s.append(p(
    "<b>ORCA</b> (N = 8, &tau; = 2 s). The robots drive straight in, slow down when they get about a meter "
    "from the center, and end up in a ring of radius about 0.45 m where neighbours are almost at the safety "
    "distance. The ring then slowly turns and leaks robots out one at a time, so the paths in Figure 1 (left) "
    "have kinks near the center. There were no collisions (closest centers 0.25 m, contact is at 0.17 m) and "
    "all robots arrived, but the last one took 125 s with seed 1 and between 103 and 165 s over the three seeds, "
    "4 to 6 times the 27 s of a robot alone."))
s.append(p(
    "<b>CBF</b> (N = 8, &gamma; = 1 s<sup>-1</sup>). The robots approach the center more smoothly, but around "
    "t = 20 s they all stop: most robots in a ring of radius about 0.5 m around one robot that ended up at the center "
    "(Figure 1, middle). The minimum distance stays at 0.366 m from t = 30 s to the end. Nothing collides, "
    "but nobody arrives, even after 300 s."))
s.append(p(
    "It is not a bug. The robots are in a deadlock, and the CBF still does what it is supposed to do. Each robot gets "
    "one half-plane per neighbour, n<sub>ij</sub><super>T</super>u &ge; c<sub>ij</sub> with n<sub>ij</sub> "
    "pointing away from j. When j is at the safety distance h<sub>ij</sub> = 0, so c<sub>ij</sub> = 0 and "
    "the robot may only move sideways or away from j. With neighbours all around, the intersection of these "
    "half-planes is a narrow cone, and the point of it closest to v<sub>pref</sub> is u = 0 (or a velocity "
    "that the next step cancels). The situation is symmetric, so every robot computes the same thing and "
    "the swarm sits at an equilibrium of the closed loop where h &gt; 0 holds forever. This is the point "
    "made in the slides: the CBF guarantees safety (h stays non-negative) but not liveness, and in a "
    "symmetric swap the filtered gradient of the goal is zero at the jam. ORCA has the same problem in "
    "principle, but its half-planes depend on velocities and are built around the current velocity "
    "(v<sub>A</sub> + u/2), and the leg of the cone it projects onto is decided by the sign of a "
    "determinant. Small asymmetries pick one side consistently, which gives the slow rotation that "
    "finally unjams the ring for N = 8 (but not always, see below)."))
s.append(Image(os.path.join(HERE, "traj.png"), width=W, height=W * 4.2 / 12))
s.append(Paragraph("Figure 1: Trajectories of the effective centers, seed 1 (dots: start, squares: end). "
                   "Left and middle: original script. Right: CBF with my escape_deadlock().", cap))

s.append(Paragraph("Exercise 2: Tuning", h1))
s.append(sweep("results_orca.png"))
s.append(Paragraph("Figure 2: ORCA without the escape mechanism. Hollow markers: some robots did not arrive.", cap))
s.append(sweep("results_cbf.png"))
s.append(Paragraph("Figure 3: CBF without the escape mechanism. No robot arrived in any run.", cap))
s.append(p(
    "<b>Effect of &tau;.</b> The minimum distance grows with &tau; (about 0.20 to 0.25 m for &tau; &le; 2, "
    "0.26 to 0.34 m for &tau; &ge; 5). The truncated velocity obstacle is the cone tangent to the disk of "
    "radius 2R around the neighbour, cut by a disk of radius 2R/&tau; centered at p<sub>rel</sub>/&tau;. With "
    "small &tau; the cut-off disk is large and far from the origin, so slow relative velocities toward a "
    "close neighbour are allowed: robots only react at the last moment and squeeze close. With large &tau; "
    "the cone reaches almost to the origin, so robots react to neighbours that are still far away and keep "
    "more space. For arrival times the trend is not monotonic. &tau; = 0.5 and 1 were the fastest "
    "(makespan 55 to 72 s), &tau; = 2 and 5 the slowest (110 to 132 s, or stuck). The danger with large "
    "&tau; is that a neighbour 2R away blocks almost half of velocity space, and in a crowd these half-planes "
    "only leave velocities near zero. For N = 16 and &tau; = 5 all three seeds froze in a ring of radius "
    "0.92 m with neighbours 0.36 m apart. Moving inward would shrink the ring and bring neighbours closer, "
    "which large &tau; forbids, so it is the same deadlock as the CBF. &tau; = 10 did arrive for N = 16, "
    "but in that run the ring lost its symmetry early and collapsed into a rotating cluster, so I see it "
    "as lucky rather than robust (for N = 8 the same &tau; took 89 s)."))
s.append(p(
    "<b>Choice of &tau;.</b> I would pick &tau; = 1 s. It is as fast as 0.5 for both sizes (70 s for N = 16) "
    "but gives a bit more room, and it is far from the &tau; = 5 region where 16 robots jam. For N = 8 "
    "&tau; = 0.5 is slightly faster (55 vs. 72 s) and the jam risk is lower, so a longer horizon would be "
    "acceptable there, but with 16 robots the crowd at the center is denser and short horizons are the "
    "safe choice for liveness. So the best value does depend on the density: more robots, smaller &tau;."))
s.append(p(
    "<b>Effect of &gamma;.</b> &gamma; only changes how fast robots may approach each other. Small &gamma; "
    "brakes from far away, so the swarm reaches the jam later and more gently. Large &gamma; lets robots "
    "come in at full speed and brake only near the safety distance. The closest pair over a run varied "
    "between 0.26 and 0.37 m without a clear trend, always above contact. But there is no &gamma; for "
    "which any robot arrived: "
    "0 of 8 or 16 in all 30 runs. The deadlock is an equilibrium of the geometry. Changing &gamma; moves "
    "where and how fast the swarm gets there, but at the jam the admissible set has no direction that "
    "makes progress, whatever &gamma; is. Tuning can trade speed against margin. It cannot fix a missing "
    "property like liveness: that needs a change in the controller itself."))

s.append(Paragraph("Exercise 3: Restoring liveness", h1))
s.append(sweep("results_cbf_escape.png"))
s.append(Paragraph("Figure 4: CBF with escape_deadlock().", cap))
s.append(sweep("results_orca_escape.png"))
s.append(Paragraph("Figure 5: ORCA with escape_deadlock().", cap))
s.append(p(
    "<b>1. Mechanism.</b> I used a continuous bias. Each step I measure how much the filter held the robot "
    "back at the previous step, held = 1 &minus; |v| / |v<sub>pref</sub>| (clamped at 0), and rotate "
    "v<sub>pref</sub> clockwise by held &middot; 90&deg;. A robot that moves freely goes straight to its goal, "
    "a robot that is slowed down starts to keep right, and a robot that is fully stopped asks for a "
    "velocity perpendicular to its goal direction. In a tight jam a neighbour at the safety distance only "
    "accepts velocities with n<sup>T</sup>u &ge; 0, i.e. sideways or away. A goal pointing straight at the "
    "jam has no sideways part, so the filter returns zero. After the 90&deg; turn the request is tangential, "
    "it lies on the boundary of the half-plane, so the filter accepts it and the robot slides around. Since "
    "every robot turns the same way, the passes are consistent and the jam becomes a counter-clockwise "
    "roundabout (Figure 1, right). Within 0.3 m of the goal the bias is switched off so robots settle instead "
    "of orbiting. No state is needed besides v. With &gamma; = 1, N = 16 and seeds 1 to 3, all robots arrived "
    "in 44.8, 60.7 and 46.9 s, with zero collisions."))
s.append(p(
    "<b>2. Why it cannot cause collisions.</b> The function only changes v<sub>pref</sub>, the cost of the "
    "quadratic program. The constraints are the same, and the CBF condition dh/dt &ge; &minus;&gamma;h is "
    "enforced on whatever velocity comes out, so h &ge; 0 stays invariant for any v<sub>pref</sub>. The program "
    "is also always feasible: as long as h &gt; 0, u = 0 satisfies every half-plane, so the solver never "
    "has to use its fallback. (The guarantee is for the continuous-time single integrator. In the "
    "simulation the 0.1 s step and the offset point add small errors, but no run had a collision.) For "
    "ORCA the same argument holds when its program is feasible, since ORCA is also only a filter on "
    "v<sub>pref</sub>. But ORCA can be infeasible in dense crowds and then returns the velocity that "
    "minimizes the worst violation, so it gives no hard guarantee, with or without my mechanism. It also "
    "assumes the neighbour takes its half of the avoidance. My mechanism changes v<sub>pref</sub> every "
    "step, so the neighbour's velocity changes more, and ORCA only sees that change one step later."))
s.append(KeepTogether(table([
    ["", "N", "0.1 / 0.5", "0.3 / 1", "1 / 2", "3 / 5", "10 / 10"],
    ["CBF + escape (gamma)", "8", "177.7", "51.2", "40.5", "36.8", "35.1"],
    ["", "16", "200 (42%)", "85.7", "50.8", "42.7", "40.3"],
    ["ORCA + escape (tau)", "8", "38.7", "34.9", "34.1", "37.7", "28.4"],
    ["", "16", "42.5", "41.0", "45.1", "41.9", "42.9"],
], [1.5 * inch, 0.4 * inch] + [0.8 * inch] * 5)))
s.append(Paragraph("Table 1: Mean makespan (s) over 3 seeds with the mechanism. "
                   "The columns are the five values of gamma (CBF) / tau (ORCA).", cap))
s.append(p(
    "<b>3. Where it fails.</b> Only the CBF with &gamma; = 0.1. For N = 8 all robots arrive but it takes "
    "178 s, and for N = 16 only 42% arrive in 200 s. The reason is that held cannot tell a deadlock from a "
    "slow approach. With &gamma; = 0.1 the barrier limits the approach speed toward a robot d meters away "
    "to about &gamma;h/(4d), which is below v<sub>max</sub> already at the start of the run (about 0.1 m/s "
    "toward the opposite robot 4 m away). So the bias turns on immediately, robots drift sideways, and as "
    "they get closer the turn approaches 90&deg; and they circle around the center at a large radius (closest "
    "pair 1.24 m apart for N = 8) instead of moving in. A stuck detector based on progress toward the goal, "
    "or a threshold on held, would fix this. With ORCA there was no failure, and it even removed the "
    "&tau; = 5 deadlock: every setting now finishes in 28 to 45 s."))
s.append(p(
    "<b>4. Comparison.</b> With the mechanism the two methods are close in speed. For N = 16 ORCA finishes in "
    "41 to 45 s for every &tau;, the CBF in 51 s at &gamma; = 1 and 43 s at &gamma; = 3. ORCA is slightly "
    "faster and less sensitive to its parameter. I would still deploy the CBF with &gamma; = 1. It only needs "
    "the relative positions of the neighbours, which a range-and-bearing sensor measures directly, while "
    "ORCA needs their velocities, which must be differentiated from noisy positions or communicated, and "
    "its half-planes move with those errors. The CBF program is always feasible and comes with a safety "
    "proof that does not depend on the escape mechanism, while ORCA can fall back to violating its "
    "constraints in the dense situations where it is needed most. &gamma; = 1 kept the closest pair at 0.31 m "
    "(close to 2R = 0.33 m), while &gamma; = 3 and 10 went down to 0.26 m and &gamma;&middot;dt = 1 at "
    "&gamma; = 10 leaves no margin for sensing delay. I think losing 8 s compared to &gamma; = 3 is worth "
    "that margin on real robots."))

SimpleDocTemplate(OUT, pagesize=letter, title="RBE511 Homework 9", author="Shakthi Bala", leftMargin=0.8 * inch, rightMargin=0.8 * inch,
                  topMargin=0.6 * inch, bottomMargin=0.6 * inch).build(s)

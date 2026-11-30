import os
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, KeepTogether

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "figures", "results.png")
OUT = os.path.join(HERE, "report_counting.pdf")

ss = getSampleStyleSheet()
body = ParagraphStyle("b", parent=ss["BodyText"], fontName="Times-Roman", fontSize=11, leading=14.5, spaceAfter=8)
h1 = ParagraphStyle("h1", parent=ss["Heading2"], fontName="Times-Bold", fontSize=13, spaceBefore=8, spaceAfter=4)
title = ParagraphStyle("t", parent=ss["Title"], fontName="Times-Bold", fontSize=16, leading=20)
cap = ParagraphStyle("c", parent=body, fontSize=9.5, leading=12, alignment=1)


def table(rows, widths):
    t = Table(rows, colWidths=widths)
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Times-Roman", 10),
        ("FONT", (0, 0), (-1, 0), "Times-Bold", 10),
        ("LINEABOVE", (0, 0), (-1, 0), 0.8, colors.black),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
        ("LINEBELOW", (0, -1), (-1, -1), 0.8, colors.black),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return t


s = []
s += [Paragraph("RBE511: Swarm Intelligence<br/>Homework 8: Quorum Sensing", title), Spacer(1, 4)]

s.append(Paragraph("Setup", h1))
s.append(Paragraph(
    "I used hw7.argos with two changes. The robots are placed on an n&times;n grid with 0.4 m spacing "
    "(n = 3, 5, 7, 9, so 9 to 81 robots) and the boxes and cylinders are removed so they do not overlap the "
    "grid. I also set rab_range to 1 m. With the default 3 m range almost every robot hears every other one "
    "in a 4&times;4 m arena, so a wave only needs one hop and the grid size hardly matters. At 1 m a robot "
    "hears neighbours up to two cells away and a wave needs several hops to cross the bigger grids. Every robot "
    "logs its count when it switches to Done, and I report that count divided by the true size N, so 1.0 "
    "is a perfect estimate. Each setting was run with 5 seeds (10 for the moving test), headless.", body))

s.append(Paragraph("1. Best values of P and R", h1))
s.append(Paragraph(
    "The estimate was never above N in any run, so the algorithm only undercounts. The reason is that two "
    "waves started close together in time run into each other. Robots that are refractory from the first "
    "wave ignore the second one, so the two waves merge and get counted once. Bigger P means more robots "
    "start waves at the same time, and a bigger grid means each wave takes longer to cross the swarm, so "
    "there is more time for another wave to start. That is why the error grows with both P and N in "
    "Figure 1 (left). At P = 0.05 the 9&times;9 swarm counts only a third of itself.", body))
s.append(Image(FIG, width=6.3 * inch, height=6.3 * inch * 2.7 / 7))
s.append(Paragraph("Figure 1: Left, mean estimate over seeds for each P and grid size (R = 5). "
                   "Right, static vs. moving robots, mean and std over 10 seeds.", cap))
s.append(Paragraph(
    "R mattered much less than I expected. For P up to 0.02, R = 2, 5 and 10 gave the same estimate to "
    "within 0.02. R = 2 is already enough to stop a wave from bouncing back, since a robot is still "
    "refractory on the step when its neighbours forward the signal back to it. The one case where R breaks "
    "things is when R is close to 1/P. At P = 0.05 and R = 20, a robot is refractory for 20 steps after a "
    "wave, its neighbours are too, so nobody signals and its notheard counter reaches 1/P = 20. The robot "
    "goes Done right after the first wave, and the estimate drops to 1 to 3 robots out of 81. So R should be "
    "much smaller than 1/P.", body))
s.append(KeepTogether(table([
    ["Grid (N)", "P = 0.001", "P = 0.002", "P = 0.005", "P = 0.01", "P = 0.05"],
    ["3x3 (9)", "0.89", "0.91", "0.89", "0.96", "0.71"],
    ["5x5 (25)", "0.95", "0.89", "0.92", "0.85", "0.54"],
    ["7x7 (49)", "0.94", "0.91", "0.84", "0.74", "0.43"],
    ["9x9 (81)", "0.89", "0.85", "0.72", "0.58", "0.32"],
], [1.1 * inch] + [0.9 * inch] * 5)))
s.append(Paragraph("Table 1: Estimate / N for R = 5.", cap))
s.append(Paragraph(
    "The best values over all grid sizes were P = 0.001 to 0.002 with R = 5, which stays between 0.85 and "
    "0.95 for every grid. For a single small swarm a larger P can look better (0.96 for 3&times;3 at "
    "P = 0.01), but with only 9 robots one merge changes the estimate by 11%, so these numbers are noisy. "
    "The cost of a small P is time. A robot needs 1/P quiet steps before it stops, so at P = 0.002 a run lasts "
    "at least 50 s, and each robot waits on average 500 steps before starting its own wave. I used "
    "P = 0.002 and R = 5 in hw8_counting.bzz.", body))

s.append(Paragraph("2. Moving vs. static robots", h1))
s.append(Paragraph(
    "It matters, and moving made things worse here (Figure 1, right). For the 3&times;3 and 5&times;5 grids "
    "the estimate fell from about 0.9 to about 0.5. When these small groups diffuse, they spread over the "
    "whole arena, and with a 1 m range the swarm often splits into pieces that are out of contact. A wave "
    "then only reaches the robots in the piece where it started. Robots also stopped agreeing: in static "
    "runs every robot ended with the same count, but moving robots differed by up to 14 in the same "
    "run. For the 9&times;9 grid there was almost no difference (0.74 vs. 0.71) because 81 robots are "
    "dense enough to stay connected even when moving. Moving could also cause overcounting, since a robot "
    "can drive into a wave it already counted after its refractory time is over, but in my runs the "
    "loss from disconnection was much bigger. Moving does help in one way: robots that start far apart can "
    "meet. With a fixed and disconnected layout the error would never be fixed.", body))
s.append(Paragraph(
    "Communication range has a similar effect. With the default 3 m range and P = 0.005, the 9&times;9 "
    "estimate went up from 0.72 to 0.80, because waves need fewer hops and finish before the next one starts.", body))

s.append(Paragraph("3. How to make it better", h1))
s.append(Paragraph(
    "The main problem is that a signal carries no information, so the robots cannot tell two waves apart. "
    "A simple fix is to put the ID of the robot that started the wave in the message. Each robot keeps a "
    "set of the IDs it has seen and forwards a message only the first time it sees that ID. Then the count "
    "is just the size of the set. Waves can overlap without merging, there is no need for a refractory "
    "timer, and on a connected swarm the count is exact. The cost is memory and message size that grow "
    "with N, which is fine for tens or hundreds of robots.", body))
s.append(Paragraph(
    "If messages must stay small, another option is extrema propagation. Each robot draws K random numbers "
    "from an exponential distribution and the swarm keeps the element-wise minimum by gossiping with "
    "neighbours. The minimum of N exponential samples has rate N, so N can be estimated as (K - 1) divided by "
    "the sum of the K minimums. The estimate gets better with larger K, message size does not depend on N, "
    "and it works with moving robots because taking a minimum is not hurt by hearing the same value twice. "
    "Even keeping the original algorithm, averaging the result of several rounds, or sharing estimates "
    "between neighbours and taking the maximum (since the algorithm only undercounts), would make it more "
    "accurate.", body))

SimpleDocTemplate(OUT, pagesize=letter, leftMargin=0.9 * inch, rightMargin=0.9 * inch,
                  topMargin=0.8 * inch, bottomMargin=0.8 * inch).build(s)

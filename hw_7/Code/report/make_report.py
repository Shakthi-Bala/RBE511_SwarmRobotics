import os
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, KeepTogether

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "figures", "thresholds.png")
OUT = os.path.join(HERE, "report_synchronization.pdf")

ss = getSampleStyleSheet()
body = ParagraphStyle("b", parent=ss["BodyText"], fontName="Times-Roman", fontSize=11, leading=14.5, spaceAfter=8)
h1 = ParagraphStyle("h1", parent=ss["Heading2"], fontName="Times-Bold", fontSize=13, spaceBefore=10, spaceAfter=4)
h2 = ParagraphStyle("h2", parent=ss["Heading3"], fontName="Times-Bold", fontSize=11.5, spaceBefore=6, spaceAfter=2)
title = ParagraphStyle("t", parent=ss["Title"], fontName="Times-Bold", fontSize=16, leading=20)
sub = ParagraphStyle("s", parent=body, alignment=1)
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
s += [Paragraph("RBE511: Swarm Intelligence<br/>Homework 7", title),
      Paragraph("Shakthi Bala", sub), Spacer(1, 6)]

s.append(Paragraph(
    "All numbers come from headless ARGoS runs, 10 seeds per setting. Diffusion runs were 120 s and "
    "synchronization runs 400 s. A robot counts as <i>stuck</i> when it moves less than 5 cm in 3 s, and as "
    "<i>touching</i> another robot when their centres are less than 20 cm apart (a foot-bot is 17 cm wide).", body))

s.append(Paragraph("Exercise 1.1: Diffusion", h1))
s.append(Paragraph("1. Changing ANGLE_THRESHOLD and LENGTH_THRESHOLD", h2))
s.append(Paragraph(
    "ANGLE_THRESHOLD sets how far off the heading an obstacle can be and still cause a turn. At 22.5&deg; and "
    "45&deg; robots were stuck about 66% of the time. Once a robot hits a wall or another robot at an angle, "
    "the obstacle sits more than 45&deg; off its nose, so it is ignored and the robot keeps pushing into it. "
    "From 90&deg; up, stuck time is zero. Going past 90&deg; lowers contacts (4.6% to 1.7%) but also coverage "
    "(77% to 70% of the 20 cm cells), because robots now turn away from things behind them too.", body))
s.append(Paragraph(
    "LENGTH_THRESHOLD is more sensitive than its small values suggest. The vector sum is divided by 24, so a "
    "single sensor at full reading gives a length of only 1/24 = 0.042. Values up to 0.05 change little, but "
    "at 0.1 robots are stuck 10% of the time and at 0.2 58%, because by the time the length crosses the "
    "threshold the robot is already touching the obstacle.", body))
s.append(Image(FIG, width=5.6 * inch, height=5.6 * inch * 2.6 / 7))
s.append(Paragraph("Figure 1: Mean and std over 10 seeds. The other parameter is at its default (90&deg; or 0).", cap))

s.append(Paragraph("2. Crowded arena (30 robots, 20 obstacles)", h2))
s.append(Paragraph(
    "In hw7.argos I changed the foot-bot quantity from 10 to 30 and the box and cylinder quantities from 5 to 10 "
    "each. The default max_trials of 100 was enough to place everything. With the original thresholds the "
    "algorithm mostly still works, but the average hides some bad cases. Mean stuck time only rises from 0% to "
    "1.5%, yet in 5 of the 10 runs at least one robot was trapped for more than 10 s, and the worst case was "
    "76 s. With 10 robots, no robot was ever stuck for more than 1 s. Robots also spent 11.5% of their time "
    "touching another robot, versus 4.6%. The controller has no memory or randomness, so a robot in a narrow gap "
    "where left and right readings cancel can stay there until a neighbour pushes it out.", body))
s.append(KeepTogether(table([
    ["Setup", "Stuck", "Touching", "Coverage", "Runs with a robot stuck > 10 s"],
    ["10 robots, 10 obstacles", "0.0%", "4.6%", "77%", "0 / 10"],
    ["30 robots, 20 obstacles", "1.5%", "11.5%", "87%", "5 / 10"],
], [1.7 * inch, 0.7 * inch, 0.8 * inch, 0.8 * inch, 2.0 * inch])))
s.append(Spacer(1, 4))

s.append(Paragraph("Exercise 1.2: Synchronization", h1))
s.append(Paragraph(
    "I used T = 50 ticks (a 5 s period at 10 ticks/s) and k = 0.1. A robot lights its LEDs yellow on the tick "
    "it fires and broadcasts on the \"flash\" topic. Messages arrive one tick later, so each hop in a relay "
    "adds one tick. Because of this, I call the swarm synchronized once all 10 robots fire within 5 ticks "
    "(0.5 s) of each other. Static robots were tested by setting MOVING = 0. I ran both the default "
    "communication range (3 m) and a 1 m range, set with rab_range on the foot-bot.", body))
s.append(table([
    ["Range", "Robots", "Runs synced", "Median time", "Range of times"],
    ["3 m", "moving", "10 / 10", "39 s", "17 - 87 s"],
    ["3 m", "static", "8 / 10", "23 s", "12 - 60 s"],
    ["1 m", "moving", "9 / 10", "180 s", "103 - 375 s"],
    ["1 m", "static", "0 / 10", "-", "2 to 5 groups left at 400 s"],
], [0.8 * inch, 0.9 * inch, 1.1 * inch, 1.1 * inch, 2.1 * inch]))
s.append(Spacer(1, 8))
s.append(Paragraph(
    "The difference depends on whether the static communication graph is connected. With a 3 m range almost "
    "every robot hears every other, so static robots synced faster (23 s vs 39 s median). Motion gives nothing "
    "extra; my guess is that it slows things down because links keep dropping as robots pass behind obstacles. The two static failures each left one robot out of phase, likely "
    "blocked by an obstacle. With occlusion checking turned off, both of those seeds synced, although a different seed then failed. With a 1 m range the "
    "static graph splits into clusters: each cluster syncs on its own but can never pull in the others, and no "
    "run synced. Moving robots carry their phase between clusters as they meet, so 9 of 10 runs synced. That "
    "took about 3 minutes, because phase only spreads at those meetings.", body))

SimpleDocTemplate(OUT, pagesize=letter, leftMargin=inch, rightMargin=inch,
                  topMargin=0.8 * inch, bottomMargin=0.8 * inch).build(s)
print(OUT)

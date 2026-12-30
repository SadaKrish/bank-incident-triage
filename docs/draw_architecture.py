"""Draws docs/architecture.png. Run: pip install matplotlib && python docs/draw_architecture.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

fig, ax = plt.subplots(figsize=(16, 10.4))
ax.set_xlim(0, 160); ax.set_ylim(0, 104); ax.axis("off")
W, H = 20, 10


def lane(y, h, text, face, edge):
    ax.add_patch(FancyBboxPatch((1, y), 158, h, boxstyle="round,pad=0,rounding_size=2", fc=face, ec=edge, lw=1.5))
    ax.text(4, y + h - 3.6, text, fontsize=14, weight="bold", va="center")


def box(x, y, text, face="white"):
    ax.add_patch(FancyBboxPatch((x - W / 2, y - H / 2), W, H, boxstyle="round,pad=0,rounding_size=1.5", fc=face, ec="#333", lw=1.3))
    ax.text(x, y, text, ha="center", va="center", fontsize=10.5)


def line(points, label="", at=None, both=False):
    for a, b in zip(points[:-2], points[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color="#444", lw=1.5, solid_capstyle="round")
    ax.annotate("", points[-1], points[-2], arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", color="#444", lw=1.5, shrinkA=0, shrinkB=0))
    if label:
        ax.text(*at, label, fontsize=10.5, ha="center", va="center", color="#222")


X = [14, 40, 66, 92, 118, 146]
lane(72, 31, "1. BUILD   GitHub Actions train-pipeline (no deployment keys)", "#E8F1FB", "#7FA7D1")
lane(38, 31, "2. RELEASE   GitHub Actions approve-model and deploy-model", "#EAF6EC", "#86B98F")
lane(1, 34, "3. USE   Triage application", "#F4EDF8", "#A98BBD")

y = 90
for x, t in zip(X, ["Synthetic tickets\n(repository)", "Preprocess", "Train", "Evaluate", "Release gate\nmacro-F1 ≥ 0.85\ncyber recall ≥ 0.90", "Model registry\n(GitHub Releases,\npending approval)"]):
    box(x, y, t, {118: "#FFF4D6", 146: "#D5E6F7"}.get(x, "white"))
for a, b in zip(X, X[1:]):
    line([(a + 10, y), (b - 10, y)])
ax.text(132, y + 2, "pass", fontsize=10.5, ha="center")
box(118, 77.5, "Rejected\n(not registered)", "#FBE3E0"); line([(118, 85), (118, 82.5)]); ax.text(120, 83.2, "fail", fontsize=10.5)

y = 55
for x, t, c in [(146, "Person approves\nthe version", "white"), (118, "Check: Approved\nand file unchanged", "white"), (92, "Render build\nand release", "white"),
                (66, "Live model\non Render\n(secret key needed)", "#CFE8D4"), (40, "Smoke test\n(version, key,\nanswers)", "white")]:
    box(x, y, t, c)
line([(146, 85), (146, 60)])
for a, b in [(146, 118), (118, 92), (92, 66)]:
    line([(a - 10, y), (b + 10, y)])
line([(56, y), (50, y)], both=True)

y = 22
for x, t, c in zip(X, ["Bank IT ticket", "Mask data, then\nGemini safety check\n(input)", "Route to team\n(our ML model)", "Write note\n(Gemini API)", "Validate, then\nGemini safety check\n(output)", "Team queue +\nhandover note"],
                   ["white"] * 5 + ["#DCCBE6"]):
    box(x, y, t, c)
for a, b in zip(X, X[1:]):
    line([(a + 10, y), (b - 10, y)])
line([(66, 50), (66, 27)], "request with key / answer", (79, 41), both=True)
ax.add_patch(FancyBboxPatch((30, 3), 98, 7, boxstyle="round,pad=0,rounding_size=1.5", fc="#FBE3E0", ec="#333", lw=1.3))
ax.text(79, 6.5, "Safe fallback: a person at the service desk chooses the team, or a fixed template note is used", ha="center", va="center", fontsize=10.5)
for x, t in [(40, "blocked"), (66, "unsure / down"), (92, "down"), (118, "unsafe")]:
    line([(x, 17), (x, 10)]); ax.text(x + 1.5, 13.5, t, fontsize=10.5, va="center")
fig.savefig(Path(__file__).with_name("architecture.png"), dpi=130, bbox_inches="tight", facecolor="white")

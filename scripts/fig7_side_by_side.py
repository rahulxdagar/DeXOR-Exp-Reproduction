"""The paper's original Figure 7 next to our reproduction, in one image.

    .venv/bin/python -I scripts/fig7_side_by_side.py [setup=docker-java8-1cpu]

Left: figures/fig7_original_paper.png, Figure 7 cropped from the paper without its caption
(page 9 of the PVLDB PDF, rendered at 500 dpi by extract_paper_figures.py). Right: figures/fig7_ours_<setup>.png,
made by analyze_fig7.py. Writes figures/fig7_side_by_side.png.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
INK, INK2 = "#191919", "#666666"

setup = sys.argv[1] if len(sys.argv) > 1 else "docker-java8-1cpu"
left = mpimg.imread(FIG / "fig7_original_paper.png")
right = mpimg.imread(FIG / f"fig7_ours_{setup}.png")
ar_l = left.shape[1] / left.shape[0]
ar_r = right.shape[1] / right.shape[0]

h = 6.2
fig = plt.figure(figsize=(h * (ar_l + ar_r) + 0.6, h + 1.3))
gs = fig.add_gridspec(1, 2, width_ratios=[ar_l, ar_r], wspace=0.04,
                      left=0.01, right=0.99, top=0.88, bottom=0.10)
for k, (img, title) in enumerate([
    (left, "Paper (Lv et al., PVLDB 19(5), 2026, page 9)"),
    (right, "Ours"),
]):
    ax = fig.add_subplot(gs[0, k])
    ax.imshow(img)
    ax.set_axis_off()
    ax.set_title(title, loc="left", fontsize=15, color=INK, pad=10)

fig.suptitle("DeXOR Figure 7: the paper's original (left) and our reproduction (right)",
             x=0.01, ha="left", fontsize=19, color=INK)
fig.text(0.01, 0.035,
         "Colours differ: the paper draws DeXOR in orange, ours in green (method names are on our x-axes). "
         "ACB panels match exactly; our speeds are higher (newer machine, different setup) and Gorilla/Chimp overtake DeXOR in compression.\n"
         "Left image: the original figure without its caption, (c) the authors, CC BY-NC-ND 4.0 "
         "(creativecommons.org/licenses/by-nc-nd/4.0).",
         fontsize=11.5, color=INK2, va="bottom")
fig.savefig(FIG / "fig7_side_by_side.png", dpi=150)
print("wrote", FIG / "fig7_side_by_side.png")

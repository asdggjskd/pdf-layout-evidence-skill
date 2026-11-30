#!/usr/bin/env python3
"""Create explicitly synthetic PDF fixtures for local parser tests only."""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures"
FIXTURES.mkdir(parents=True, exist_ok=True)


def paragraph(figure, x, y, marker, width=34):
    words = (f"{marker} synthetic controlled reading-order text with reproducible tokens "
             "and no scientific claim. ").split()
    lines, current = [], ""
    for word in words:
        if len(current) + len(word) + 1 > width:
            lines.append(current)
            current = word
        else:
            current = (current + " " + word).strip()
    if current:
        lines.append(current)
    figure.text(x, y, "\n".join(lines), fontsize=9, va="top", family="DejaVu Sans")


def make_two_column():
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.5, 0.975, "SYNTHETIC RUNNING HEADER", ha="center", fontsize=8)
    fig.text(0.5, 0.92, "SYNTH TITLE: Layout parser verification", ha="center", fontsize=16)
    fig.text(0.5, 0.865, "SYNTH ABSTRACT — synthetic input; no research result is represented.", ha="center", fontsize=10)
    fig.text(0.08, 0.79, "1 Introduction", fontsize=12, weight="bold")
    paragraph(fig, 0.08, 0.75, "L1")
    paragraph(fig, 0.08, 0.65, "L2")
    paragraph(fig, 0.55, 0.79, "R1")
    paragraph(fig, 0.55, 0.69, "R2")
    fig.text(0.08, 0.49, "2 Methods", fontsize=12, weight="bold")
    paragraph(fig, 0.08, 0.45, "L3")
    paragraph(fig, 0.55, 0.49, "R3")
    fig.text(0.08, 0.31, "Table 1 Synthetic values", fontsize=10, weight="bold")
    rows = [("Sample", "Alpha", "Beta"), ("S1", "1.0", "2.0"), ("S2", "3.0", "4.0")]
    for row_index, row in enumerate(rows):
        for x, value in zip((0.08, 0.24, 0.39), row):
            fig.text(x, 0.27 - row_index * 0.035, value, fontsize=9)
    fig.text(0.55, 0.31, "α + β = γ (1)", fontsize=11)
    fig.text(0.08, 0.09, "1 Synthetic footnote retained outside the main narrative.", fontsize=8)
    fig.text(0.5, 0.025, "1", ha="center", fontsize=8)
    fig.savefig(FIXTURES / "synthetic-two-column.pdf")
    plt.close(fig)


def make_numeric_continuation_table():
    path = FIXTURES / "synthetic-numeric-continuation.pdf"
    with PdfPages(path) as pdf:
        for page_index in (0, 1):
            fig = plt.figure(figsize=(8.27, 11.69))
            if page_index == 0:
                fig.text(0.5, 0.96, "Synthetic numeric table test", ha="center", fontsize=15)
                fig.text(0.08, 0.90, "Abstract", fontsize=11, weight="bold")
                fig.text(0.08, 0.82, "Table S1 Synthetic measurements", fontsize=10, weight="bold")
                row_sets = [
                    (0.76, ("System", "Dev", "Test"), False),
                    (0.70, ("Beta", "3.0", "4.0"), False),
                    (0.64, ("Unmapped group",), False),
                    (0.58, ("Gamma", "71.4 74.9"), True),
                ]
            else:
                fig.text(0.08, 0.90, "Table S1 (continued)", fontsize=10, weight="bold")
                row_sets = [
                    (0.82, ("System", "Dev", "Test"), False),
                    (0.74, ("Delta", "5.0", "6.0"), False),
                    (0.66, ("Epsilon", "7.0", "8.0"), False),
                ]
            for y, values, combined_numeric in row_sets:
                if combined_numeric:
                    fig.text(0.08, y, values[0], fontsize=9)
                    fig.text(0.42, y, values[1], fontsize=9)
                else:
                    for x, value in zip((0.08, 0.42, 0.68), values):
                        fig.text(x, y, value, fontsize=9)
            pdf.savefig(fig)
            plt.close(fig)


def make_mixed_page():
    scan = plt.figure(figsize=(5.0, 1.2), dpi=120)
    scan.text(0.03, 0.55, "RASTER ONLY EVIDENCE 42", fontsize=18, weight="bold")
    scan.canvas.draw()
    image = np.asarray(scan.canvas.buffer_rgba()).copy()
    plt.close(scan)
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.08, 0.92, "Native caption", fontsize=11)
    axis = fig.add_axes([0.08, 0.58, 0.84, 0.20])
    axis.imshow(image)
    axis.axis("off")
    fig.savefig(FIXTURES / "synthetic-mixed-page.pdf")
    plt.close(fig)


if __name__ == "__main__":
    make_two_column()
    make_numeric_continuation_table()
    make_mixed_page()
    print(FIXTURES / "synthetic-two-column.pdf")

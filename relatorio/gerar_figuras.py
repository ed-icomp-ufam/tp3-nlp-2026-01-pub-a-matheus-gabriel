from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


OUT = Path(__file__).with_name("figures")
OUT.mkdir(exist_ok=True)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)


def box(ax, xy, width, height, text, color):
    patch = FancyBboxPatch(
        xy,
        width,
        height,
        boxstyle="round,pad=0.02,rounding_size=0.02",
        linewidth=1,
        edgecolor="#334155",
        facecolor=color,
    )
    ax.add_patch(patch)
    ax.text(xy[0] + width / 2, xy[1] + height / 2, text, ha="center", va="center")


def arrow(ax, start, end, style="-"):
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=10,
            linewidth=1,
            linestyle=style,
            color="#475569",
        )
    )


def architecture():
    fig, ax = plt.subplots(figsize=(7.5, 1.8))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    y, w, h = 0.58, 0.15, 0.27
    xs = [0.01, 0.21, 0.41, 0.61, 0.81]
    texts = [
        "Entrada\ndo aluno",
        "LangGraph\nintenção + skill",
        "Cliente MCP\nallowlist: 3 tools",
        "RAG\nseleção + fontes",
        "Qwen 2.5 7B\nresposta citada",
    ]
    colors = ["#e0f2fe", "#dbeafe", "#ede9fe", "#dcfce7", "#fef3c7"]
    for x, text, color in zip(xs, texts, colors):
        box(ax, (x, y), w, h, text, color)
    for left, right in zip(xs[:-1], xs[1:]):
        arrow(ax, (left + w, y + h / 2), (right, y + h / 2))

    box(ax, (0.18, 0.08), 0.24, 0.25, "Memória SQLite\nhistórico + domínio", "#f1f5f9")
    box(ax, (0.55, 0.08), 0.24, 0.25, "Servidores MCP\nB-P7 · B-P8 · B-G1", "#f1f5f9")
    arrow(ax, (0.30, 0.33), (0.30, y), style="--")
    arrow(ax, (0.525, y), (0.67, 0.33), style="--")

    fig.savefig(OUT / "arquitetura.pdf", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def enade_results():
    labels = ["B-P7\nContabilidade I", "B-P8\nCálculo I", "B-G1 bônus\nCálculo II"]
    correct = [8, 9, 0]
    incorrect = [11, 11, 0]
    indeterminate = [1, 0, 19]
    discursive = [0, 0, 1]
    x = range(len(labels))

    fig, ax = plt.subplots(figsize=(6.8, 2.7))
    ax.bar(x, correct, label="Corretas", color="#2a9d8f", width=0.58)
    ax.bar(x, incorrect, bottom=correct, label="Incorretas", color="#e76f51", width=0.58)
    bottom = [a + b for a, b in zip(correct, incorrect)]
    ax.bar(x, indeterminate, bottom=bottom, label="Indeterminadas", color="#6c7a89", width=0.58)
    bottom_discursive = [a + b for a, b in zip(bottom, indeterminate)]
    ax.bar(
        x,
        discursive,
        bottom=bottom_discursive,
        label="Discursiva não atendida",
        color="#7c3aed",
        width=0.58,
    )

    for idx, parts in enumerate(zip(correct, incorrect, indeterminate, discursive)):
        offset = 0
        for value, color in zip(parts, ("white", "white", "white")):
            if value:
                ax.text(idx, offset + value / 2, str(value), ha="center", va="center", color=color, fontweight="bold")
            offset += value

    ax.set_ylim(0, 21)
    ax.set_ylabel("Itens avaliados (n=20)")
    ax.set_xticks(list(x), labels)
    ax.set_yticks([0, 5, 10, 15, 20])
    ax.grid(axis="y", color="#cbd5e1", linewidth=0.6, alpha=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.23), ncol=2, frameon=False)
    fig.savefig(OUT / "resultados_enade.pdf", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


if __name__ == "__main__":
    architecture()
    enade_results()

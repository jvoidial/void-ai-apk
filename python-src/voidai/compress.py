"""Compression arithmetic: what each shrink path costs and saves.

Quantisation has a predictable size. Low-rank factorisation has a predictable
size. Pruning only saves storage in a sparse format, and a frequency-domain
transform does not recover a model. This module reports the numbers and the
limits together.
"""

from .accelerate import QUANT_BITS, quant_bytes

DISCLOSURE = (
    "Sizes are arithmetic on parameter count and bit width. Real files carry "
    "metadata and tokenizer tables, and quality loss is not predicted here."
)

SPECTRAL_NOTE = (
    "A weight matrix is already a dense array of numbers, so there is no "
    "compressed stream inside it to decompile. Spectral analysis of weights is "
    "a research diagnostic; it does not reconstruct a model or restore a "
    "training run."
)


def quant_table(params_b, baseline="fp16"):
    """Every quantisation level, as a share of the baseline size."""
    base = quant_bytes(params_b, baseline)
    rows = []
    for name in sorted(QUANT_BITS, key=lambda key: -QUANT_BITS[key]):
        size = quant_bytes(params_b, name)
        rows.append({
            "quant": name,
            "gb": round(size / 1e9, 2),
            "pct_of_baseline": round(100.0 * size / base, 1),
            "saved_pct": round(100.0 * (1.0 - size / base), 1),
        })
    return rows


def low_rank(dim, rank):
    """Share of a square matrix kept by an SVD factorisation.

    A d x d matrix needs d*d values; rank r needs r*d twice, so the ratio is
    2r/d. Above d/2 the factors are larger than the matrix they replace.
    """
    if dim <= 0 or rank <= 0:
        raise ValueError("dim and rank must be positive")
    ratio = 2.0 * rank / dim
    return {
        "dim": dim,
        "rank": rank,
        "pct_of_original": round(100.0 * ratio, 1),
        "saved_pct": round(100.0 * (1.0 - ratio), 1),
        "worthwhile": ratio < 1.0,
    }


def prune(params_b, sparsity, bits=16.0):
    """Stored size at a sparsity level, and whether it helps in practice."""
    if not 0.0 <= sparsity < 1.0:
        raise ValueError("sparsity must be in [0, 1)")
    dense = params_b * 1e9 * bits / 8.0
    sparse = dense * (1.0 - sparsity)
    return {
        "params_b": params_b,
        "sparsity": sparsity,
        "dense_gb": round(dense / 1e9, 2),
        "sparse_gb": round(sparse / 1e9, 2),
        "saved_pct": round(100.0 * sparsity, 1),
        "note": "saves storage only with a sparse format; dense kernels do not speed up",
    }


def plan(params_b, dim=4096, rank=256, sparsity=0.5):
    """The whole picture for one model size."""
    return {
        "params_b": params_b,
        "baseline_gb": round(quant_bytes(params_b, "fp16") / 1e9, 2),
        "quant": quant_table(params_b),
        "low_rank": low_rank(dim, rank),
        "prune": prune(params_b, sparsity),
        "spectral": SPECTRAL_NOTE,
        "disclosure": DISCLOSURE,
    }


def text_plan(result):
    lines = [
        "VOIDASI COMPRESSION PLAN - %.2fB parameters" % result["params_b"],
        "- baseline fp16: %.2f GB" % result["baseline_gb"],
        "",
        "%-9s %9s %10s %9s" % ("quant", "size", "vs fp16", "saved"),
    ]
    for row in result["quant"]:
        lines.append("%-9s %6.2f GB %9.1f%% %8.1f%%"
                     % (row["quant"], row["gb"], row["pct_of_baseline"],
                        row["saved_pct"]))
    lr = result["low_rank"]
    lines += [
        "",
        "low-rank %dx%d at rank %d: %.1f%% of the original (%s)"
        % (lr["dim"], lr["dim"], lr["rank"], lr["pct_of_original"],
           "worthwhile" if lr["worthwhile"] else "larger than the matrix"),
        "pruning %.0f%%: %.2f GB stored (%s)"
        % (result["prune"]["sparsity"] * 100, result["prune"]["sparse_gb"],
           result["prune"]["note"]),
        "",
        result["spectral"],
        "- " + result["disclosure"],
    ]
    return "\n".join(lines)

"""Frequency response of a circuit (closed-form impedances, no simulator)."""
import numpy as np

from . import config


def frequency_grid():
    """Log-spaced grid plus the mask band edges and the extra frequencies."""
    mask = config.mask()
    grid = np.logspace(np.log10(config.F_MIN), np.log10(config.F_MAX),
                       config.N_LOG_FREQ)
    edges = [*mask["passband"], *mask["extra_frequencies"]]
    for low, high in mask["stopbands"]:
        edges += [low, high]
    return np.unique(np.concatenate([grid, edges]))


def impedance(node, f):
    """Complex impedance of a tree at every frequency of ``f`` (recursive)."""
    omega = 2 * np.pi * f
    if node.kind == "R":
        return np.full(f.shape, node.value, dtype=complex)
    if node.kind == "C":
        return 1 / (1j * omega * node.value)
    if node.kind == "L":
        return 1j * omega * node.value
    z_left = impedance(node.left, f)
    z_right = impedance(node.right, f)
    if node.kind == "SERIES":
        return z_left + z_right
    return z_left * z_right / (z_left + z_right)          # PARALLEL


def parallel_load(z_b):
    """Z_B in parallel with the load resistance (``None`` or inf: no load)."""
    load = config.LOAD_RESISTANCE
    if load is None or not np.isfinite(load):
        return z_b
    with np.errstate(all="ignore"):
        return z_b * load / (z_b + load)


def transfer(tree_a, tree_b, f):
    """Vs/Ve = Z_BL / (Rs + Z_A + Z_BL), with Z_BL = Z_B // RL.

    With the default Rs = 0 and no load this is the ideal divider
    Z_B / (Z_A + Z_B) of the paper."""
    z_a = impedance(tree_a, f) + config.SOURCE_RESISTANCE
    z_b = parallel_load(impedance(tree_b, f))
    with np.errstate(all="ignore"):
        return z_b / (z_a + z_b)


def gain_db(h):
    """Gain in dB; absurd values are mapped to safe bounds (floor: -240 dB)."""
    magnitude = np.nan_to_num(np.abs(h), nan=0.0, posinf=1e6)
    return 20 * np.log10(np.maximum(magnitude, 1e-12))


def gain_curve(tree_a, tree_b, f=None):
    """Return ``(frequencies, gain in dB)`` of a circuit."""
    if f is None:
        f = frequency_grid()
    with np.errstate(all="ignore"):
        h = transfer(tree_a, tree_b, f)
    return f, gain_db(h)

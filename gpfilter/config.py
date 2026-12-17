"""All tunable parameters of the project.

Other modules read these values at call time (``config.NAME``), so an
experiment can change them temporarily with :func:`override`::

    with config.override(MAX_DEPTH=3, PENALTY_PER_NODE=0.0):
        ...  # runs here use depth 3 and no complexity penalty
"""
from contextlib import contextmanager

# ---------------------------------------------------------------- components
COMPONENTS = ["R", "C", "L"]            # kinds allowed as tree leaves
VALUE_RANGES = {                         # sampled log-uniformly
    "R": (10.0, 1e6),                    # ohm
    "C": (100e-12, 10e-6),               # farad
    "L": (10e-6, 100e-3),                # henry
}
MAX_DEPTH = 4                            # maximum depth of each tree

# --------------------------------------------------------------- test points
F_MIN, F_MAX = 10.0, 100e3               # Hz
N_LOG_FREQ = 52                          # log-spaced points; band edges are added

# ------------------------------------------------------------- frequency mask
# passband      : (f_low, f_high) in Hz, gain must lie in passband_gain (dB)
# stopbands     : list of (f_low, f_high), gain must stay below stopband_max_gain
# extra_frequencies : additional test points (50 Hz = mains hum)
MASKS = {
    "lowpass": {                         # target of the NCITIS'26 paper
        "passband": (10.0, 500.0),
        "passband_gain": (-1.0, 0.0),
        "stopbands": [(5e3, 100e3)],
        "stopband_max_gain": -30.0,
        "extra_frequencies": [50.0],
    },
    "lowpass_paper_run": {               # EXACT mask of the runs behind the paper's tables
        "passband": (10.0, 500.0),       # (see README, "Known discrepancy"): its stopband
        "passband_gain": (-1.0, 0.0),    # list contains (0, 0), i.e. an unintended check
        "stopbands": [(0.0, 0.0), (5e3, 100e3)],   # at f = 0 Hz (56 test points, not 52)
        "stopband_max_gain": -30.0,
        "extra_frequencies": [50.0],
    },
    "bandpass": {                        # voice band-pass (earlier study)
        "passband": (300.0, 3400.0),
        "passband_gain": (-3.0, 0.0),
        "stopbands": [(10.0, 60.0), (10e3, 100e3)],
        "stopband_max_gain": -15.0,
        "extra_frequencies": [50.0],
    },
}
MASK_NAME = "lowpass"


def mask():
    """Return the active mask (a dict, see ``MASKS``)."""
    return MASKS[MASK_NAME]


# ------------------------------------------------- source and load impedance
# The divider is ideal by default (Rs = 0, no load), which is what the NCITIS'26
# paper uses. A real audio chain adds a source resistance in series with tree A
# and a load resistance in parallel with tree B:
#     Vs/Ve = Z_BL / (Rs + Z_A + Z_BL),   Z_BL = Z_B // RL
# Use it with ``config.override(**config.AUDIO_CHAIN)``.
SOURCE_RESISTANCE = 0.0                  # ohm, in series with tree A
LOAD_RESISTANCE = None                   # ohm, in parallel with tree B (None = open)
AUDIO_CHAIN = {                          # line output -> sound-card input
    "SOURCE_RESISTANCE": 600.0,
    "LOAD_RESISTANCE": 10e3,
}

# ------------------------------------------------------- genetic algorithm
POPULATION_SIZE = 200
N_GENERATIONS = 100
CROSSOVER_RATE = 0.80
MUTATION_RATE = 0.15                     # per tree
N_ELITES = 2
TOURNAMENT_SIZE = 3
SEED = 42

# ------------------------------------------------------------------ fitness
PENALTY_PER_NODE = 0.1                   # lambda in F = E + lambda * N
MAX_ERROR_PER_POINT = 100.0              # dB, cap on the violation at one frequency
SUCCESS_THRESHOLD = 1e-9                 # mask error below this counts as success


@contextmanager
def override(**params):
    """Temporarily change parameters; they are restored on exit."""
    unknown = [name for name in params if name not in globals()]
    if unknown:
        raise AttributeError(f"unknown config parameter(s): {unknown}")
    saved = {name: globals()[name] for name in params}
    globals().update(params)
    try:
        yield
    finally:
        globals().update(saved)

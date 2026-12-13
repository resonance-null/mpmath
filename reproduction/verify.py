"""Compare two pinned Git trees using a fresh Python process per tree.
Run with python3 -I reproduction/verify.py from the evidence checkout.
"""

import subprocess
import sys
import types
from fractions import Fraction
from itertools import combinations_with_replacement
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BASE = "da32e879c3295bab9cdec793023433903b05b57f"
FIX = "423baf1d6ee768d9083fe130d03d9e4b53366901"
BEFORE = "--before" in sys.argv
NAME = "mpmath"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def setup(name):
    assert name == NAME
    rev = BASE if BEFORE else FIX
    print("base" if BEFORE else "patch", rev, flush=True)
    import io
    import tarfile

    # Export versioned source files only. The caller's working tree is untouched.
    payload = git("archive", "--format=tar", rev, NAME)
    target = Path(sys.argv[-1])
    with tarfile.open(fileobj=io.BytesIO(payload)) as archive:
        archive.extractall(target, filter="data")
    sys.path.insert(0, str(target))
    # Build metadata only, for the uninstalled source tree.
    info = types.ModuleType(NAME + "._version")
    info.__version__ = "1.5.dev0"
    info.__commit_id__ = rev
    sys.modules[info.__name__] = info
    pkg = __import__(NAME)
    assert Path(pkg.__file__).resolve().is_relative_to(target)
    return pkg


def report(label, outcomes):
    outcomes = list(outcomes)
    misses = sum(not ok for ok in outcomes)
    print(f"{label}: {misses} discrepancies / {len(outcomes)}")
    assert outcomes and (misses > 0 if BEFORE else misses == 0)


def pi_bracket():
    # Machin's identity, 16 atan(1/5) - 4 atan(1/239), bounded by
    # consecutive partial sums of each alternating series. No mp arithmetic.
    def bracket(k):
        lo = sum(Fraction((-1) ** j, (2 * j + 1) * k ** (2 * j + 1)) for j in range(40))
        return lo, lo + Fraction(1, 81 * k**81)

    a, b = bracket(5)
    c, d = bracket(239)
    return 16 * a - 4 * d, 16 * b - 4 * c


def dyadic(raw):
    sign, mantissa, exponent, _ = raw
    assert mantissa > 0
    return (-1) ** sign * mantissa * Fraction(2) ** exponent


def angles():
    m = setup("mpmath")
    mp, iv = m.mp, m.iv

    def cases():
        for prec in (24, 53, 113):
            iv.prec = prec
            for a, b in combinations_with_replacement((-4, -2, -1), 2):
                for lo, hi in (
                    (-2, 0),
                    (-1, 0),
                    (-2, -1),
                    (0, 0),
                    (-1, 1),
                    (0, 1),
                    (1, 2),
                ):
                    x, y = iv.mpf([a, b]), iv.mpf([lo, hi])
                    for r in [iv.atan2(y, x), iv.arg(iv.mpc(x, y))]:
                        with mp.workprec(prec + 150):
                            # x < 0 and y = 0 requires the +pi branch. Just below
                            # the axis the values approach -pi from above.
                            samples = [
                                mp.atan2(v, u)
                                for u in (a, b, (a + b) / 2)
                                for v in (lo, hi, (lo + hi) / 2)
                            ]
                            if lo < 0 <= hi:
                                samples.append(mp.atan2(-mp.power(2, -prec - 30), a))
                            yield r.a <= r.b and all(r.a <= t <= r.b for t in samples)

    print("Example angle:", iv.atan2(iv.mpf([-1, 0]), -1))
    report("mpmath atan2 / arg boxes", cases())
    lo, hi = pi_bracket()
    assert 3 < lo < hi < 4 and hi - lo < Fraction(1, 2**160)
    for prec in (24, 53, 113):
        iv.prec = prec
        for r in (iv.atan2(iv.mpf([-1, 0]), -1), iv.arg(iv.mpc(-1, [-1, 0]))):
            a, b = map(dyadic, r._mpi_)
            # The returned endpoints enclose both limits, with less than
            # one ulp of slack on each side at pi in [2,4).
            ulp = Fraction(4, 2**prec)
            assert ((-lo - ulp < a <= -hi) and (hi <= b < lo + ulp)) != BEFORE
    print(
        "Machin rational bound, both APIs at 24/53/113 bits:",
        "fails" if BEFORE else "passes",
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions must be enabled")
    if len(sys.argv) == 1:
        if git("rev-parse", FIX + "^").decode().strip() != BASE:
            raise RuntimeError("The patch has a different base")
        for flag in ("--before", "--after"):
            with TemporaryDirectory() as work:
                subprocess.run([sys.executable, "-I", __file__, flag, work], check=True)
    elif len(sys.argv) == 3 and sys.argv[1] in ("--before", "--after"):
        angles()
    else:
        raise SystemExit("Run without arguments")

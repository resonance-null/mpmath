# The point y = 0 changes the enclosure of atan2

[Base revision](https://github.com/mpmath/mpmath/commit/da32e879c3295bab9cdec793023433903b05b57f) · [Patch and regression](https://github.com/resonance-null/mpmath/commit/423baf1d6ee768d9083fe130d03d9e4b53366901) · [Recorded output](results.txt)

```python
from mpmath import iv
print(iv.atan2(iv.mpf([-1, 0]), -1))
```

The base returns endpoints near `[3.14159, -2.35619]`, in reverse order. At `x = -1`, negative y approaching zero gives an angle approaching −π. The endpoint y = 0 itself gives +π. A single closed real interval enclosing both must span [−π, π].

After the earlier axis and half-plane checks, the lower-half-plane formula applies only if the upper y endpoint is **strictly negative**. Equality now takes the branch returning outward-rounded ±π. A box strictly below the axis keeps its tighter enclosure.

The replay checks both `iv.atan2` and `iv.arg` at 24, 53 and 113 bits. Higher-precision scalar samples from the same library detect **72 failures in 252 checks before and 0 after**. Sampling alone cannot certify the interval.

A second check uses exact rational arithmetic. Two consecutive partial sums bracket each arctangent in Machin's identity, π = 16 atan(1/5) − 4 atan(1/239). Comparing the raw dyadic endpoints against this independent bracket verifies both signs and less than one unit in the last place of excess width per endpoint for the example at all three precisions.

## Reproduce both revisions

Tested with Git, Python 3.13.7 and the following dependencies. Python standard library only. The runner supplies version metadata for the uninstalled mpmath trees.

```sh
git clone --depth 3 --single-branch --branch codex/atan2-negative-axis-evidence https://github.com/resonance-null/mpmath.git
cd mpmath
python3 -I reproduction/verify.py
```

[The runner](verify.py) checks that the patch is a direct child of the pinned base, then tests both in separate processes. The evidence branch contains these extra verification files. The linked patch commit contains only the proposed source and regression changes.

## Separate test run

29 tests passed in the interval test file. The new regression also checks a box spanning the imaginary axis. These counts refer to focused tests run separately from the replay above.

OpenAI Codex (GPT-6) generated the patch, tests, reproduction code and this technical note. This is a fork research record. No human review or upstream acceptance is claimed.

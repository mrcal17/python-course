# Profiling Notes

Fill this in as you work. The point is not a polished writeup — it's to
force you to articulate what you saw, what you changed, and what moved.
Next time you inherit slow code, this is the shape of notes you'll want.

---

## 1. Baseline

**Command used to measure:**

```
# e.g. python -c "import time; from slow import analyze; t0=time.perf_counter(); analyze('...'); print(time.perf_counter()-t0)"
```

**Baseline time on the medium fixture:** _____ seconds

**Inputs used:** (which fixture, how many records)

---

## 2. cProfile — top of `tottime`

Sort by `tottime`, top ~5 rows. Paste the output (trim file paths):

```
# ncalls   tottime   percall   cumtime   percall  filename:lineno(function)
# ...
```

Which rows surprised you? Which did you expect?

---

## 3. cProfile — top of `cumtime`

Sort by `cumtime`, top ~5 rows. Paste the output:

```
# ...
```

---

## 4. Bottlenecks identified

For each bottleneck, write one line naming what it is and one line
naming the fix you plan.

- Bottleneck 1: _____
  Fix: _____
- Bottleneck 2: _____
  Fix: _____
- Bottleneck 3: _____
  Fix: _____
- (add more rows if you found more)

---

## 5. Change log

One row per change. After each change, re-measure with the same command
as the baseline.

| # | Change | Time (s) | Speedup vs baseline | Kept? |
|---|--------|----------|---------------------|-------|
| 1 |        |          |                     |       |
| 2 |        |          |                     |       |
| 3 |        |          |                     |       |
| 4 |        |          |                     |       |

Any changes you reverted? Why?

---

## 6. Final numbers

- Final time: _____ s
- Total speedup vs baseline: _____ x
- Hit target (5x)? yes / no
- Which fixture? _____

---

## 7. Things you'd want to check next

If you spent more time on this, what would you look at? (examples:
line-by-line profile of the remaining hot function, memory behavior under
`tracemalloc`, whether `py-spy` sees something `cProfile` doesn't.)

---

## 8. One thing you learned

One sentence. What did this exercise teach you that you wouldn't have
guessed before profiling?

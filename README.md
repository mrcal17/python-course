# Python: Past Basics

A self-study course for intermediate-to-advanced Python, covering the territory between "I know for loops" and "I'm fluent in metaclasses and PyTorch."

## What's covered

48 modules across 10 tiers:

1. **Idiom fluency** — data model, sequences, comprehensions, dicts/sets, strings/bytes/unicode
2. **Functions** — mechanics, closures, decorators, recursion, iterators/generators
3. **Object-oriented Python** — classes, dataclasses, descriptors, MRO, operator overloading, context managers
4. **Trees, graphs, algorithms** — recursive structures, traversals, graphs, heaps, DP
5. **Type system** — hints, generics/variance, mypy/pyright
6. **Concurrency** — GIL, concurrent.futures, asyncio
7. **Metaprogramming** — dynamic attributes, descriptors, __init_subclass__, metaclasses
8. **Performance & internals** — profiling, NumPy, numba/Cython, CPython internals
9. **Real-world** — exceptions, testing, packaging, logging
10. **PyTorch** — tensors, shapes, broadcasting, indexing, einsum/einops, Dataset/DataLoader, autograd gotchas

Each module: a landing page + 5–8 sub-sections + a 25-question quiz (gated at 100%) + a capstone build.

## Tech

Astro v5 · MDX · React · TypeScript · Tailwind · Pyodide (in-browser Python via WASM).

## Run it

```bash
npm install
npm run dev
```

Visit `http://127.0.0.1:4321/`.

## Progress

Per-section + per-quiz completion tracked in localStorage. The homepage shows a collapsible outline; ✅ appears next to read sections, passed quizzes, and fully-complete modules.

## Build

```bash
npm run build       # static output in dist/
npm run preview     # preview the build
```

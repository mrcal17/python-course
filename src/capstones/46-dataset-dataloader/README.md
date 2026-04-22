# Module 46 Capstone: A custom Dataset + DataLoader pipeline

## Goal

Build a small text-classification data-loading pipeline from scratch: a map-style `Dataset` that tokenizes and pads, a `DataLoader` factory with optional weighted sampling for class imbalance, a custom `collate_fn` that batches ids, labels, and lengths, and an `IterableDataset` that correctly shards a `.jsonl` file across DataLoader workers. By the end you'll have written every moving part of the real data-loading code you'd ship alongside a language model or classifier — no `transformers`, no helpers, just `torch.utils.data` and the protocols from this module.

## Why it matters

In production training loops, the Dataset/DataLoader layer is the part that most often limits throughput once the model is debugged, and the part that's most commonly wrong in subtle ways: silent class imbalance, workers duplicating the entire stream, padding that breaks mean-pooling, collate functions that drop the lengths tensor. Building each piece once — correctly, with tests that actually check disjoint-and-complete sharding and class-balance sampling — is what gives you the pattern to reach for later, when the real dataset is 400GB of compressed JSONL and the bug is "loss is weirdly flat."

## What to build

### 1. `TextClassificationDataset` (map-style)

```python
class TextClassificationDataset(torch.utils.data.Dataset):
    def __init__(
        self,
        texts: list[str],
        labels: list[int],
        vocab: dict[str, int],
        max_len: int,
        pad_id: int = 0,
        unk_id: int = 1,
    ) -> None: ...

    def __len__(self) -> int: ...

    def __getitem__(self, i: int) -> dict[str, torch.Tensor]:
        """
        Returns {
            "ids":    LongTensor of shape (max_len,) — tokenized, truncated and right-padded,
            "label":  LongTensor scalar — the class label,
            "length": LongTensor scalar — true token count BEFORE padding, capped at max_len.
        }
        """
```

Tokenization rule: split the text on whitespace (`text.split()`), map each token to `vocab[token]` or `unk_id` if absent, truncate to `max_len`, then right-pad with `pad_id` to exactly `max_len`.

### 2. `make_dataloader`

```python
def make_dataloader(
    dataset: TextClassificationDataset,
    batch_size: int,
    shuffle: bool,
    balance_by_label: bool = False,
) -> torch.utils.data.DataLoader: ...
```

Rules:

- If `balance_by_label=False`: if `shuffle=True`, use a `RandomSampler`; if `shuffle=False`, use `SequentialSampler`. Pass the sampler explicitly; do not pass `shuffle=`.
- If `balance_by_label=True`: build per-sample weights as `1 / class_count[label_i]` and use `WeightedRandomSampler(weights, num_samples=len(dataset), replacement=True)`. `shuffle` is ignored in this mode.
- Always pass your own `collate_fn` (see below) — don't rely on `default_collate`.

### 3. Custom `collate_fn`

The collate function takes a list of sample dicts and returns a single batched dict:

```python
def collate_batch(batch: list[dict]) -> dict[str, torch.Tensor]:
    """
    Returns {
        "ids":     LongTensor of shape (B, max_len),
        "labels":  LongTensor of shape (B,),
        "lengths": LongTensor of shape (B,),
    }
    """
```

Because the dataset already pads to a fixed `max_len`, you can `torch.stack` the `ids` tensors directly — no `pad_sequence` needed here. Labels and lengths stack into 1-D tensors.

### 4. `StreamingDataset` (iterable)

```python
class StreamingDataset(torch.utils.data.IterableDataset):
    def __init__(self, path: str, parser: Callable[[str], dict]) -> None: ...
    def __iter__(self) -> Iterator[dict]: ...
```

Open the `.jsonl` file inside `__iter__` (not `__init__`) and yield `parser(line)` for each line. Shard across workers using `torch.utils.data.get_worker_info()` with the modulo rule: worker `w` out of `N` yields only lines where `line_index % N == w`. In single-process mode (`get_worker_info() is None`), yield every line.

## Rules

- Python 3.12+.
- PyTorch required.
- All tests in `tests.py` must pass. Expect tests to use `num_workers=2` for the sharding check; your `StreamingDataset` must correctly shard in that mode.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — truncation and padding in one pass</summary>

Tokenize by mapping each space-split token through the vocab, stopping once you have `max_len` ids. Then extend with `pad_id` until you reach `max_len`. The `length` is `min(len(tokens), max_len)`, computed *before* padding. Stick with plain Python lists until the very end, then wrap with `torch.tensor(..., dtype=torch.long)`.

</details>

<details>
<summary>Hint 2 — sampler selection</summary>

There are three cases: balanced (`WeightedRandomSampler`), unbalanced + shuffle (`RandomSampler`), unbalanced + no shuffle (`SequentialSampler`). Import them from `torch.utils.data`. In every case, pass the constructed sampler via `sampler=` in the `DataLoader` call, and do *not* also pass `shuffle=` (it raises `ValueError`).

</details>

<details>
<summary>Hint 3 — per-class weights</summary>

`collections.Counter(dataset.labels)` gives you `{class: count}`. For each sample, the weight is `1.0 / counts[label_i]`. A list comprehension over the labels list is enough. Pass `num_samples=len(dataset)` and `replacement=True` to `WeightedRandomSampler`.

</details>

<details>
<summary>Hint 4 — `StreamingDataset` sharding</summary>

Inside `__iter__`, call `torch.utils.data.get_worker_info()`. If the result is `None`, you're in the main process (no workers) — yield everything. Otherwise, extract `info.id` and `info.num_workers`, and when iterating lines use `enumerate(file)` — yield only when `line_number % num_workers == worker_id`.

</details>

<details>
<summary>Hint 5 — why open the file lazily</summary>

If you open the file in `__init__`, the file handle becomes part of `self`, which PyTorch tries to pickle when sending the dataset to each worker. Open file handles are not picklable — you'll get a `TypeError: cannot pickle '_io.TextIOWrapper' object` at loader construction. Opening inside `__iter__` means each worker opens its own handle from the path string, which is picklable fine.

</details>

## Reference

See the lecture for concept refreshers: `../../src/content/modules/46-dataset-dataloader/`

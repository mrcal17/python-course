from __future__ import annotations

import json
import os
import tempfile
from collections import Counter

import torch
from torch.utils.data import DataLoader, SequentialSampler, RandomSampler, WeightedRandomSampler

from starter import (
    TextClassificationDataset,
    StreamingDataset,
    collate_batch,
    make_dataloader,
)


# ---------- fixtures ----------

VOCAB = {
    "<pad>": 0,
    "<unk>": 1,
    "the":   2,
    "cat":   3,
    "dog":   4,
    "sat":   5,
    "on":    6,
    "mat":   7,
    "ran":   8,
    "fast":  9,
}

TEXTS = [
    "the cat sat on the mat",
    "the dog ran fast",
    "cat",
    "the dog sat on the cat",
]
LABELS = [0, 1, 0, 1]


def _make_ds(max_len: int = 8) -> TextClassificationDataset:
    return TextClassificationDataset(TEXTS, LABELS, VOCAB, max_len=max_len)


# ---------- Dataset: __len__ / __getitem__ basics ----------

def test_dataset_len():
    ds = _make_ds()
    assert len(ds) == 4


def test_getitem_returns_dict_with_required_keys():
    ds = _make_ds()
    sample = ds[0]
    assert set(sample.keys()) == {"ids", "label", "length"}


def test_getitem_ids_are_long_tensor_of_max_len():
    ds = _make_ds(max_len=8)
    sample = ds[0]
    assert isinstance(sample["ids"], torch.Tensor)
    assert sample["ids"].dtype == torch.long
    assert sample["ids"].shape == (8,)


def test_getitem_label_is_scalar_long_tensor():
    ds = _make_ds()
    sample = ds[0]
    assert isinstance(sample["label"], torch.Tensor)
    assert sample["label"].dtype == torch.long
    assert sample["label"].ndim == 0


def test_getitem_length_is_scalar_long_tensor():
    ds = _make_ds()
    sample = ds[0]
    assert isinstance(sample["length"], torch.Tensor)
    assert sample["length"].dtype == torch.long
    assert sample["length"].ndim == 0


# ---------- Tokenization correctness ----------

def test_tokenization_maps_to_vocab_ids():
    ds = _make_ds(max_len=8)
    # "the cat sat on the mat" -> [2, 3, 5, 6, 2, 7]
    ids = ds[0]["ids"].tolist()
    assert ids[:6] == [2, 3, 5, 6, 2, 7]


def test_tokenization_right_pads_with_pad_id():
    ds = _make_ds(max_len=8)
    # "the dog ran fast" -> [2, 4, 8, 9] + [0]*4
    ids = ds[1]["ids"].tolist()
    assert ids == [2, 4, 8, 9, 0, 0, 0, 0]


def test_tokenization_short_sample_length():
    ds = _make_ds(max_len=8)
    # "cat" has length 1
    assert ds[2]["length"].item() == 1


def test_tokenization_length_before_padding():
    ds = _make_ds(max_len=8)
    # "the dog ran fast" has 4 tokens
    assert ds[1]["length"].item() == 4


def test_tokenization_unknown_token_uses_unk():
    texts = ["the banana"]
    labels = [0]
    ds = TextClassificationDataset(texts, labels, VOCAB, max_len=4)
    # "the" -> 2, "banana" -> <unk>=1
    assert ds[0]["ids"].tolist()[:2] == [2, 1]


def test_tokenization_truncates_to_max_len():
    ds = _make_ds(max_len=3)
    # "the cat sat on the mat" truncated to 3 tokens
    ids = ds[0]["ids"].tolist()
    assert ids == [2, 3, 5]


def test_tokenization_length_capped_at_max_len():
    ds = _make_ds(max_len=3)
    # "the cat sat on the mat" has 6 tokens but max_len=3
    assert ds[0]["length"].item() == 3


def test_getitem_label_value():
    ds = _make_ds()
    assert ds[0]["label"].item() == 0
    assert ds[1]["label"].item() == 1


# ---------- collate_batch ----------

def test_collate_returns_required_keys():
    ds = _make_ds(max_len=8)
    batch = [ds[0], ds[1], ds[2]]
    out = collate_batch(batch)
    assert set(out.keys()) == {"ids", "labels", "lengths"}


def test_collate_ids_shape():
    ds = _make_ds(max_len=8)
    batch = [ds[0], ds[1], ds[2]]
    out = collate_batch(batch)
    assert out["ids"].shape == (3, 8)
    assert out["ids"].dtype == torch.long


def test_collate_labels_shape_and_dtype():
    ds = _make_ds(max_len=8)
    batch = [ds[0], ds[1], ds[2]]
    out = collate_batch(batch)
    assert out["labels"].shape == (3,)
    assert out["labels"].dtype == torch.long
    assert out["labels"].tolist() == [0, 1, 0]


def test_collate_lengths_shape_and_values():
    ds = _make_ds(max_len=8)
    batch = [ds[0], ds[1], ds[2]]
    out = collate_batch(batch)
    assert out["lengths"].shape == (3,)
    assert out["lengths"].dtype == torch.long
    # "the cat sat on the mat" -> 6, "the dog ran fast" -> 4, "cat" -> 1
    assert out["lengths"].tolist() == [6, 4, 1]


# ---------- DataLoader: end-to-end batch shapes ----------

def test_dataloader_yields_correct_batch_shape():
    ds = _make_ds(max_len=8)
    loader = make_dataloader(ds, batch_size=2, shuffle=False)
    b = next(iter(loader))
    assert b["ids"].shape == (2, 8)
    assert b["labels"].shape == (2,)
    assert b["lengths"].shape == (2,)


def test_dataloader_no_shuffle_is_sequential():
    ds = _make_ds(max_len=8)
    loader = make_dataloader(ds, batch_size=4, shuffle=False)
    b = next(iter(loader))
    assert b["labels"].tolist() == LABELS


def test_dataloader_shuffle_true_uses_random_sampler_not_shuffle_kwarg():
    # Should not raise (which would happen if shuffle=True + sampler= were both passed)
    ds = _make_ds(max_len=8)
    loader = make_dataloader(ds, batch_size=2, shuffle=True)
    # Constructor succeeded; confirm the sampler type is correct.
    assert isinstance(loader.sampler, RandomSampler)


def test_dataloader_no_shuffle_uses_sequential_sampler():
    ds = _make_ds(max_len=8)
    loader = make_dataloader(ds, batch_size=2, shuffle=False)
    assert isinstance(loader.sampler, SequentialSampler)


# ---------- WeightedRandomSampler: class balance ----------

def test_balanced_sampler_type():
    ds = _make_ds(max_len=8)
    loader = make_dataloader(ds, batch_size=2, shuffle=False, balance_by_label=True)
    assert isinstance(loader.sampler, WeightedRandomSampler)


def test_balanced_sampler_rebalances_imbalanced_dataset():
    # 90 samples of class 0, 10 samples of class 1.
    texts = ["the cat"] * 90 + ["the dog"] * 10
    labels = [0] * 90 + [1] * 10
    ds = TextClassificationDataset(texts, labels, VOCAB, max_len=4)

    torch.manual_seed(0)
    loader = make_dataloader(ds, batch_size=len(ds), shuffle=False, balance_by_label=True)

    # Draw one full-size batch; across many samples we expect ~50/50 class frequencies.
    # With replacement=True and weights 1/count, expected counts are equal per class.
    # Run a few epochs to average out noise.
    seen = Counter()
    for _ in range(10):
        for b in loader:
            seen.update(b["labels"].tolist())
    # Both classes should be drawn a comparable number of times. With a truly balanced
    # sampler on a 90/10 dataset, P(class 1) = 0.5 — so we'd see roughly equal counts.
    # Allow a very generous tolerance to account for randomness.
    n = sum(seen.values())
    p1 = seen[1] / n
    assert 0.35 < p1 < 0.65, f"expected ~0.5, got p(class 1)={p1}"


def test_balanced_sampler_weights_formula():
    # With classes 0:100, 1:100, weights should all be equal -> frequencies ~50/50.
    # With classes 0:50, 1:100, weights 1/count give class 0 weight 1/50, class 1 weight 1/100.
    # Per-class total weight: 50 * (1/50) = 1, 100 * (1/100) = 1 -> equal marginal prob.
    texts = ["the cat"] * 50 + ["the dog"] * 100
    labels = [0] * 50 + [1] * 100
    ds = TextClassificationDataset(texts, labels, VOCAB, max_len=4)

    torch.manual_seed(1)
    loader = make_dataloader(ds, batch_size=len(ds), shuffle=False, balance_by_label=True)
    seen = Counter()
    for _ in range(10):
        for b in loader:
            seen.update(b["labels"].tolist())
    n = sum(seen.values())
    p1 = seen[1] / n
    assert 0.35 < p1 < 0.65, f"expected ~0.5 after rebalancing, got {p1}"


# ---------- StreamingDataset: worker sharding ----------

def _write_jsonl(tmp_path: str, n: int) -> str:
    path = os.path.join(tmp_path, "data.jsonl")
    with open(path, "w") as f:
        for i in range(n):
            f.write(json.dumps({"idx": i}) + "\n")
    return path


def _parse(line: str) -> dict:
    return json.loads(line)


def test_streaming_dataset_single_process_yields_all():
    with tempfile.TemporaryDirectory() as tmp:
        path = _write_jsonl(tmp, 20)
        ds = StreamingDataset(path, _parse)
        items = list(ds)
        assert [it["idx"] for it in items] == list(range(20))


def test_streaming_dataset_num_workers_0_dataloader():
    # With num_workers=0, get_worker_info() is None inside __iter__.
    with tempfile.TemporaryDirectory() as tmp:
        path = _write_jsonl(tmp, 15)
        ds = StreamingDataset(path, _parse)
        loader = DataLoader(ds, batch_size=5, num_workers=0, collate_fn=lambda b: b)
        collected = []
        for batch in loader:
            for item in batch:
                collected.append(item["idx"])
        assert sorted(collected) == list(range(15))


def test_streaming_dataset_two_workers_disjoint_and_complete():
    # The core sharding test: with num_workers=2, across both workers every
    # sample must appear exactly once.
    with tempfile.TemporaryDirectory() as tmp:
        path = _write_jsonl(tmp, 30)
        ds = StreamingDataset(path, _parse)
        loader = DataLoader(
            ds,
            batch_size=5,
            num_workers=2,
            collate_fn=lambda b: b,
        )
        collected = []
        for batch in loader:
            for item in batch:
                collected.append(item["idx"])
        # Disjoint: no duplicates. Complete: exactly once each.
        assert sorted(collected) == list(range(30))
        assert len(collected) == len(set(collected)) == 30


def test_streaming_dataset_picklable_for_worker_startup():
    # Opening the file in __init__ would make the dataset un-picklable,
    # which causes DataLoader(num_workers=2) to crash.
    # Reaching this test's body (after construction) confirms __init__ stored only the path.
    import pickle

    with tempfile.TemporaryDirectory() as tmp:
        path = _write_jsonl(tmp, 5)
        ds = StreamingDataset(path, _parse)
        # Must be picklable — if the user opened the file in __init__ this will raise.
        pickle.dumps(ds)

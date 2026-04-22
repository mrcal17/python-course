from __future__ import annotations

from typing import Callable, Iterator

import torch
from torch.utils.data import (
    DataLoader,
    Dataset,
    IterableDataset,
)


class TextClassificationDataset(Dataset):
    """
    Map-style dataset for (text, label) pairs with fixed-length tokenization.

    __getitem__(i) should return:
        {
          "ids":    LongTensor of shape (max_len,),  # right-padded with pad_id
          "label":  LongTensor scalar,
          "length": LongTensor scalar,               # true length BEFORE padding,
                                                     # capped at max_len
        }
    """

    def __init__(
        self,
        texts: list[str],
        labels: list[int],
        vocab: dict[str, int],
        max_len: int,
        pad_id: int = 0,
        unk_id: int = 1,
    ) -> None:
        self.texts = texts
        self.labels = labels
        self.vocab = vocab
        self.max_len = max_len
        self.pad_id = pad_id
        self.unk_id = unk_id

    def __len__(self) -> int:
        raise NotImplementedError

    def __getitem__(self, i: int) -> dict[str, torch.Tensor]:
        raise NotImplementedError


def collate_batch(batch: list[dict]) -> dict[str, torch.Tensor]:
    """
    Stack a list of per-sample dicts into a batched dict:

        {
          "ids":     LongTensor of shape (B, max_len),
          "labels":  LongTensor of shape (B,),
          "lengths": LongTensor of shape (B,),
        }
    """
    raise NotImplementedError


def make_dataloader(
    dataset: TextClassificationDataset,
    batch_size: int,
    shuffle: bool,
    balance_by_label: bool = False,
) -> DataLoader:
    """
    Wire up a DataLoader with the right sampler:

      - balance_by_label=True  -> WeightedRandomSampler with weights = 1/count[label]
      - balance_by_label=False, shuffle=True  -> RandomSampler
      - balance_by_label=False, shuffle=False -> SequentialSampler

    Always use collate_batch as the collate_fn.
    """
    raise NotImplementedError


class StreamingDataset(IterableDataset):
    """
    IterableDataset that reads a .jsonl file line-by-line and yields parser(line).

    Must correctly shard across DataLoader workers using get_worker_info():
      - single-process (info is None): yield every line
      - multi-worker: worker w of N yields only lines where index % N == w

    Open the file inside __iter__, NOT __init__, so the dataset stays picklable.
    """

    def __init__(self, path: str, parser: Callable[[str], dict]) -> None:
        self.path = path
        self.parser = parser

    def __iter__(self) -> Iterator[dict]:
        raise NotImplementedError

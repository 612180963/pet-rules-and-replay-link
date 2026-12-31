# Sample Rank Audit

Count subject appearances across complete, single-part samples using Python 3.10+ and its standard library. Run the synthetic tests with `python -B -m unittest -v` from this directory.

```python
from sample_rank import Sample, audit

samples = [Sample("clip-1", "segment-1", 1, True),
           Sample("clip-2", "segment-2", 1, True)]
denominator, rows = audit(samples, [("clip-1", "A")], subjects=["A", "B"])
```

The result has two samples. A appears once, with rate 1/2 and rank 1. B has a true zero and no rank. An empty denominator yields unknown counts and rates for the supplied subject list. Each subject counts at most once per retained record. Equal nonzero counts share a rank, so two first places are followed by third place.

Group samples before calling the function. Supply reviewed completeness and duplicate flags, stable identifiers, and only confirmed observations. Exact identity pairs are folded. Competing eligible record-to-segment mappings raise an error. Normalize confirmed aliases before counting. The function does not infer duplicates, verify footage, assign periods, or claim population-wide prevalence.

## Timeline verification

`verify_timeline` independently accumulates one set of confirmed subject observations per step. Pass half-open frame intervals from the expected schedule and `RankFrame` rows from the rendered manifest. The verifier checks each step number, exact interval, displayed count and competition rank, including everyone tied at or above the third-place cutoff. It returns all detected differences, or an empty list on a match. A step with no observations is valid and still advances the denominator. No time inference, media decoding or OCR is performed. Pixel checks are a separate concern. See `test_rank_timeline.py` for a complete input example.


## 样本统计与逐步榜单核验

先按统计范围分组，标记完整性和已知重复，再用 `audit` 统计。记录和片段必须一一对应。没有有效样本时使用率未知，有样本且确认未出现时才记为零。

动态榜单容易漏掉中途上榜、最后落榜的人。将每一步的观测、计划帧区间和实际榜单清单交给 `verify_timeline`，即可检查遗漏、计数、并列名次和帧区间。并列第三时全部保留。工具核对清单，不读取画面。

## License

The MIT license in this directory covers only this component.

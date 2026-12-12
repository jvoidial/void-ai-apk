# Corpus samples

This directory is for bounded smoke samples, not bulk training data. The
`.gitignore` keeps sample files out of version control.

Fetch a sample with provenance:

```bash
python3 scripts/fetch_corpus_sample.py \
  --dataset HuggingFaceFW/fineweb-edu \
  --config sample-10BT \
  --rows 1000 \
  --out training/corpus/fineweb-edu-1k.jsonl
```

The fetcher writes the JSONL file and a sidecar `.manifest.json` with the
dataset, config, split, licence, attribution, row count, byte count, and
SHA-256.

Validate a labelled SFT dataset with the facet checker:

```bash
voidai facets check training/data/train.jsonl --strict
```

For a full run, stream the dataset with `datasets` or download Parquet shards
to a separate data volume. Do not commit multi-gigabyte corpora to this
repository.

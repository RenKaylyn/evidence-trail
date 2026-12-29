# Evidence Trail

**Which part of a later result depends on a finding that was questioned or withdrawn?**

Evidence Trail follows citations, helps reviewers find the relevant passage and records what happened to a specific finding. A medical librarian might use it to distinguish an estimate that needs checking from a later paper that simply describes a correction.

**[Try the five-minute review on GitHub](TRY.md)** · Decide which report needs a second look. No installation or sign-in required. [Leave public feedback](https://github.com/RenKaylyn/evidence-trail/issues/new?template=reviewer-feedback.yml) or reply directly to whoever invited you.

**Stage** · Public research prototype. The included examples are fictional. No individual-level risk scores, automatic verdicts, external submission or background monitoring. The model connection has been tested with simulated responses. Its scientific accuracy is unmeasured.

Read the [public-interest case and evaluation plan](docs/PUBLIC-INTEREST.md) and [publication checklist](CONTRIBUTING.md) before working with real records. The project is available under the [Apache License 2.0](LICENSE).

## Try it offline

Use Python 3.10 or newer. No package installation, access token, server or model is needed. If you already have the repository, start at the test command in this directory. On systems with multiple Python installations, use the Python 3 command.

```sh
git clone https://github.com/RenKaylyn/evidence-trail.git
cd evidence-trail
python -m unittest discover -v
python trail.py --offline examples/snapshot.json
python review.py examples/snapshot.json --claims examples/claims.json
python ledger.py examples/snapshot.json examples/notes.json
```

Open **run/ledger.html** in a browser. Select indirect citations to see a fictional report that uses two sources differently. One example lacks a passage and remains unresolved. **run/report.html** is the initial citation map. The ledger uses a separate notes file.

## Reopen an existing ledger

In a browser, use both JSON download buttons below the index. Keep both files in a local `private/` folder. This rebuilds the index using the exported citation map and separate notes. The map excludes fetched passages and source annotations beyond basic starting status. Retrieve permitted context separately before asking a model to check a new claim.

```sh
python ledger.py private/citation-map.json private/review-notes.json --out run/rebuilt.html
python review.py private/citation-map.json --out run/restored-index
```

## From a DOI to a private queue

1. Replace YOUR_DOI with a real DOI. The online command queries Europe PMC for records and cited-by links, and Crossref for notices on starting works and selected annotated sources. Look at the warnings before interpreting counts. The APIs can miss updates, duplicates, versions and references. A zero count does not prove absence.
2. The default fetch uses metadata only. For text that you may process, opt in with `--excerpts 5` to try up to five eligible full-text XML lookups. It uses the Europe PMC open-access flag and a PMCID, then looks for matching DOI or PMID references in the markup. Even successful requests can miss tables, supplements and ranges. The XML parser keeps up to five short excerpts per link. Check full context independently.
3. Review the generated index. If needed, run again with the same limits and `--previous run/first/snapshot.json --out run/second`. This compares observed links and notice lists. Index updates can produce apparent changes. Use a fresh output directory each time.

```sh
python trail.py YOUR_DOI --depth 2 --limit 100 --budget 10 --out run/first
python review.py run/first/snapshot.json --out run/first/index
```

Edges run from cited source to citing record. Each work appears once at its shortest distance in `records.jsonl`, with all observed parents retained. Some direct records lead to many indirect records through that source alone. Read these direct records first to check whether the particular finding actually carried forward. This prioritization measures citation reach only. The map supports up to five steps. The claim workflow supports the first two.

## Check a claim

Make a private copy of [examples/claims.json](examples/claims.json). Use keys from the snapshot. Give each finding a stable ID, name the disputed result, outcome, version and relevant table or figure. For a second step, supply the starting work as `upstream`, a source URL and a locator proving that the intermediate work carried that result forward. The software checks for a path and the presence of these fields. A reviewer must verify the content.

```sh
python review.py run/first/snapshot.json --claims private/claims.json --out run/checks
```

Inspect `tasks.jsonl`. With no passages, the next step is source retrieval. To try AI assistance, first verify that an installed Ollama model and runner are configured for offline inference and that use of the material is permitted. The optional client calls 127.0.0.1 on port 11434. The runner controls its own networking. The client does not install models.

```sh
python review.py run/first/snapshot.json --claims private/claims.json --model LOCAL_MODEL --max-calls 5 --out run/trial-1
```

The output `proposals.jsonl` contains proposals only. Missing text gets an unresolved entry without a model request. Tasks past the model call limit with available text stay in the queue. A non-ambiguous proposal requires a quote found verbatim in an input passage. A matching quote can still support the wrong interpretation. A failed model request can leave a partial run. Preserve it, review coverage and retry in a new folder.

Read the paper, relevant notices and supplements. Write a short original note for each checked link following [examples/notes.json](examples/notes.json). Include the outcome, version, evidence location and limitations. The ledger displays one primary role per directed pair. If outcomes differ, describe each in the note and keep separate claim checks. Use `unclear` for unresolved conflicts. A missing note means unassessed. The ledger rejects raw predictions and unsupported links.

```sh
python ledger.py run/first/snapshot.json private/notes.json --out run/decision-log.html
```

## How much did a study contribute?

Use published study weights for **one outcome** and seek an independent reanalysis. For an initial arithmetic check, create a private JSON file with all rows of an additive weighted mean. This is a fictional example.

```json
[
  {"id":"A","weight_percent":20,"effect":1},
  {"id":"B","weight_percent":40,"effect":2},
  {"id":"C","weight_percent":40,"effect":4}
]
```

```sh
python influence.py private/table.json --omit A
```

This gives 2.6 before and 3.0 after removing A while holding the other relative weights constant. The shift is +0.4. Check that the reconstruction matches the published estimate before using it. Only use effects on the original additive scale. Raw ratios, medians and complex models can yield misleading results. Rounded inputs add error. The utility performs no model refitting, interval estimation or significance testing. A full analysis needs a methodologist to reconstruct the model, verify all inputs, handle dependencies, refit and compare uncertainty and conclusions.

## Data handling

Keep `run/` and `private/` local. Snapshots, exports, HTML, prompts and notes can contain source material. The case map may embed excerpts. The separate ledger omits fetched excerpts but still includes publication metadata, links and your own text. Use synthetic examples in issues and pull requests. No findings should be used as clinical advice or as evidence of a person's intent.

## License

Copyright 2026 Evidence Trail contributors.

The original code, documentation and fictional examples in this repository are licensed under the [Apache License, Version 2.0](LICENSE). The SPDX identifier is `Apache-2.0`. Third-party articles, research databases, model weights and private review records remain outside this grant. See [data rights and acknowledgments](CONTRIBUTING.md#data-rights-and-acknowledgments).

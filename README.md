# FATF Case Study Extraction

An AI-assisted pipeline that turns published financial crime cases into a **cited evidence map**: which crimes are documented moving money through which kinds of customers, by which methods, over which payment rails, and where that is written down.

> **Read this first.** The map shows what authorities caught and chose to publish. It does not show how common a method is, and a missing link does not mean the method isn't used. This is not a transaction classifier.

## Status

**Planning and setup. There is no working code yet.** Progress is tracked in [Issues](../../issues), grouped into phases under [Milestones](../../milestones).

The first target (the MVP) is 10–15 English-language mutual evaluation reports (MERs), the country assessments published by FATF and its regional bodies.

## What it will build

Each piece of evidence becomes one *edge*, a chain with a source attached:

```
predicate offense  →  customer segment  →  typology (method)  →  payment rail
                              + country, source pointer, evidence tier, date
```

A made-up example: *drug trafficking → cash-intensive retailer → structured deposits → cross-border wire*, Country X, "Example report, page 84, Box 3.2".

The intended readers are AML investigators, law enforcement and other financial crime compliance professionals.

## Where the evidence comes from

| Source | How it is treated | Phase |
|---|---|---|
| MER case studies | Reported by the country's own authorities | MVP |
| US court records (PACER first) | Convictions only, including guilty pleas. Names are removed. | After MVP |
| Typology reports | Published by FATF and similar bodies | After MVP |
| Long-form investigative journalism | A short list of vetted outlets. Treated as an allegation unless a court outcome is linked. | After MVP |
| News headlines | Leads to follow up only, never evidence | After MVP |

## No hosted data

This repository contains scripts, skills (written instructions for AI assistants) and documentation. It does **not** contain report text, court filings, articles or extracted case data. You supply your own sources and run everything on your own machine. The reasons and rules are in [docs/data-policy.md](docs/data-policy.md).

## What's in each folder

| Folder | Purpose |
|---|---|
| [`scripts/`](scripts/) | Python scripts for extracting, checking and loading |
| [`skills/`](skills/) | Instructions an AI assistant follows at each stage |
| [`docs/`](docs/) | Data policy and the [decision log](docs/decisions.md) |
| [`examples/`](examples/) | Invented examples only |

## Following or helping

[CONTRIBUTING.md](CONTRIBUTING.md) explains how work is tracked, in plain language.

## Licence

The code is under the [MIT License](LICENSE). That licence does not cover any source material you process with it. The licence for shared data, such as tag lists, has not been chosen yet.

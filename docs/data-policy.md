# Data policy

This page describes the project's working rules. It is not legal advice. Source terms were last checked in December 2026, so check them again before relying on them.

## What belongs in this repository

| Allowed | Not allowed |
|---|---|
| Scripts, skills and documentation | Report, filing or article text |
| Schema and tag lists | Source PDFs or other documents |
| Invented examples, labelled as invented | Extracted case data |
| Pointers to sources: title, page, box number, link | Names, docket numbers or other identifying details |

## Why no source text

FATF's website terms put its written content under CC BY 4.0, though some older documents still say "all rights reserved". Many regional bodies that publish MERs reserve all rights or limit how much can be quoted. Most investigative news outlets reserve theirs too. Storing a pointer and a paraphrase works under the strictest of these.

## Local and shareable output

The pipeline is designed to run on the user's own machine and keep two things apart:

- **Local audit store:** exact quotes, source files and identifying details, so each edge can be checked. It is never committed or shared.
- **Shareable map:** names replaced by roles ("defendant A, owner of a cash-intensive business") and methods described in general terms.

Replacing names does not make a case anonymous. Amounts, dates and places can still identify people, and a docket number leads straight back to a name. What the shareable map may keep is an open decision.

## If you run the pipeline

You are responsible for having the right to use your sources and for following the law where you are. In the EU and UK, information about criminal convictions has extra legal protection (Article 10 of the GDPR). Get advice before processing it.

## The safety net

[`.gitignore`](../.gitignore) tells Git to skip the local folders (`data/`, `audit_store/`, `output/`) and common document and data file types. It helps prevent accidents, but it can be overridden and it cannot read content, so still check what you are about to commit.

# Decision log

What was decided, when, and why. Add new entries at the bottom. If a decision changes, mark the old entry "Replaced by" and add a new one, so the history stays readable.

## Decided

| # | Date | Decision | Why |
|---|---|---|---|
| D1 | 2026-12-20 | The product is a cited evidence map (predicate → segment → typology → rail), not a transaction classifier. | Published cases are not labelled transactions, so a classifier could not be tested honestly. |
| D2 | 2026-12-20 | The MVP is 10–15 English MERs, formal case study boxes only, tagged by hand. | Smallest version that proves the idea. Clustering, AI tagging and court cases come after. |
| D3 | 2026-12-20 | An AI may draft, but a person approves before anything enters the map. | A wrong citation is worse than none, because it looks authoritative. |
| D4 | 2026-12-20 | Outside measures of exposure, such as trade or remittances, set what we expect to see in a country. Case counts only show how far to trust the result. | Case counts depend on a country's enforcement capacity, so using them for both would be circular. |
| D5 | 2026-12-20 | Keep a cluster only if it survives removing the 3–5 largest contributing countries and includes cases from at least 3 countries. | A few large reports could otherwise create the pattern. |
| D6 | 2026-12-20 | Show the age of the evidence: under 3 years, 3–6, or over 6. | Reports can describe methods that are no longer in use. |
| D7 | 2026-12-20 | No control catalog or bank questionnaire layer. A question generator may return as an example. | They distract from the evidence map, and there is little public input for them. |
| D8 | 2026-12-20 | Host no source text or case data. Users bring their own sources. | Copyright and privacy. See the [data policy](data-policy.md). |
| D9 | 2026-12-20 | Court records: convictions only, names removed, PACER first. | Keeps allegations out and lowers privacy risk. |
| D10 | 2026-12-20 | Journalism is split in two: a small vetted list read in full, and headline scanning for leads only. | Quality varies too much for a single tier. |
| D11 | 2026-12-20 | Everything runs locally. Audit records stay on the user's machine and only a scrubbed map is shareable. | Keeps evidence traceable without publishing identities. |
| D12 | 2026-12-20 | Build Python scripts first. A skills-only mode comes later. | Report layouts need real document parsing. |
| D13 | 2026-12-31 | Code licence is MIT. | Simple and permissive. |
| D14 | 2027-01-02 | Extract reports with Docling, with text recognition (OCR) off by default. A separate small script finds where case study boxes start and end. Renting a cloud GPU is optional, for bulk runs of published reports. | Docling kept boxes, tables and footnotes cleaner than Xberg, but neither tool marks box edges. A laptop is fast enough for the MVP. See the [test results](extraction-library-comparison.md). |

## Still open

Each of these has an issue labelled [`needs-decision`](../../../issues?q=is%3Aissue+label%3Aneeds-decision).

- Whether output is a plain table of edges or a graph database
- Whether docket numbers and company names are kept, and where
- How to define "strong" evidence
- Which licence covers shared data such as tag lists
- Whether to ship an invented demo
- Whether courts outside the US can be included
- What an honest classifier would need, if one is ever built

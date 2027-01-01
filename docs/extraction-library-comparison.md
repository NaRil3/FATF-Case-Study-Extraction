# Docling or Xberg: test results

Tested 31 December 2026 and 1 January 2027 for [issue 1](../../../issues/1). This page gives a recommendation. The decision itself goes in the [decision log](decisions.md) once it is made.

## Recommendation

**Use Docling with text recognition (OCR) turned off, and run it on the laptop.** Add a small script that reads the box outlines drawn in the PDF, because neither tool marks where a case study box starts and ends.

- Docling kept case study boxes, tables and footnotes cleaner than Xberg did.
- It is slow on this laptop, but 10-15 reports should take about 2-3 hours, so the MVP does not need a cloud machine.
- Processing every full-length report would take about two days of non-stop running, or an estimated $5-12 of rented GPU time.

Xberg without layout detection is still useful for one job: a quick first search of every report, in under half an hour.

## What was tested

| Report | Body | Pages | Why it was picked |
|---|---|---|---|
| Canada MER, 2026 | FATF | 406 | The longest file, with many boxes and tables |
| Albania MER | MONEYVAL | 235 | Boxes laid out as single-column tables |
| Tonga MER, 2021 | APG | 165 | A third body, with "case example" boxes |
| Benin follow-up report, 2024 | GIABA | 17 | Every page is a scanned image |

No full-length report in the collection is a scan, so a scanned follow-up report stood in for one.

Versions: Docling 2.159.2 and Xberg 1.5.5, both MIT-licensed, on Python 3.12. The laptop has an Intel i5-8350U processor (4 cores), 15 GB of memory and no NVIDIA graphics card. Other programs were open during the runs.

## Installing

| | Docling | Xberg |
|---|---|---|
| Time to install | 44 seconds | 11 seconds |
| Size, before AI models | 1.6 GB | 216 MB |
| Problems | OCR crashed until the `onnxruntime` package was added | Scanned pages come out empty unless OCR is set up, and the run gave no warning about the missing text |

Both download AI models the first time they need them.

## Speed on the laptop

Conversion time only. Docling also takes 25-40 seconds to start.

| Report | Docling | Docling, OCR off | Xberg, layout detection on | Xberg, layout detection off |
|---|---|---|---|---|
| Tonga | 13.1 min | 8.1 min | 4.3 min | 4.5 sec |
| Albania | 21.2 min | 13.4 min | 7.2 min | 5.4 sec |
| Canada | 33.4 min | not run | 10.2 min | 10.8 sec |
| **Seconds per page** | **5.0** | **3.2** | **1.6** | **0.03** |
| Most memory used | 3.3 GB | 2.9 GB | 3.5 GB | 0.5 GB |

On the scanned report, Docling took 13.2 seconds a page, Xberg with PaddleOCR 6.1, and Xberg with Tesseract 0.9.

## Quality

### Case study boxes

The PDFs draw an outline or shading around each box. Those outlines served as the answer key. A script found one for 69 of the 70 numbered boxes, and checked each box on the page where it starts.

| Check | Docling | Xberg (both modes) |
|---|---|---|
| Box title kept as its own block: Canada | 38 of 38 | 38 of 38 |
| Box title kept as its own block: Tonga | 11 of 11 | 11 of 11 |
| Box title kept as its own block: Albania | **17 of 20** | **3 of 20** |
| Boxes affected by text running across a box edge | 0 of 69 | 2 of 69 |

Xberg's two failures are on page 59 of the Albania PDF, where it joined two neighbouring boxes into one paragraph. In the other Albania misses, the title was not kept separate from the text around it.

Neither tool labels a region as a box. Both give a page number and a position for each block, so a script can match blocks to the drawn outlines. That worked for these three reports. Boxes that continue onto a second page, and reports from other bodies, still need testing.

### Tables

There is no answer key for tables. Two disputed Tonga tables were compared closely (PDF pages 71 and 79), and one of them was also checked against the page image.

- **Docling** had the header row and every data row in both.
- **Xberg with layout detection** had the data rows but lost the header row in both.
- **Xberg without layout detection** lost the header and some data rows in both.

Across all three reports, Docling found 222 tables of at least two rows and two columns. Xberg had no match for 7 of them with layout detection, and for 40 without it.

### Footnotes

Docling labelled footnotes as footnotes (24 in Tonga, 109 in Albania, 182 in Canada). Xberg kept the text but almost always labelled it as ordinary text, so footnotes would be harder to keep out of a case study. Docling's labels were not checked one by one, and at least one was wrong.

### Turning OCR off

OCR reads text inside images. On Tonga and Albania, the box, table and footnote results were the same with it on or off. Words that exist only inside a picture, such as a chart label, can be missed with it off.

### Scans

On the one page read closely, Docling and Xberg with PaddleOCR were both accurate. Xberg with Tesseract was faster but misread some abbreviations, such as "IO.1" as "10.1". Docling found 10 tables in the scanned report and Xberg found none.

## Time and cost for the full collection

The collection has 675 PDFs. Removing exact copies leaves 578 files and 58,486 pages. Of those, 215 have 100 pages or more. They are treated here as the full-length reports, and hold 51,518 pages. The count includes a few from older assessment rounds.

### On the laptop

| Setup | 15 reports (about 3,600 pages) | All 215 reports |
|---|---|---|
| Docling | 5 hours | 72 hours |
| **Docling, OCR off** | **3.2 hours** | **46 hours** |
| Xberg, layout detection on | 1.6 hours | 23 hours |
| Xberg, layout detection off | 2 minutes | 23 minutes |

### Docling on Google Cloud

**Nothing was run on Google Cloud, so these are estimates.** Docling's authors measured [0.48 seconds a page on an L4 GPU](https://arxiv.org/html/2501.17887v1) with OCR on, using an older version. The range below runs from that speed to about half of it (1 second a page). Prices are Google's list prices for Iowa, read on 31 December 2026. They leave out storage and setup time.

| Option | Price per hour | Time for all 215 | Cost | Notes |
|---|---|---|---|---|
| **Compute Engine, L4** (`g2-standard-8`) | $0.85, or $0.51 as a Spot machine | 7-14 hours | $6-12, or $4-7 Spot | Simplest: one rented computer. Spot is cheaper but Google can stop it at any time. |
| Cloud Run job, L4 | About $1.05 | 7-14 hours on one GPU, less if split | $7-15 | No machine to remember to switch off, but the work must be packaged as a container. |
| Vertex AI custom job, L4 | About $0.81 | 7-14 hours | $6-12 | Also needs a container. Its main benefits are for training models, which this is not. |
| Compute Engine, T4 | About $0.54 | 14-20 hours (a guess) | $8-11 | Older and slower. No published Docling speed was found. |
| Compute Engine, A100 | $3.67 | 7-14 hours at L4 speed, probably less | $25-53 at L4 speed | Much of Docling's work is not done on the GPU, so the extra power is unlikely to pay for itself. |

The Vertex AI price comes from Google's table for serving models, because the training table lists the L4 without a matching machine. Treat it as approximate.

New Google Cloud projects may need to request GPU quota (permission to use GPUs) before starting. A rented machine keeps charging until it is stopped or deleted.

### Which to choose

- **MVP, 10-15 reports:** the laptop. Setting up a cloud machine would probably take longer than it saves.
- **All 215 reports, once:** the laptop over a weekend, or one L4 on Compute Engine if it is needed the same day.
- **Repeated full runs:** one L4 on Compute Engine. Time a single report there first, to replace these estimates with a measurement.

## Sources

- Docling speeds: [Docling paper](https://arxiv.org/html/2501.17887v1) and [Docling GPU guide](https://docling-project.github.io/docling/usage/gpu/)
- Compute Engine prices: [GPU machines](https://cloud.google.com/products/compute/pricing/accelerator-optimized), [GPUs added to a machine](https://cloud.google.com/products/compute/gpus-pricing) and [general machines](https://cloud.google.com/products/compute/pricing/general-purpose)
- [Cloud Run prices](https://cloud.google.com/run/pricing) and [Cloud Run GPU rules](https://docs.cloud.google.com/run/docs/configuring/jobs/gpu)
- [Vertex AI prices](https://cloud.google.com/vertex-ai/pricing)

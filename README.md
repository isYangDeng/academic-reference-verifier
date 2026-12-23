![Academic Reference Verifier · an example audit of two fictional references](docs/cover.svg)

<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> &nbsp; / &nbsp; <a href="#install">Install</a> · <a href="#try-it-offline">Offline demo</a> · <a href="skills/academic-reference-verifier/SKILL.md">Skill instructions</a></p>

# Academic Reference Verifier

[![Offline tests](https://github.com/isYangDeng/academic-reference-verifier/actions/workflows/tests.yml/badge.svg)](https://github.com/isYangDeng/academic-reference-verifier/actions/workflows/tests.yml) · [Coverage and sources](skills/academic-reference-verifier/references/coverage.md) · [Regression tests](tests/test_coverage.py)

**A valid DOI can point to the wrong paper.** This Codex skill checks the work behind each BibTeX entry, tracks down published versions of preprints and inspects how the references appear in your LaTeX PDF.

A short command runs a read-only review. Ask for corrections and the agent edits only the active `.bib` files, preserving citation keys so the manuscript can keep using them.

## Install

With Node.js and the [Skills CLI](https://github.com/vercel-labs/skills), run this in a terminal.

```sh
npx skills add isYangDeng/academic-reference-verifier --skill academic-reference-verifier -a codex -g
```

Alternatively, download the repository and copy [the skill folder](skills/academic-reference-verifier) into `~/.agents/skills/`. The resulting path should be `~/.agents/skills/academic-reference-verifier/SKILL.md`. See [Codex skill locations](https://developers.openai.com/codex/skills/).

Open your paper in Codex and send one of the following prompts.

| When | Prompt |
| --- | --- |
| First check | `$academic-reference-verifier` |
| Before submission | `$academic-reference-verifier AUDIT_AND_FIX. This is a draft. Update confirmed preprints and fix the bibliography.` |
| Publisher proofs | `$academic-reference-verifier AUDIT_ONLY. Compare the proofs against the accepted bibliography. Flag version changes separately.` |
| Confidential work | `$academic-reference-verifier Offline only. Check keys and formatting without network access.` |

## What the audit catches

| Signal | What to check before editing |
| --- | --- |
| A DOI resolves, but the title differs | Compare the ordered authors and publisher record. A different work is a critical finding. |
| A preprint acquired a new title | Compare abstracts, methods and authors. Hold ambiguous matches for review. |
| A model name becomes lowercase | Check the rendered reference, then protect just the affected term, e.g. `{PrismNet}`. |
| The proceedings and publisher list different pages | Check the cited edition and preserve valid, consistent pagination. |
| The entry count stays the same | Compare every key and its frequency. A replacement can hide behind an unchanged count. |

The agent records evidence links and unresolved fields, then reports corrections separately from suggestions. It checks the final diff and, where possible, compares isolated builds including page counts. It labels the second pass as independent review or self-review. [Read the verification guide](skills/academic-reference-verifier/references/verification.md).

## Try it offline

Clone the repository or [download the source](https://github.com/isYangDeng/academic-reference-verifier/archive/refs/heads/main.zip). Run these commands from its root with Python 3.10+ and no third-party Python packages. On Windows, use `py` instead of `python3`.

```sh
python3 -B -m unittest discover -s tests -v
```

The [before fixture](examples/before.bib) contains two invented papers. Try the read-only scanner.

```sh
python3 -B skills/academic-reference-verifier/scripts/check_bib.py examples/before.bib
```

```text
2 entries | 2 unique keys | 2 review items
  reed2025: PAGE.DASH check page range
  moss2024: repeated doi with reed2025
```

Exit code **1** is expected here. Compare the [corrected fixture](examples/after.bib) against the original.

```sh
python3 -B skills/academic-reference-verifier/scripts/check_bib.py examples/after.bib --baseline examples/before.bib
```

```text
2 entries | 2 unique keys | 0 review items
  moss2024: confirm changed doi against original
Keys unchanged
```

Exit code **0** means there are no local flags. **2** means a read or parse failure, invalid invocation or changed keys. Add `--json` for a local inventory, including the raw field values. The demo uses fictional identifiers. Keep it offline.

The key check and identity comparison answer different questions. The DOI changed under the same key, so the comparison requests confirmation even when the candidate has no local warnings.

### Reproduce four easy-to-miss errors

```sh
python3 -B skills/academic-reference-verifier/scripts/check_bib.py examples/edge-cases.bib
```

The [fictional fixture](examples/edge-cases.bib) produces eight hints across four records. Look for an unprotected organisation, an unfinished page range, a repeated author, unprotected terms, series spelling, missing volume and pages, and an undated website. Hints require judgement. A venue might not assign page numbers.

| Task | Tool | Evidence boundary |
| --- | --- | --- |
| Check citations | Append `--aux main.aux --aux chapter.aux` to the scanner | Explicit compiled keys, aliases and wildcards for one bibliography. Check cross-file results against all resources. |
| Check a public DOI | `python3 -B skills/academic-reference-verifier/scripts/doi_record.py DOI --bib refs.bib` | Compare author names, titles, year, venue, volume, issue and pagination. Verify identity, editions and notices with the publisher. |
| Check a public preprint | `python3 -B skills/academic-reference-verifier/scripts/arxiv_record.py ARXIV_ID` | See [arXiv metadata](https://info.arxiv.org/help/api/user-manual.html), including publication leads. Missing fields do not rule out publication. |

Replace the placeholders with public identifiers. Run arXiv requests one at a time, at least three seconds apart. Online helpers send the specified identifier to the relevant service. They never upload the bibliography. No network calls run in the test suite.

## Where evidence comes from

- **Local scan** · The Python helper reads UTF-8 files and flags duplicates, simple syntax and page-range issues. It does not resolve TeX macros, string definitions or inheritance. Check the full build with BibTeX or Biber.
- **Online verification** · A web-enabled agent checks official proceedings, publisher pages and indexes. The optional [DOI helper](skills/academic-reference-verifier/scripts/doi_record.py) queries [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) for one public DOI. With `--bib refs.bib`, it compares the matching entries locally. It sends the DOI only. The agent may also search public titles and authors. Keep sensitive records offline.
- **PDF review** · Requires the project's TeX toolchain and a PDF reader. Builds run in temporary copies. Missing evidence and unavailable builds are reported explicitly.

The helpers never write bibliography files. The agent makes requested edits. This workflow checks bibliographic facts and presentation. Whether a paper supports a particular scientific claim requires a separate reading of the source.

## Contributing a test case

[Open an issue](https://github.com/isYangDeng/academic-reference-verifier/issues) with a minimal fictional entry, bibliography style, expected result and observed result. Please remove unpublished research, private notes and identifying information.

# CP-012 — XLSX parser design and dependency decision

**Status:** technical implementation proposal for a synthetic-only parser slice. This does not close CP-002/CP-003, authorize hosted file processing, or pass G0. Reviewed on 2026-11-06 against official project/PyPI documentation.

## Library comparison

| Candidate | License and support | Read-only / streaming | Untrusted workbook considerations | Decision |
|---|---|---|---|---|
| openpyxl 3.1.5 | MIT; PyPI classifies it as Production/Stable | Documented lazy read-only worksheet mode with near-constant memory. Workbook must be explicitly closed. Documentation warns that worksheet dimension metadata may be wrong. | Project states its default XML parsing does not guard against quadratic blowup or billion-laughs attacks and explicitly recommends defusedxml. ZIP preflight remains application responsibility. PyPI lists release artifacts without provenance. | Selected for this slice with direct defusedxml dependency, caller-supplied limits, ZIP/XML preflight, and no use of cached formula values. |
| python-calamine 0.9.1 (latest PyPI release reviewed 2026-11-06) | MIT; the PyPI release is classified Beta; Rust binding | The current binding exposes `iter_rows()` as well as `to_python()`. Its iterator is over a `Calamine Range<Data>` that the binding loads for a worksheet; the file-like path also reads the complete source into a byte vector. Row yielding therefore does not bound decoded worksheet memory in this binding. | It still requires the same ZIP preflight; formula/cache classification must be independently established, and its Rust parser does not replace external/active-part checks. | Not selected for this slice’s memory-bounded iteration contract. Reconsider only after a workload benchmark, formula semantics review, and equivalent security tests. |
| Python stdlib zipfile | Python Software Foundation license | Reads archive members as streams; it is a ZIP container API, not an XLSX worksheet reader. | Official Python documentation warns that decompression bombs can exhaust resources; explicit quotas and streaming accounting are required. | Used only for ZIP preflight, never as proof that an archive is safe. |

## Pinned runtime dependencies

- openpyxl==3.1.5 (MIT): selected worksheet reader.
- defusedxml==0.7.1 (PSF): required explicitly because openpyxl recommends it for XML entity-expansion protections.
- et-xmlfile==2.0.0 (MIT): transitive openpyxl dependency.
- The generated uv.lock and hash-pinned requirements.txt must include exact wheel and sdist SHA-256 values from PyPI. CI verifies the lock and export. The openpyxl 3.1.5 PyPI files show no build-provenance attestation; this remains a supply-chain limitation, not a claim that hashes establish publisher identity.

## Parser boundary and safety contract

1. Accept an in-memory byte string only. Do not add upload endpoints, temp/permanent storage, persistence, domain mapping, or import/apply operations.
2. Require the caller to pass all limits: compressed file bytes, ZIP entry count, total expanded bytes, per-member bytes, compression ratio, worksheet count, row and column coordinates, cells per sheet and workbook, shared strings, characters per cell, and XML nesting depth. These are explicit test budgets, not product defaults.
3. Before openpyxl sees the payload: validate ZIP names and duplicates; reject traversal, encryption, unsupported compression, missing OOXML parts, CRC/size mismatch and resource-budget excess; do not extract members.
4. Parse XML with DTD, entity and external-reference protections. Reject external relationships, VBA, ActiveX, OLE/embedded objects, external-link parts and other active connection/query parts.
5. Scan worksheet cell coordinates and character/cell limits before the library parser. Do not trust workbook dimension metadata; derive bounded iteration extents from cell references.
6. Use read-only mode, data_only=False, keep_links=False, and keep_vba=False; explicitly close the workbook. Never use cached formula results as confirmed values. Formula cells are returned with a formula marker and null value.
7. Return the list of worksheet names for explicit user choice. The parser itself never chooses a sheet; hidden and veryHidden sheets cannot be selected.
8. Keep error codes stable and content-free; do not place cell contents or archive paths in exception messages.

## Verification

Synthetic unit tests cover normal cells, explicit sheet choice, formulas with cached values, inaccurate dimensions, malformed and CRC-damaged archives, encryption flags, path traversal, duplicate parts, external relationships, DTD/entity payloads, active/embedded content, shared-string limits and indexes, and caller-provided resource limits. The CI suite builds a synthetic workbook with 100,000 data rows and reports elapsed milliseconds plus tracemalloc peak bytes. This is a test target only and does not establish a production upload cap.

On parser-fix commit `11a0749deb355b6e5001185a6bf82ded1580f4f9`, GitHub-hosted API [run 42262102868: PASS](https://github.com/Simplkz/SIMA/actions/runs/42262102868) verified `uv lock --check`, locked sync and hash-pinned export with no diff, loopback-only Compose, ephemeral PostgreSQL migration upgrade/downgrade/re-upgrade, readiness, and **117/117 synthetic unit/API/SQL tests**, including 22 XLSX parser tests. Its stress line was `rows=100001 archive_bytes=1242334 elapsed_ms=27537.8 peak_traced_bytes=14475068`; 100,001 includes the header plus 100,000 synthetic data rows. This is a GitHub-hosted measurement, not a production limit. Web [run 42262102953: PASS](https://github.com/Simplkz/SIMA/actions/runs/42262102953) passed TypeScript, existing-shell Playwright 4/4, and the Next.js production build; it is not a browser-based workbook test. Earlier candidate runs 42256121020 (test fixtures) and 42257045461 (duplicate lock entry) failed and were corrected; these final successful runs supersede them. No local Windows run was performed. Hosted upload/storage, real or client workbooks, Preview, staging and production are out of scope. Full G0 remains NOT PASSED.

## Official sources

- [openpyxl optimized modes](https://openpyxl.readthedocs.io/en/stable/optimized.html) — lazy read-only mode, explicit close, near-constant memory and inaccurate worksheet dimensions.
- [openpyxl security note and package metadata](https://pypi.org/project/openpyxl/3.1.5/) — MIT/Stable metadata, defusedxml recommendation and no file provenance.
- [openpyxl tutorial](https://openpyxl.readthedocs.io/en/stable/tutorial.html) — workbook handling and formula/data-only behavior.
- [python-calamine 0.9.1 on PyPI](https://pypi.org/project/python-calamine/0.9.1/) — MIT metadata and Beta status at review time.
- [python-calamine type interface](https://github.com/dimastbk/python-calamine/blob/master/python/python_calamine/_python_calamine.pyi) — documents `iter_rows()` and `to_python()`.
- [python-calamine workbook source](https://raw.githubusercontent.com/dimastbk/python-calamine/master/src/types/workbook.rs) and [sheet source](https://raw.githubusercontent.com/dimastbk/python-calamine/master/src/types/sheet.rs) — current binding reads filelike bytes into a vector, obtains a `Range<Data>`, stores it, and iterates that range.
- [python-calamine project](https://github.com/dimastbk/python-calamine) — Rust binding source.
- [defusedxml release](https://pypi.org/project/defusedxml/0.7.1/) — XML bomb threat model and PSF license.
- [Python zipfile documentation](https://docs.python.org/3.14/library/zipfile.html) — archive errors and decompression resource pitfalls.
- [openpyxl 3.1.5 PyPI JSON](https://pypi.org/pypi/openpyxl/3.1.5/json), [et-xmlfile 2.0.0 PyPI JSON](https://pypi.org/pypi/et-xmlfile/2.0.0/json), and [defusedxml 0.7.1 PyPI JSON](https://pypi.org/pypi/defusedxml/0.7.1/json) — artifact hashes, sizes and upload metadata used for the lock.

These sources describe library behavior and published metadata. The threat controls and suitability decision above are engineering analysis, not an independent security audit or legal approval.

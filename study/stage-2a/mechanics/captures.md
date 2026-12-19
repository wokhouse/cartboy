# supplied inputs · phase 8

these four names identify the supplied captures, not paths in the checkout. the study carries their identifiers, locators and relevant dimensions, not copies. use `python3 -B check.py --supplied DIR` with their common parent to compare original bytes. the [mechanical study](README.md) needs no external file for the geometry replay.

| supplied name | sha256 of original bytes |
|---|---|
| `audit/parts.csv` | `b9c9f7ba1df6f0ae04ca4e298362ef3adad599145445e27dfbc69cf6e6bc8065` |
| `audit/external.csv` | `f63bc059d1818f56148028abe5b4d27aa6ad2c6723074a1d884dda00423318e4` |
| `audit/harness.csv` | `7d2f6832a7ef487ebfd6a8828b2c094336274d88ab2305ce765ab309d4312ad2` |
| `us-auh.pdf` | `b9cc3a1956ab5ba101bcd46460a363595a2ddf318d118e1b4e08e08817f581fe` |

## board and external items

- `parts.csv` lines 20–21, 25, 28–29: `SW1` temporary, `D1` indicator, `U4` YTL `YLLCGQ-01-2718-DA1` (`C49230424`, catalogue plan 2.7 × 1.8 mm), `J1` HRO `TYPE-C-31-M-12` (`C165948`), `J2` JST `BM03B-AUHKS-GA-TB(LF)(SN)` (`C594377`). `U4.1` open and `U4.2 GATE` are model inputs. the assembly process remains open.
- `external.csv` lines 2–6: one protected 1S 2 Ah study set with custom harness. use `LPHD7430085` as a reference only. socket `624` includes nut, washer and two leads to `P+ / P-`. one dry manifold with upper pressure and lower reference. controlled 5 V source, one active configuration pin, no data or power delivery negotiation. `TP01–07` for isolated service. no cover switch.
- `harness.csv` lines 2–4: `AUHR-03V-H` with `1 pack / 2 ts / 3 0`. `1,3`: `SAUH-001G-M0.2`, 22 AWG, insulation Ø0.98–1.16 mm. `2`: `SACH-003G-P0.2`, 28 AWG, Ø0.50–0.63 mm. thermistor to protected negative. this is a request, not a finished harness record.

## JST AUH CONNECTOR · supplied four-page sheet

all dimensions in mm. page numbers match the printed sheets. use the three-circuit drawings. the sheet gives reference dimensions, not production tolerances for a finished harness.

| page and view | reading |
|---|---|
| 1, assembly and specifications | vertical mating, cable parallel to board. mated depth 5.2, height 1.85. power 22–26 AWG, signal 28–30 AWG. contact resistance 10 mΩ max initial, 20 mΩ max after environmental tests. |
| 2, mounting surface, three circuits | as printed: reinforcements left, three terminals right, No. 1 at top. terminal outer centre span 3 ±0.05, lands 1.05 × 0.60, reinforcements 1.45 × 0.65 at 5.9 centre span. fore-aft outer land span 5.05. each of these layout figures shows ±0.05. these are not tolerances on the mated body. |
| 2, current combinations | 22 AWG on lines 1 and 3 gives 5 / 1 / 5 A for lines 1 / 2 / 3. middle line is signal only. positive and negative assignment comes from the project, not JST. |
| 3, contact and applicator tables | the two contact codes and insulation ranges above match the specified wire gauges. the smaller power-wire rows have different limits. |
| 3, three-circuit housing and header | `AUHR-03V-H`: width 5.85. `BM03B-AUHKS-GA-TB`: width 6.55, depth 4.3 plus 0.2 terminal projection, height 1.85. the note identifies `(LF)(SN)` on the label. |
| 4, model number allocation | `03` specifies three circuits. the header has surface-mount top entry. |

no new stock, crimp, rating, thermal or sourcing claim follows from this capture.

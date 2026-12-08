# Case-definition checklists: 26 diseases

Version: 2026-11-28. This one file is the complete reference for the LLM checklist step: what is checked, how the level is decided, and where every rule comes from.

## 1. What this is for

The regex stage gives each case one or more disease labels (`multicare_tropical_disease_final.parquet`, column `label_disease_name`). For each label, an LLM reads the case and fills in that disease's checklist. The checklist decides whether the case report holds enough evidence for that disease, using a published case definition.

## 2. How one check works

1. The LLM gets one case and one disease's checklist (one disease at a time, never several together).
2. For every item it answers `met`, `not_met` or `not_mentioned`. For `met` and `not_met` it gives the line (e.g. `S12`) and an exact quote from the case: one quote for each tick.
3. A script checks each quote really appears in the case text. An item whose quote is not found counts as `not_mentioned` (it is unticked); the rest of the answer is still used, and `check` prints how many ticks were unticked.
4. The script applies the rules in section 6 (top to bottom). The first level whose rule holds is the result; if none holds, the result is **Fail**.
5. The LLM never chooses the level itself.

## 3. Levels

| Level | Meaning | Kept for training |
| --- | --- | --- |
| **Strong** | the source's top level (confirmed, definitive, proven, scabies A, or a lab-based case) | yes |
| **Medium** | probable, scabies B, or leprosy clinical signs only | yes |
| **Weak** | suspected, suspect, possible, scabies C, or a non-official lower level | no |
| **Fail** | no level met | no |

Every result also saves the source's own label (for example `probable`, `clinical scabies (B)`), shown in the column "Source's label" below.

## 4. How to read the rules

- An item ID (e.g. `L5`) means that item is `met`.
- `AND`, `OR` and brackets work as in logic. `AT LEAST n OF [ ... ]` means at least n of the listed parts hold.
- Rules are tried from top to bottom; the first that holds wins.
- **(J)** marks an item that needs judgment (e.g. "no more likely diagnosis"). Look at these first when hand-checking.
- **(recorded)** marks an item that is asked and saved but used by no rule (e.g. Widal for typhoid). It never changes the level.
- The item text is a short plain version for the LLM. The last column gives the source's own words (a short piece) and where they are, so anyone can check the item. If the two ever seem to differ, the source's words win.
- *Text in italics* in the last column means there is no source wording, because that part is our own choice (it is also listed in section 7).

**How this file was checked (28 Nov 2026).** Every quote in the last columns was copied from the source page, then confirmed word for word by a second, separate reading of the same page. Every rule was tested by script (known cases plus 78,000 random tick combinations), and the rules in this file were read back and compared with the data the script uses.

Grades say how much to trust each checklist: **A** = trust it; **A-** = trust it, small caveat; **B+** = usable, minor caveat; **B** = usable with care; **B-** = usable with care, weakest group.

## 5. Summary

| # | Disease (`label_disease_name`) | DOID | Grade | Levels it can give | Main source |
| --- | --- | --- | --- | --- | --- |
| 1 | malaria | DOID:12365 | A | Strong, Weak | WHO malaria terminology, 3rd edition (2025) |
| 2 | visceral leishmaniasis | DOID:9146 | B+ | Strong, Medium, Weak | India NCVBDC, SOP for kala-azar and PKDL case search (Aug 2020), section 2.1 |
| 3 | cutaneous leishmaniasis | DOID:9111 | B+ | Strong | WHO TRS 949, Control of the leishmaniases (2010), Annex 3 |
| 4 | mucocutaneous leishmaniasis | DOID:9155 | B+ | Strong | WHO TRS 949, Control of the leishmaniases (2010), Annex 3 |
| 5 | Chagas disease | DOID:12140 | A- | Strong, Medium, Weak | CSTE 24-ID-04, Chagas disease 2025 case definition (acute, chronic, congenital) |
| 6 | amebiasis | DOID:9181 | B+ | Strong, Medium | Ontario Public Health Standards, amebiasis case definition (effective Aug 2023) |
| 7 | echinococcosis | DOID:1496 | B- | Strong, Weak | EU case definitions, Commission Implementing Decision (EU) 2018/945, section 3.12 |
| 8 | cysticercosis | DOID:10079 | A- | Strong, Medium | Del Brutto et al., revised diagnostic criteria for neurocysticercosis, J Neurol Sci 2017;372:202-210 (read via Clin Microbiol Rev 2020, Table 2) |
| 9 | schistosomiasis | DOID:1395 | B- | Strong, Weak | WHO, Routine health information system and health facility data for NTDs: schistosomiasis (2025), section 3.3, Table 3 |
| 10 | strongyloidiasis | DOID:10955 | A | Strong, Medium | CSTE 22-ID-09, strongyloidiasis 2023 case definition |
| 11 | ascariasis | DOID:456 | A | Strong, Medium | CSTE 25-ID-07, soil-transmitted helminth infections 2026 case definition |
| 12 | leptospirosis | DOID:2297 | A | Strong, Medium | CSTE 24-ID-07, leptospirosis 2025 case definition |
| 13 | typhoid fever | DOID:13258 | A | Strong, Medium | CSTE 18-ID-08, Salmonella Typhi infection 2019 case definition |
| 14 | leprosy | DOID:1024 | B | Strong, Medium | WHO Guidelines for the diagnosis, treatment and prevention of leprosy (2018), Part I s.1 and Part II s.1.1 |
| 15 | scrub typhus | DOID:13371 | B | Strong, Weak | NCDC (Government of India), CD Alert: Scrub typhus (Aug 2024) |
| 16 | cholera | DOID:1498 | A- | Strong, Weak | GTFCC, Public health surveillance for cholera, guidance document (2024) |
| 17 | melioidosis | DOID:5052 | A | Strong, Medium, Weak | CSTE 22-ID-08, melioidosis 2023 case definition |
| 18 | dengue disease | DOID:12205 | A- | Strong, Medium, Weak | CSTE 25-ID-04, dengue virus infections 2026 case definition |
| 19 | Zika fever | DOID:0060478 | A | Strong, Medium | CSTE 23-ID-10, Zika virus disease 2024 case definition (non-congenital and congenital) |
| 20 | chikungunya | DOID:0050012 | B+ | Strong, Medium, Weak | WHO chikungunya outbreak toolbox (updated Oct 2024), WHO case definition from the 2015 expert consultation (WER 90:409-20) |
| 21 | rabies | DOID:11260 | B | Strong, Medium, Weak | WHO Expert Consultation on Rabies, 3rd report, TRS 1012 (2018), section 5.1 |
| 22 | Japanese encephalitis | DOID:10844 | B+ | Strong, Medium, Weak | WHO Vaccine-Preventable Diseases Surveillance Standards: Japanese encephalitis (2018) |
| 23 | yellow fever | DOID:9682 | A- | Strong, Medium, Weak | WHO Vaccine-Preventable Diseases Surveillance Standards: yellow fever (2020) |
| 24 | scabies | DOID:8295 | A- | Strong, Medium, Weak | Engelman et al., 2020 IACS Consensus Criteria for the Diagnosis of Scabies, Br J Dermatol 2020;183:808-820, Table 1 |
| 25 | paracoccidioidomycosis | DOID:12662 | B+ | Strong, Weak | Donnelly et al., EORTC/MSGERC revised definitions of invasive fungal disease, Clin Infect Dis 2020;71:1367-1376 (endemic mycoses) |
| 26 | sporotrichosis | DOID:14484 | B | Strong, Weak | Donnelly et al., EORTC/MSGERC revised definitions of invasive fungal disease, Clin Infect Dis 2020;71:1367-1376 (endemic mycoses) |

## 6. Checklists

### Protozoa

#### malaria (DOID:12365), grade A

- Source: [WHO malaria terminology, 3rd edition (2025)](https://www.who.int/publications/i/item/9789240119345) ([open copy](https://mesamalaria.org/wp-content/uploads/2026/02/WHO-malaria-terminology-2025-third-edition.pdf)) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| M1 | Malaria parasites seen by microscopy | "Malaria case (or infection) in which the parasite has been detected in a diagnostic test, i.e. microscopy" (Glossary, 'case, confirmed') |
| M2 | Malaria rapid diagnostic test positive (parasite antigen) | "Immunochromatographic lateral flow device for rapid detection of malaria parasite antigens" (Glossary, 'rapid diagnostic test') |
| M3 | Plasmodium genes detected (e.g. PCR) | "Use of nucleic acid amplification-based tests to detect the presence of malaria parasites" (Glossary, 'diagnosis, molecular') |
| M4 | Illness suspected by a health worker to be malaria, generally because of fever **(J)** | "Illness suspected by a health worker to be due to malaria, generally on the basis of the presence of fever" (Glossary, 'case, suspected malaria') |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `M1 OR M2 OR M3` | "Malaria case (or infection) in which the parasite has been detected in a diagnostic test" (Glossary, 'case, confirmed') |
| Weak | suspected / presumed | `M4` | "Case suspected of being malaria that is not confirmed by a diagnostic test" (Glossary, 'case, presumed') |

- WHO: a suspected case is not a malaria case until parasitological confirmation.

#### visceral leishmaniasis (DOID:9146), grade B+

- Source: [India NCVBDC, SOP for kala-azar and PKDL case search (Aug 2020), section 2.1](https://ncvbdc.mohfw.gov.in/Doc/SOP_Kala-azar_PKDL_Aug_2020.pdf) (verified; suspect / probable / confirmed levels)
- Source: [WHO TRS 949, Control of the leishmaniases (2010), Annex 3](https://www.afro.who.int/sites/default/files/2017-06/WHO_TRS_949_eng.pdf) (verified; international case definition (second confirmed route))

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| VL1 | Lives in, comes from, or travelled to a kala-azar (VL) endemic area | "A person living in or having travel history to a kala-azar endemic area/s" (NCVBDC SOP s.2.1, suspect case) |
| VL2 | Fever lasting more than 2 weeks (irregular / prolonged) | "having fever of > 2 weeks" (NCVBDC SOP s.2.1, suspect case) |
| VL3 | Splenomegaly | "with fever of more than two weeks duration and with splenomegaly" (NCVBDC SOP s.2.1, confirmed case) |
| VL4 | Weight loss | "An illness with prolonged irregular fever, splenomegaly and weight loss" (WHO TRS 949 Annex 3, VL clinical description) |
| VL5 | Malaria ruled out (in areas where both occur) **(J)** | "after ruling out malaria in co-endemic areas" (NCVBDC SOP s.2.1, probable case) |
| VL6 | Leishmania rapid diagnostic test (RDT) positive | "is confirmed by a Rapid diagnostic test (RDT) or a biopsy or polymerase chain reaction (PCR)" (NCVBDC SOP s.2.1, confirmed case) |
| VL7 | Leishmania parasites (LD bodies / amastigotes) seen in a biopsy or aspirate (bone marrow, spleen, liver, lymph node, blood) by smear or histology, or grown in culture | "positive parasitology (stained smears from bone marrow, spleen, liver," (WHO TRS 949 Annex 3, VL laboratory criteria) |
| VL8 | Leishmania DNA detected (PCR) | "positive PCR and related techniques" (WHO TRS 949 Annex 3, VL laboratory criteria) |
| VL9 | Leishmania serology positive (IFAT, ELISA, rK39, direct agglutination test) | "positive serology (IFAT, ELISA, rK39, direct agglutination test)" (WHO TRS 949 Annex 3, VL laboratory criteria) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed (NCVBDC 2020) | `VL1 AND VL2 AND VL3 AND (VL6 OR VL7 OR VL8)` | "is confirmed by a Rapid diagnostic test (RDT) or a biopsy or polymerase chain reaction (PCR)" (NCVBDC SOP s.2.1, confirmed case) |
| Strong | case (WHO) (WHO TRS 949) | `VL2 AND VL3 AND VL4 AND (VL7 OR VL8 OR VL9)` | "A case of visceral leishmaniasis is a person showing clinical signs" (WHO TRS 949 Annex 3 (continues: with serological and/or parasitological confirmation)) |
| Medium | probable (NCVBDC 2020) | `VL1 AND VL2 AND (VL3 OR VL4) AND VL5` | "(mainly irregular fever lasting more than two weeks and splenomegaly and/or weight loss)" (NCVBDC SOP s.2.1, probable case) |
| Weak | suspect (NCVBDC 2020) | `VL1 AND VL2` | "A person living in or having travel history to a kala-azar endemic area/s" (NCVBDC SOP s.2.1, suspect case) |

- WHO: antibody tests must always be used together with a clinical case definition.
- IDSA/ASTMH 2016: serology should not be the only test in immunocompromised patients.

#### cutaneous leishmaniasis (DOID:9111), grade B+

- Source: [WHO TRS 949, Control of the leishmaniases (2010), Annex 3](https://www.afro.who.int/sites/default/files/2017-06/WHO_TRS_949_eng.pdf) (verified; case definition)
- Source: [IDSA/ASTMH clinical practice guideline for leishmaniasis (2016)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5239701/) (verified; histology and PCR as diagnostic methods)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| CL1 | One or more skin lesions typical of cutaneous leishmaniasis (e.g. a nodule that may become an ulcer) | "At the site of inoculation, a nodule appears, which may enlarge to become an indolent ulcer." (WHO TRS 949 Annex 3, CL clinical description) |
| CL2 | Leishmania parasites on a stained smear of the lesion, or grown in culture from it | "positive parasitology (stained smear or culture from the lesion)" (WHO TRS 949 Annex 3, CL laboratory criteria) |
| CL3 | Leishmania amastigotes seen on histopathology of a lesion biopsy | "visualization of the characteristic amastigote in smears or tissue (histopathology)" (IDSA/ASTMH 2016, section V, recommendation 14) |
| CL4 | Leishmania DNA detected in the lesion (PCR) | "DNA-based assays should be performed, especially if other diagnostic testing is unrevealing." (IDSA/ASTMH 2016, section VII, recommendation 19) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | case | `CL1 AND (CL2 OR CL3 OR CL4)` | "A case of cutaneous leishmaniasis is a person showing clinical signs" (WHO TRS 949 Annex 3 (continues: with parasitological confirmation)) |

- WHO TRS 949 lists smear or culture; histology and PCR are added from the IDSA/ASTMH 2016 guideline (suggested default).
- IDSA/ASTMH 2016: serology is not part of the CL workup, so it is not an item.

#### mucocutaneous leishmaniasis (DOID:9155), grade B+

- Source: [WHO TRS 949, Control of the leishmaniases (2010), Annex 3](https://www.afro.who.int/sites/default/files/2017-06/WHO_TRS_949_eng.pdf) (verified; case definition)
- Source: [IDSA/ASTMH clinical practice guideline for leishmaniasis (2016)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5239701/) (verified; histology and PCR as diagnostic methods)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| MCL1 | Mucosal lesions involving nasopharyngeal tissues | "These sequelae involve nasopharyngeal tissues and can be disfiguring." (WHO TRS 949 Annex 3, CL/MCL clinical description) |
| MCL2 | Leishmania parasites on a stained smear of the lesion, or grown in culture from it | "positive parasitology (stained smear or culture from the lesion)" (WHO TRS 949 Annex 3, CL laboratory criteria) |
| MCL3 | Leishmania amastigotes seen on histopathology of a lesion biopsy | "visualization of the characteristic amastigote in smears or tissue (histopathology)" (IDSA/ASTMH 2016, section V, recommendation 14) |
| MCL4 | Leishmania DNA detected in the lesion (PCR) | "DNA-based assays should be performed, especially if other diagnostic testing is unrevealing." (IDSA/ASTMH 2016, section VII, recommendation 19) |
| MCL5 | Leishmania serology positive (IFAT, ELISA) | "mucocutaneous leishmaniasis only: positive serology (IFAT, ELISA)" (WHO TRS 949 Annex 3, CL laboratory criteria) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | case | `MCL1 AND (MCL2 OR MCL3 OR MCL4 OR MCL5)` | "A case of cutaneous leishmaniasis is a person showing clinical signs" (WHO TRS 949 Annex 3 (continues: with parasitological confirmation)) |

- WHO TRS 949 lists smear or culture; histology and PCR are added from the IDSA/ASTMH 2016 guideline (suggested default).
- WHO TRS 949 also accepts serology for mucocutaneous leishmaniasis.

#### Chagas disease (DOID:12140), grade A-

- Source: [CSTE 24-ID-04, Chagas disease 2025 case definition (acute, chronic, congenital)](https://ndc.services.cdc.gov/case-definitions/chagas-disease) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| Cg1 | T. cruzi seen by microscopy in any tissue or body fluid | "Visualization of T. cruzi by microscopy" (Acute > Confirmatory laboratory evidence) |
| Cg2 | T. cruzi DNA detected (molecular test) in any tissue or body fluid | "Detection of T. cruzi DNA by molecular testing" (Acute > Confirmatory laboratory evidence) |
| Cg3 | T. cruzi IgG positive on at least two tests using two different antigen preparations | "Detection of IgG antibodies specific to T. cruzi by at least two diagnostic tests using two different" (Chronic > Confirmatory laboratory evidence) |
| Cg4 | T. cruzi IgG positive on a single test | "Detection of IgG antibodies specific to T. cruzi by a single diagnostic test" (Chronic > Presumptive laboratory evidence) |
| Cg5 | Positive blood, organ, or HCT/P (donated cells or tissue) donor screen for T. cruzi | "Positive blood, organ, or HCT/P donor screen for T. cruzi" (Chronic > Presumptive laboratory evidence) |
| Cg6 | Within 3 months before the specimen: kissing-bug (triatomine) exposure, at least 6 months' residence in a Chagas-endemic country, or donor-derived infection from a transplant or transfusion | "Residence for at least 6 months in a Chagas endemic country" (Acute > Epidemiologic linkage) |
| Cg7 | Gestational parent of a fetus or infant with confirmed congenital T. cruzi infection | "Gestational parent that delivered a fetus or infant with confirmed congenital T. cruzi infection" (Chronic > Epidemiologic linkage) |
| Cg8 | Fetus (20 weeks or more, or 350 g or more) or infant, specimen taken within 3 months of delivery, no other known route of transmission | "A fetus (≥20 weeks or ≥350g) or an infant who meets congenital Chagas disease confirmatory laboratory evidence" (Congenital > Case classification, confirmed) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | acute, confirmed | `(Cg1 OR Cg2) AND Cg6` | "Meets acute Chagas disease confirmatory laboratory evidence AND acute Chagas disease epidemiologic linkage criteria" (Acute > Case classification) |
| Strong | chronic, confirmed | `Cg3` | "Meets chronic Chagas disease confirmatory laboratory evidence." (Chronic > Case classification) |
| Strong | congenital, confirmed | `(Cg1 OR Cg2) AND Cg8` | "in the absence of other known routes of transmission" (Congenital > Case classification) |
| Medium | chronic, probable | `(Cg4 AND Cg5) OR ((Cg4 OR Cg5) AND Cg7)` | "Meets all chronic Chagas disease presumptive laboratory evidence criteria" (Chronic > Case classification) |
| Weak | chronic, suspect | `Cg4 OR Cg5` | "Meets only one chronic Chagas disease presumptive laboratory evidence criterion" (Chronic > Case classification) |

- CSTE has no clinical criteria. The appendix of acute and congenital signs was not opened.

#### amebiasis (DOID:9181), grade B+

- Source: [Ontario Public Health Standards, amebiasis case definition (effective Aug 2023)](https://files.ontario.ca/moh-ophs-amebiasis-en-2023.pdf) (verified; suggested default)
- Source: [BC Centre for Disease Control, amebiasis case definition](https://www.bccdc.ca/health-professionals/clinical-resources/case-definitions/amebiasis) (verified; agrees with Ontario)
- Source: [CDC amebiasis case definition (1990)](https://ndc.services.cdc.gov/case-definitions/amebiasis-1990/) (verified; older alternative, not used)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| Ao1 | E. histolytica antigen detected (EIA, DFA or rapid immunochromatographic test) in a gut specimen or an extra-intestinal biopsy, aspirate or scraping | "Detection of E. histolytica antigens by enzyme immunoassay (EIA), direct immunofluorescence assay (DFA)" (Laboratory confirmation) |
| Ao2 | E. histolytica nucleic acid detected (e.g. PCR) in a gut specimen or an extra-intestinal biopsy, aspirate or scraping | "Detection of E. histolytica nucleic acids by molecular methods (e.g. polymerase chain reaction)" (Laboratory confirmation) |
| Ao3 | E. histolytica trophozoites shown by culture or histological staining in a biopsy, aspirate or scraping | "Demonstration of E. histolytica trophozoites by culture or histological staining from a biopsy/aspirate/scraping." (Laboratory confirmation) |
| Ao4 | Extra-intestinal amebiasis (e.g. liver abscess) with a high positive E. histolytica antibody titre in a single serum sample | "serological demonstration of a high positive E. histolytica antibody titre in a single serum sample" (Laboratory confirmation (extraintestinal)) |
| Ao5 | Extra-intestinal amebiasis with seroconversion of E. histolytica antibody in paired sera 2-4 weeks apart | "seroconversion from negative to positive E. histolytica antibody titre in paired acute and convalescent sera" (Laboratory confirmation (extraintestinal)) |
| Ao6 | E. histolytica/dispar/moshkovskii/bangladeshi (not told apart) seen on microscopy of a gut specimen | "Demonstration of E. histolytica/E. dispar/E. moshkovskii/E. bangladeshi by microscopic examination" (Supportive laboratory evidence) |
| Ao7 | Extra-intestinal amebiasis with a low positive E. histolytica antibody titre in a single serum sample | "serological demonstration of a low positive E. histolytica antibody titre in a single serum sample" (Supportive laboratory evidence (extraintestinal)) |
| Ao8 | Clinically compatible illness with an epidemiological link to a laboratory-confirmed case | "Clinically compatible signs and symptoms with an epidemiologic link to one or more laboratory-confirmed cases;" (Case definition, probable case) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `Ao1 OR Ao2 OR Ao3 OR Ao4 OR Ao5` | "Laboratory confirmation of infection with or without clinically compatible signs and symptoms." (Case definition, confirmed case) |
| Medium | probable | `Ao6 OR Ao7 OR Ao8` | "Clinically compatible signs and symptoms with an epidemiologic link to one or more laboratory-confirmed cases;" (Case definition, probable case (or supportive laboratory evidence)) |

- Ontario: confirmed with or without symptoms.
- Our handling (not from the source): if a report gives positive serology without saying high or low titre, tick Ao7 (treat as low).

### Helminths

#### echinococcosis (DOID:1496), grade B-

- Source: [EU case definitions, Commission Implementing Decision (EU) 2018/945, section 3.12](https://eur-lex.europa.eu/eli/dec_impl/2018/945/oj/eng/pdf) (verified; confirmed level)
- Source: [WHO-IWGE expert consensus (Brunetti et al., Acta Trop 2010;114:1-16), read via Ozturk et al., Turk J Surg 2022, Table 2](https://turkjsurg.com/pdf/b37683d5-c547-4565-8c20-fa38c0b1ec76/articles/turkjsurg.2022.5757/d3b581e98c816e2bdc690190c69e9021_eng.pdf) (partly verified (secondary copy); possible level)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| E1 | Histopathology or parasitology compatible with E. granulosus or E. multilocularis (e.g. protoscolex seen in cyst fluid) | "Histopathology or parasitology compatible with Echinococcus multilocularis or granulosus" (Diagnostic criteria) |
| E2 | Pathognomonic macroscopic appearance of E. granulosus cyst(s) in a surgical specimen | "Detection of Echinoccocus granulosus pathognomonic macroscopic morphology of cyst(s) in surgical specimens" (Diagnostic criteria) |
| E3 | Typical organ lesion(s) on imaging (ultrasound, CT, MRI) AND a positive Echinococcus serological test | "Typical organ lesions detected by imaging techniques (for example, computerized tomography, sonography, MRI)" (Diagnostic criteria) |
| E4 | Echinococcus antibodies on a high-sensitivity test confirmed by a separate high-specificity test | "Echinococcus spp. specific serum antibodies by high-sensitivity serological test" (Diagnostic criteria) |
| E5 | Echinococcus nucleic acid detected in a clinical specimen | "Detection of Echinococcus multilocularis or granulosus nucleic acid in a clinical specimen" (Diagnostic criteria) |
| E6 | Clinical or epidemiological history compatible with echinococcosis **(J)** | "Any patient with a clinical or epidemiological history, and imaging findings or serology positive for CE" (WHO-IWGE via Ozturk 2022, Table 2, possible case) |
| E7 | Imaging shows a lesion typical of echinococcosis | "Typical organ lesion(s) detected by imaging techniques (e.g. US, CT-scan, plain film radiography, MR imaging)" (WHO-IWGE via Ozturk 2022, Table 2) |
| E8 | Any positive Echinococcus serological test | "Specific serum antibodies assessed by high-sensitivity serological tests," (WHO-IWGE via Ozturk 2022, Table 2) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed (EU) | `E1 OR E2 OR E3 OR E4 OR E5` | "Any person meeting the diagnostic criteria" (Case classification, confirmed case) |
| Weak | possible (WHO-IWGE) | `E6 AND (E7 OR E8)` | "Any patient with a clinical or epidemiological history, and imaging findings or serology positive for CE" (WHO-IWGE via Ozturk 2022, Table 2) |

- EU: clinical criteria are not relevant for surveillance; one diagnostic criterion confirms.
- WHO-IWGE is stricter for confirmed; its possible level is added as Weak.

#### cysticercosis (DOID:10079), grade A-

- Source: [Del Brutto et al., revised diagnostic criteria for neurocysticercosis, J Neurol Sci 2017;372:202-210 (read via Clin Microbiol Rev 2020, Table 2)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7254859/table/T2) (verified; brain and spinal cord)
- Source: [New Zealand Communicable Disease Control Manual, cysticercosis (reviewed Dec 2017)](https://www.health.govt.nz/our-work/diseases-and-conditions/communicable-disease-control-manual/cysticercosis) (verified; any site)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| NA1 | Histological demonstration of the parasite from a biopsy of a brain or spinal cord lesion | "Histological demonstration of the parasite from biopsy specimen of a brain or spinal cord lesion" (Del Brutto, absolute criteria) |
| NA2 | Visualisation of a subretinal cysticercus (fundoscopy) | "Visualization of subretinal cysticercus" (Del Brutto, absolute criteria) |
| NA3 | Conclusive demonstration of a scolex within a cystic lesion on CT or MRI | "Conclusive demonstration of a scolex within a cystic lesion on neuroimaging studies" (Del Brutto, absolute criteria) |
| NM1 | Cystic lesions without a discernible scolex on CT or MRI | "Cystic lesions without a discernible scolex" (Del Brutto, major neuroimaging criteria) |
| NM2 | Enhancing lesions on CT or MRI | "Enhancing lesions" (Del Brutto, major neuroimaging criteria) |
| NM3 | Multilobulated cystic lesions in the subarachnoid space | "Multilobulated cystic lesions in the subarachnoid space" (Del Brutto, major neuroimaging criteria) |
| NM4 | Typical parenchymal brain calcifications | "Typical parenchymal brain calcifications" (Del Brutto, major neuroimaging criteria) |
| NK1 | Resolution of cystic lesions after cysticidal drug therapy | "Resolution of cystic lesions after cysticidal drug therapy" (Del Brutto, confirmative neuroimaging criteria) |
| NK2 | Spontaneous resolution of a single small enhancing lesion (does not count if corticosteroids were given) | "Spontaneous resolution of single small enhancing lesions" (Del Brutto, confirmative neuroimaging criteria) |
| NK3 | Migration of ventricular cysts on sequential imaging | "Migration of ventricular cysts documented on sequential neuroimaging studies" (Del Brutto, confirmative neuroimaging criteria) |
| Nm1 | Obstructive hydrocephalus (symmetric or asymmetric) or abnormal enhancement of the basal leptomeninges | "Obstructive hydrocephalus (symmetric or asymmetric) or abnormal enhancement of basal leptomeninges" (Del Brutto, minor neuroimaging criteria) |
| NE1 | Specific anticysticercal antibodies or cysticercal antigens detected by a well-standardised test | "Detection of specific anticysticercal antibodies or cysticercal antigens" (Del Brutto, major clinical/exposure criteria) |
| NE2 | Cysticercosis outside the central nervous system | "Cysticercosis outside the central nervous system" (Del Brutto, major clinical/exposure criteria) |
| NE3 | Household contact with Taenia solium infection | "Evidence of a household contact with T. solium infection" (Del Brutto, major clinical/exposure criteria) |
| NE4 | Clinical manifestations suggestive of neurocysticercosis **(J)** | "Clinical manifestations suggestive of neurocysticercosis" (Del Brutto, minor clinical/exposure criteria) |
| NE5 | Comes from or lives in an area where cysticercosis is endemic | "Individuals coming from or living in an area where cysticercosis is endemic" (Del Brutto, minor clinical/exposure criteria) |
| NX | Other conditions that produce similar neuroimaging findings were excluded **(J)** | "together with the exclusion of other pathologies producing similar neuroimaging findings" (Del Brutto, definitive diagnosis rule 4) |
| Cy1 | Cysticerci identified microscopically or histologically in tissue (any site) | "microscopic or histological identification of cysticerci in tissue" (NZ manual, laboratory test for diagnosis) |
| Cy2 | Reactive cysticercosis serology (serum or CSF) with suggestive radiological features on CT or MRI | "reactive serology on serum or CSF in the context of suggestive radiological features on CT/MRI." (NZ manual, laboratory test for diagnosis) |
| Cy3 | Clinically compatible illness (from compression or inflammation; outside the CNS often an incidental calcified finding) **(J)** | "Cysticerci can cause symptoms by compression or inflammation." (NZ manual, clinical description) |
| Cy4 | Characteristic radiological features of cysticercosis | "but with characteristic radiological features and occurs in a person who has lived in an endemic area." (NZ manual, probable case) |
| Cy5 | Has lived in an area where cysticercosis is endemic | "occurs in a person who has lived in an endemic area." (NZ manual, probable case) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | definitive NCC (Del Brutto 2017) | `(NA1 OR NA2 OR NA3) OR (AT LEAST 2 OF [NM1, NM2, NM3, NM4] AND AT LEAST 1 OF [NE1, NE2, NE3, NE4, NE5]) OR (AT LEAST 1 OF [NM1, NM2, NM3, NM4] AND AT LEAST 1 OF [NK1, NK2, NK3] AND AT LEAST 1 OF [NE1, NE2, NE3, NE4, NE5]) OR (AT LEAST 1 OF [NM1, NM2, NM3, NM4] AND AT LEAST 2 OF [NE1, NE2, NE3, NE4, NE5] AND AT LEAST 1 OF [NE1, NE2, NE3] AND NX)` | "One absolute criterion" (Del Brutto, definitive diagnosis rule 1 (rules 2-4 follow)) |
| Strong | confirmed (NZ manual) | `Cy3 AND (Cy1 OR Cy2)` | "Confirmed: A clinically compatible illness accompanied by laboratory definitive evidence." (NZ manual, case classification) |
| Medium | probable NCC (Del Brutto 2017) | `(AT LEAST 1 OF [NM1, NM2, NM3, NM4] AND AT LEAST 2 OF [NE1, NE2, NE3, NE4, NE5]) OR (Nm1 AND AT LEAST 1 OF [NE1, NE2, NE3])` | "One major neuroimaging criteria plus any two clinical/exposure criteria" (Del Brutto, probable diagnosis rule 1) |
| Medium | probable (NZ manual) | `Cy3 AND Cy4 AND Cy5` | "A clinically compatible illness not accompanied by laboratory definitive evidence" (NZ manual, case classification) |

- General note (ours, not from the sources): Taenia eggs or proglottids in stool point to taeniasis, which is a different label.

#### schistosomiasis (DOID:1395), grade B-

- Source: [WHO, Routine health information system and health facility data for NTDs: schistosomiasis (2025), section 3.3, Table 3](https://www.eliminateschisto.org/sites/gsa/files/content/attachments/2025-10-23/Routine%20health%20information%20system%20and%20health%20facility%20data%20for%20neglected%20tropical%20diseases-%20Schistosomiasis.pdf) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| Sc1 | S. haematobium eggs in urine (microscopy) | "or with eggs of S. haematobium in urine (microscope)." (Table 3, urogenital, confirmed) |
| Sc2 | S. mansoni, S. japonicum, S. mekongi or S. intercalatum eggs in stool (microscopy) | "A person with eggs of S. mansoni, S. japonicum, S. mekongi or S. intercalatum in stools (microscope)." (Table 3, intestinal, confirmed (endemic)) |
| Sc3 | Visible haematuria, or a positive reagent strip for blood in urine | "A person with visible haematuria, or with positive reagent strip for haematuria," (Table 3, urogenital) |
| Sc4 | Non-specific abdominal symptoms, blood in stool, or hepato(spleno)megaly | "A person with non-specific abdominal symptoms, blood in stool, hepato(spleno)megaly" (Table 3, intestinal, suspected) |
| Sc5 | Possibly infective freshwater contact | "and possibly infective water-contact" (Table 3, suspected (non-endemic)) |
| Sc6 | Positive schistosomiasis immunoblot test | "a person with a positive reaction to immunoblot test." (Table 3, intestinal, confirmed (non-endemic)) |
| Sc7 | Lives in a schistosomiasis-endemic area (endemic setting) | "Urogenital schistosomiasis in endemic areas: not applicable" (Table 3 (endemic column)) |
| Sc8 | Lives in a non-endemic area (non-endemic setting) | "a person with a positive reaction to immunoblot test." (Table 3, non-endemic column only) |
| Sc9 | Schistosoma eggs seen in a tissue biopsy (e.g. bladder, rectum, liver) **(recorded)** | *Not in this source. Recorded by us only.* |
| Sc10 | Schistosoma antigen (e.g. CCA/CAA) or DNA (PCR) detected **(recorded)** | "In S. mansoni transmission areas, the circulating cathodic antigen test can also be used." (Section 2.4 (not part of Table 3). Recorded only.) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | urogenital, confirmed | `Sc1 OR (Sc7 AND Sc3)` | "or with eggs of S. haematobium in urine (microscope)." (Table 3, urogenital, confirmed) |
| Strong | intestinal, confirmed | `Sc2 OR (Sc8 AND Sc6)` | "a person with a positive reaction to immunoblot test." (Table 3, intestinal, confirmed (non-endemic)) |
| Weak | suspected | `(Sc8 AND Sc3 AND Sc5) OR (Sc7 AND Sc4) OR (Sc8 AND Sc4 AND Sc5)` | "and possibly infective water-contact" (Table 3, suspected (non-endemic)) |

- WHO lists no probable level.
- Open decision: WHO counts eggs only in urine or stool; tissue eggs (Sc9), antigen and PCR (Sc10) are recorded but not used.
- WHO counts haematuria alone as confirmed in endemic settings.

#### strongyloidiasis (DOID:10955), grade A

- Source: [CSTE 22-ID-09, strongyloidiasis 2023 case definition](https://ndc.services.cdc.gov/case-definitions/strongyloidiasis-2023) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| St1 | Strongyloides larvae or eggs in stool (ova and parasites exam) | "Strongyloides larvae or eggs\* detected in stool by ova and parasites exam" (Confirmatory laboratory evidence) |
| St2 | Strongyloides larvae in body tissues or fluid aspirates | "Strongyloides larvae detected in body tissues or fluid aspirates" (Confirmatory laboratory evidence) |
| St3 | S. stercoralis-specific IgG in blood | "S. stercoralis specific immunoglobulin G (IgG) antibody detected in blood" (Presumptive laboratory evidence) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `St1 OR St2` | "Meets confirmatory laboratory evidence." (Case classification) |
| Medium | probable | `St3` | "Meets presumptive laboratory evidence." (Case classification) |

- CSTE has no clinical criteria.

#### ascariasis (DOID:456), grade A

- Source: [CSTE 25-ID-07, soil-transmitted helminth infections 2026 case definition](https://ndc.services.cdc.gov/case-definitions/soil-transmitted-helminth-infections/) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| As1 | Ascaris eggs in stool (ova and parasites exam) | "eggs in stool by ova and parasite exam" (Confirmatory laboratory evidence) |
| As2 | Larval or adult Ascaris worms identified in tissue, a clinical specimen, at endoscopy or colonoscopy, or passed in stool | "Visual evidence of helminths (larval or adult stage) in a human tissue" (Confirmatory laboratory evidence) |
| As3 | Ascaris DNA detected in stool (molecular test) | "Detection of DNA from Ascaris lumbricoides/suum" (Presumptive laboratory evidence) |
| As4 | In the absence of a more likely diagnosis, at least one of: abdominal discomfort and/or pain, iron-deficiency anaemia or anaemia of chronic disease, malabsorption, malnutrition, hypoproteinaemia, malaise, weakness, diarrhoea, colitis, rectal prolapse **(J)** | "abdominal discomfort and/or pain, iron-deficiency anemia or anemia of chronic disease, malabsorption" (Clinical criteria) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `As1 OR As2` | "Meets confirmatory laboratory evidence for:" (Case classification, confirmed) |
| Medium | probable | `As4 AND As3` | "Meets clinical criteria" (Case classification, probable (with presumptive laboratory evidence)) |

- The CSTE vital-records route is not relevant to case reports.

### Bacteria

#### leptospirosis (DOID:2297), grade A

- Source: [CSTE 24-ID-07, leptospirosis 2025 case definition](https://ndc.services.cdc.gov/case-definitions/leptospirosis/) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| L0 | Illness with one or more of: fever, headache, chills, myalgia, vomiting, nausea, diarrhoea, abdominal pain, conjunctival suffusion, renal insufficiency, jaundice, respiratory insufficiency, meningitis, rash | "An illness characterized by one or more of the following: fever, headache, chills, myalgia, vomiting, nausea, diarrhea," (Clinical criteria) |
| L1 | Leptospira isolated from a clinical specimen | "Isolation of Leptospira from a clinical specimen" (Confirmatory laboratory evidence) |
| L2 | Four-fold or greater rise in Leptospira agglutination titre between acute and convalescent sera (same laboratory) | "Fourfold or greater increase in Leptospira agglutination titer between acute and convalescent phase serum specimens" (Confirmatory laboratory evidence) |
| L3 | Leptospira shown in tissue by direct immunofluorescence | "Demonstration of Leptospira in tissue by direct immunofluorescence" (Confirmatory laboratory evidence) |
| L4 | Leptospira MAT titre of 800 or more in one or more sera | "Leptospira agglutination titer of ≥800 by Microscopic Agglutination Test (MAT) in one or more serum specimens" (Confirmatory laboratory evidence) |
| L5 | Pathogenic (P1) or intermediate (P2) Leptospira DNA detected (e.g. PCR) | "Detection of pathogenic (P1 clade) or intermediate (P2 clade) Leptospira DNA (e.g., by PCR) from a clinical specimen." (Confirmatory laboratory evidence) |
| L6 | Leptospira MAT titre of 200 or more but under 800 | "Leptospira agglutination titer of ≥200 but < 800 by Microscopic Agglutination Test (MAT) in one or more serum specimens" (Presumptive laboratory evidence) |
| L7 | Anti-Leptospira antibodies by indirect immunofluorescence | "Demonstration of anti-Leptospira antibodies in a clinical specimen by indirect immunofluorescence" (Presumptive laboratory evidence) |
| L8 | Leptospira seen by darkfield microscopy | "Demonstration of Leptospira in a clinical specimen by darkfield microscopy" (Presumptive laboratory evidence) |
| L9 | IgM antibodies against Leptospira in an acute-phase serum specimen | "Detection of IgM antibodies against Leptospira in an acute phase serum specimen." (Presumptive laboratory evidence) |
| L10 | Part of an exposure event (e.g. flood, adventure race, triathlon, occupational) with laboratory-confirmed cases | "Involvement in an exposure event (e.g., adventure race, triathlon, flooding, occupational exposure)" (Epidemiologic linkage) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `L1 OR L2 OR L3 OR L4 OR L5` | "Meets confirmatory laboratory evidence." (Case classification) |
| Medium | probable | `L0 AND (L6 OR L7 OR L8 OR L9 OR L10)` | "Meets clinical criteria AND meets presumptive laboratory evidence," (Case classification (or clinical AND epidemiologic linkage)) |

- Confirmed needs no clinical criterion.

#### typhoid fever (DOID:13258), grade A

- Source: [CSTE 18-ID-08, Salmonella Typhi infection 2019 case definition](https://ndc.services.cdc.gov/case-definitions/salmonella-typhi-infection-2019) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| Ty1 | Salmonella Typhi isolated from a clinical specimen | "Isolation of S. Typhi from a clinical specimen." (Confirmatory laboratory evidence) |
| Ty2 | Salmonella Typhi detected by a culture-independent test (e.g. PCR) | "Detection of S. Typhi in a clinical specimen using a culture-independent diagnostic test (CIDT)." (Presumptive laboratory evidence) |
| Ty3 | One or more of: fever, diarrhoea, abdominal cramps, constipation, anorexia, relative bradycardia | "Relative bradycardia" (Clinical criteria (one or more of: fever, diarrhea, abdominal cramps, constipation, anorexia, relative bradycardia)) |
| Ty4 | Epidemiological link to a confirmed case, or to a probable case with laboratory evidence, or member of an outbreak risk group | "Member of a risk group as defined by public health authorities during an outbreak." (Epidemiologic linkage) |
| Ty5 | Typhoid serology positive (e.g. Widal, Typhidot) **(recorded)** | "Serologic testing (i.e., detection of antibodies to S. Typhi) should not be utilized for case classification." (Laboratory criteria) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `Ty1` | "A person with confirmatory laboratory evidence" (Case classification) |
| Medium | probable | `Ty3 AND (Ty2 OR Ty4)` | "A clinically compatible illness in a person with presumptive laboratory evidence." (Case classification (or with an epidemiological linkage)) |

- CSTE: serology must not be used for case classification, so a Widal-only case fails.

#### leprosy (DOID:1024), grade B

- Source: [WHO Guidelines for the diagnosis, treatment and prevention of leprosy (2018), Part I s.1 and Part II s.1.1](https://www.who.int/publications/i/item/9789290226383) ([open copy](https://core.ac.uk/download/161992414.pdf)) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| Lp1 | Definite loss of sensation in a pale (hypopigmented) or reddish skin patch | "definite loss of sensation in a pale (hypopigmented) or reddish skin patch" (Executive summary, diagnosis of leprosy) |
| Lp2 | Thickened or enlarged peripheral nerve, with loss of sensation and/or weakness of the muscles supplied by that nerve | "thickened or enlarged peripheral nerve, with loss of sensation and/or weakness of the muscles" (Executive summary, diagnosis of leprosy) |
| Lp3 | Acid-fast bacilli in a slit-skin smear | "presence of acid-fast bacilli in a slit-skin smear" (Executive summary, diagnosis of leprosy) |
| Lp4 | Skin or nerve biopsy pathology consistent with leprosy (e.g. granulomas, acid-fast bacilli in tissue) | "clinical examination, with or without slit-skin smears or pathological examination of biopsies" (Part II s.1.1, recommendation) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | case, with smear or biopsy | `Lp3 OR ((Lp1 OR Lp2) AND Lp4)` | *Our split. WHO has a single level.* |
| Medium | case, clinical signs only | `Lp1 OR Lp2` | "the diagnosis of leprosy remains based on the presence of at least one of three cardinal signs" (Executive summary) |

- WHO has one level: a case needs at least one cardinal sign (Lp1, Lp2 or Lp3).
- The Strong/Medium split is ours, not WHO's: smear or biopsy evidence = Strong, cardinal signs only = Medium. Both are kept.
- WHO: PCR is not standardised and serology is inaccurate for PB leprosy.

#### scrub typhus (DOID:13371), grade B

- Source: [NCDC (Government of India), CD Alert: Scrub typhus (Aug 2024)](https://ncdc.mohfw.gov.in/wp-content/uploads/2024/09/CD-Alert-Scrub-Typhus.pdf) (verified; levels)
- Source: [DHR-ICMR guidelines for rickettsial diseases in India, Indian J Med Res 2015;141:417-422](https://pmc.ncbi.nlm.nih.gov/articles/PMC4510721/) ([open copy](https://rcastoragev2.blob.core.windows.net/4ce8bf9f8cb0be851eaedc79ecf8c707/PMC4510721.pdf)) (verified; PCR and IFA)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| S0 | Acute febrile illness compatible with the clinical description of scrub typhus (any duration) **(J)** | "compatible with the clinical description" (NCDC, confirmed case) |
| S1 | Acute undifferentiated fever lasting 5 days or more | "Acute undifferentiated febrile illness of five days or more" (NCDC, suspected/clinical case) |
| S2 | Eschar | "(if eschar is present, fever of less than five days duration should also be considered as scrub typhus)" (NCDC, suspected/clinical case) |
| S3 | Weil-Felix titre of 1:80 or more (OX2, OX19, OXK) in a single sample **(recorded)** | "Titre of 1:80 is to be considered possible infection." (ICMR 2015, laboratory criteria) |
| S4 | Scrub typhus IgM ELISA reported positive (above the laboratory cut-off, e.g. OD > 0.5) | "locally determined cutoff) for single clinical sample\*." (NCDC, confirmed case (IgM ELISA)) |
| S5 | Four-fold rise in Weil-Felix titre between acute and convalescent sera run in parallel | "A four-fold rise in the Weil-Felix test (total antibodies) between acute and" (NCDC, confirmed case) |
| S6 | Seroconversion on ELISA or IFA (IgM to IgG), or rising antibody titres on paired sera by IFA | "Seroconversion on ELISA/ IFAT (demonstrating the conversion of IgM to IgG antibodies)." (NCDC, confirmed case) |
| S7 | Orientia / rickettsial DNA detected by PCR (eschar, whole blood, buffy coat or tissue) | "(a) Rickettsial DNA is detected in eschar samples or whole blood by PCR, or" (ICMR 2015, confirmed case) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `(S0 OR S1) AND (S4 OR S5 OR S6 OR S7)` | "Confirmed case: A case compatible with the clinical description of scrub typhus with at least one of the following:" (NCDC) |
| Weak | suspected | `S1 OR (S0 AND S2)` | "Suspected/clinical case: Acute undifferentiated febrile illness of five days or more with or without eschar" (NCDC) |

- NCDC 2024: a high IgM ELISA titre in a single sample confirms; ICMR 2015 also confirms on PCR or rising IFA titres.
- NCDC/ICMR probable (Weil-Felix 1:80 AND IgM ELISA positive) always also meets confirmed, so it never decides the level.
- Weil-Felix alone (S3) is 'possible infection' in ICMR 2015 and does not raise the level above suspected.
- ICMR 2015: no rapid test is recommended.

#### cholera (DOID:1498), grade A-

- Source: [GTFCC, Public health surveillance for cholera, guidance document (2024)](https://www.gtfcc.org/wp-content/uploads/2024/04/public-health-surveillance-for-cholera-guidance-document-2024.pdf) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| Cl1 | V. cholerae O1 or O139 confirmed by culture (including seroagglutination) | "infected with Vibrio cholerae O1 or O139, as confirmed by culture (including seroagglutination) or PCR." (s.II.2, confirmed cholera case (p.34)) |
| Cl2 | V. cholerae O1 or O139 confirmed by PCR | "infected with Vibrio cholerae O1 or O139, as confirmed by culture (including seroagglutination) or PCR." (s.II.2, confirmed cholera case (p.34)) |
| Cl3 | The strain was shown to be toxigenic (by PCR) **(recorded)** | "The bacterial strain should also be demonstrated as toxigenic (by PCR) if there is no confirmed cholera" (s.II.2, confirmed cholera case (p.34)) |
| Cl4 | Acute watery diarrhoea (3 or more loose, non-bloody stools in 24 hours, lasting under 7 days) | "Diarrhoea is defined as three or more loose stools" (s.II.1, signs and symptoms (p.32)) |
| Cl5 | Severe dehydration (a danger sign: lethargic or unconscious, absent or weak pulse, respiratory distress; or two of: sunken eyes, not able to drink or drinks poorly, skin pinch goes back very slowly) | "One or more danger signs:" (s.II.1, degree of dehydration (p.32)) |
| Cl6 | Aged 2 years or older | "A suspected cholera case is a person aged two years or older:" (s.II.2, suspected case, no outbreak (p.33)) |
| Cl7 | Occurred during a probable or confirmed cholera outbreak in the area | "In surveillance units where there is a probable or confirmed cholera outbreak:" (s.II.2, suspected case, outbreak (p.33)) |
| Cl8 | Cholera rapid diagnostic test positive **(recorded)** | "commercially available RDTs cannot be used to confirm individual cholera cases." (Section 1, Table 2 (p.9)) |
| Cl9 | Died from acute watery diarrhoea with no other known cause of death | "who died from acute watery diarrhoea with no other known cause of death." (s.II.2, suspected case (p.33)) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `Cl1 OR Cl2` | "A confirmed cholera case (see Figure 11) is any person infected with Vibrio cholerae O1 or O139," (s.II.2 (p.34)) |
| Weak | suspected | `(Cl6 AND ((Cl4 AND Cl5) OR Cl9)) OR (Cl7 AND (Cl4 OR Cl9))` | "with acute watery diarrhoea and severe dehydration; or" (s.II.2, suspected case, no outbreak (p.33)) |

- GTFCC: toxigenicity (Cl3) is also required where no confirmed outbreak exists elsewhere; recorded, not enforced.
- GTFCC: a rapid test cannot confirm an individual case.

#### melioidosis (DOID:5052), grade A

- Source: [CSTE 22-ID-08, melioidosis 2023 case definition](https://ndc.services.cdc.gov/case-definitions/melioidosis-burkholderia-pseudomallei) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| B0 | In the absence of a more likely diagnosis, at least one of: fever > 38.0 C, muscle aches, ulcer, nodule, skin abscess, pneumonia, headache, chest pain, anorexia, respiratory distress, abdominal discomfort, joint pain, disorientation, weight loss, seizure, organ abscess (liver, lung, spleen, prostate or brain), encephalomyelitis/meningitis/extra-meningeal disease **(J)** | "In the absence of a more likely diagnosis, at least one of the following signs or symptoms:" (Clinical criteria) |
| B1 | Burkholderia pseudomallei isolated from a clinical specimen | "Isolation of B. pseudomallei from a clinical specimen" (Confirmatory laboratory evidence) |
| B2 | Four-fold or greater rise in B. pseudomallei antibody titre by IHA between sera taken at least 2 weeks apart | "between acute- and convalescent-phase serum specimens obtained at least two weeks apart" (Presumptive laboratory evidence) |
| B3 | B. pseudomallei DNA detected (e.g. validated NAAT) in a clinical specimen | "Evidence of B. pseudomallei deoxyribonucleic acid" (Presumptive laboratory evidence) |
| B4 | Single B. pseudomallei total antibody titre of 1:40 or more | "Single B. pseudomallei total antibody titer of greater than or equal to 1:40 by serology in one or more serum specimens" (Supportive laboratory evidence) |
| B5 | Travel to or residence in a melioidosis-endemic region, or other known exposure (intentional release, product/source, laboratory) | "History of travel to or residence in a region endemic for melioidosis" (Epidemiologic linkage) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `B1` | "Meets confirmatory laboratory evidence." (Case classification) |
| Medium | probable | `B0 AND (B2 OR B3) AND B5` | "Meets clinical criteria AND presumptive laboratory evidence AND epidemiologic linkage." (Case classification) |
| Weak | suspect | `B0 AND B4 AND B5` | "Meets clinical criteria AND supportive laboratory evidence AND epidemiologic linkage." (Case classification) |

- In the 2023 definition PCR is presumptive, not confirmatory.

### Viruses

#### dengue disease (DOID:12205), grade A-

- Source: [CSTE 25-ID-04, dengue virus infections 2026 case definition](https://ndc.services.cdc.gov/?p=137106) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| D0 | In the absence of a more likely diagnosis: fever or chills plus at least one of nausea/vomiting, rash, headache, retro-orbital pain, arthralgia, myalgia, positive tourniquet test, leukopenia, thrombocytopenia, abdominal pain or tenderness, extravascular fluid accumulation without respiratory distress, mucosal bleeding, liver enlargement > 2 cm, increasing haematocrit **(J)** | "In the absence of a more likely alternative diagnosis:" (Clinical criteria) |
| D1 | Dengue virus, viral antigen (e.g. NS1) or viral RNA (e.g. PCR) detected in serum, plasma, blood, CSF, other body fluid or tissue | "Detection of dengue virus (e.g., growth in cell culture), viral antigen" (Confirmatory laboratory evidence) |
| D2 | Dengue IgM plus dengue-specific neutralising antibodies (PRNT), with negative neutralising antibodies to other flaviviruses endemic where exposure occurred | "Detectable DENV-specific neutralizing antibody titers by plaque reduction neutralization (PRNT)" (Confirmatory laboratory evidence) |
| D3 | Anti-dengue IgM in serum | "Detection of anti-DENV IgM antibodies in a serum specimen," (Presumptive laboratory evidence) |
| D4 | Four-fold or greater rise in dengue neutralising titres in paired sera, at least four-fold higher than for other flaviviruses tested | "Demonstration of a ≥4-fold rise in DENV-specific neutralizing antibody titers in paired serum samples" (Presumptive laboratory evidence) |
| D5 | Lived in or travelled to a dengue-risk area within 14 days before onset, or another listed exposure (time/place link to a case, laboratory exposure, blood/tissue from an infected or at-risk donor) | "of DENV transmission in the 14 days before the onset of symptoms" (Epidemiologic linkage) |
| D6 | Severe dengue: shock or fluid accumulation with respiratory distress; severe bleeding; or severe organ involvement (AST/ALT > 1,000 U/L, impaired consciousness/encephalitis, heart or other organ) **(recorded)** | "severe dengue is characterized by any one or more of the following scenarios:" (Clinical criteria, severe dengue) |
| D7 | Fever or chills alone, or other dengue-compatible clinical evidence without fever | "Has clinical evidence of fever or chills only" (Case classification, confirmed (route 2)) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `(D0 AND (D1 OR D2)) OR (D1 AND D5 AND (D0 OR D7))` | "Meets clinical criteria for dengue AND meets confirmatory laboratory evidence, OR" (Case classification) |
| Medium | probable | `D0 AND (D3 OR D4) AND D5` | "Meets clinical criteria for dengue AND meets presumptive laboratory evidence AND meets epidemiologic linkage criteria." (Case classification) |
| Weak | suspect | `D0 AND D5` | "Meets clinical criteria for dengue AND meets epidemiological linkage criteria AND with no laboratory testing performed, OR" (Case classification) |

- D6 does not change the level; it marks the same level as severe dengue.
- CSTE suspect also requires no laboratory testing (or a negative IgM with no PCR/NS1 on an early sample); our Weak rule does not check this. Weak is never kept, so it does not change the dataset.
- Flavivirus antibody tests cross-react (Zika, yellow fever, JE).

#### Zika fever (DOID:0060478), grade A

- Source: [CSTE 23-ID-10, Zika virus disease 2024 case definition (non-congenital and congenital)](https://ndc.services.cdc.gov/?p=135034) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| Z1 | Not explained by another cause: acute fever, generalised rash, arthralgia or non-purulent conjunctivitis; or Guillain-Barre syndrome; or loss of a fetus at 20 weeks or more **(J)** | "the person should have one or more of the following not explained by another etiology." (Non-congenital clinical criteria) |
| Z2 | Zika virus, viral antigen or viral RNA detected in a body fluid or tissue | "Detection of Zika virus, viral antigen, or viral RNA in a body fluid or tissue" (Non-congenital confirmatory laboratory) |
| Z3 | Zika IgM in blood or CSF with positive Zika neutralising antibodies and negative neutralising antibodies to dengue or other local flaviviruses | "negative neutralizing antibody titers against dengue or other flaviviruses endemic to the region" (Non-congenital confirmatory laboratory) |
| Z4 | Zika IgM with negative dengue IgM in the same specimen and no neutralisation test; or four-fold rise in Zika neutralising titres; or Zika IgM during an outbreak with minimal circulation of other flaviviruses | "with a negative anti-dengue virus IgM antibody test in the same specimen" (Non-congenital presumptive laboratory) |
| Z5 | Lived in or travelled to a Zika-risk area within 14 days before onset (28 days for Guillain-Barre) or during pregnancy; or sexual, transfusion/transplant or laboratory exposure | "in the 28 days before the onset of Guillain-Barré syndrome, or during pregnancy" (Epidemiologic linkage) |
| Z6 | Liveborn infant with a brain or eye anomaly or neurological sequela typical of congenital Zika (e.g. microcephaly, intracranial calcifications) and no genetic or other cause | "the liveborn infant must not have an identified genetic or other cause for the findings" (Congenital clinical criteria) |
| Z7 | Zika virus, antigen or RNA in infant CSF, blood, urine or post-mortem tissue; or anti-Zika IgM in infant CSF or blood with positive neutralising antibodies | "Detection of Zika virus, viral antigen, or viral RNA in infant CSF, blood, urine, or postmortem tissue" (Congenital confirmatory laboratory) |
| Z8 | Zika virus, antigen or RNA in amniotic fluid, placenta, umbilical cord or cord blood; or anti-Zika IgM in infant CSF or blood without neutralisation testing | "in amniotic fluid, placenta, umbilical cord, or cord blood" (Congenital presumptive laboratory) |
| Z9 | The gestational parent had a Zika exposure (as in Z5) or laboratory-confirmed Zika during this pregnancy | "Whose gestational parent meets:" (Congenital epidemiologic linkage) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed (non-congenital) | `Z1 AND Z5 AND (Z2 OR Z3)` | "Meets the epidemiologic linkage criteria, and clinical and confirmatory laboratory criteria" (Case classification) |
| Strong | confirmed (congenital) | `Z6 AND Z7 AND Z9` | "Meets confirmatory laboratory criteria for congenital Zika virus disease" (Case classification) |
| Medium | probable (non-congenital) | `Z1 AND Z5 AND Z4` | "Meets the epidemiologic linkage criteria, and clinical and presumptive laboratory criteria" (Case classification) |
| Medium | probable (congenital) | `Z6 AND Z8 AND Z9` | "Meets presumptive laboratory criteria for congenital Zika virus disease" (Case classification) |

- The 2024 definition needs the clinical criteria and the exposure link even for confirmed.
- Infection without disease is no longer a case.

#### chikungunya (DOID:0050012), grade B+

- Source: [WHO chikungunya outbreak toolbox (updated Oct 2024), WHO case definition from the 2015 expert consultation (WER 90:409-20)](https://www.who.int/emergencies/outbreak-toolkit/disease-outbreak-toolboxes/chikungunya-outbreak-toolbox) (verified; suggested default)
- Source: [CSTE arboviral diseases, neuroinvasive and non-neuroinvasive, 2015](https://ndc.services.cdc.gov/case-definitions/arboviral-diseases-neuroinvasive-and-non-neuroinvasive-2015/) (verified; cross-check only, not used)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| Ck1 | Acute onset of fever > 38.5 C | "Acute onset of fever >38.5°C" (Clinical criteria) |
| Ck2 | Severe arthralgia or arthritis | "severe arthralgia/arthritis" (Clinical criteria) |
| Ck3 | Not explained by other medical conditions **(J)** | "not explained by other medical conditions" (Clinical criteria) |
| Ck4 | Resides in or visited an epidemic area with reported transmission within 15 days before onset | "Residing or having visited epidemic areas having reported transmission within 15 days" (Epidemiological criteria) |
| Ck5 | Chikungunya virus isolated | "Virus isolation." (Laboratory criteria) |
| Ck6 | Chikungunya viral RNA detected by RT-PCR | "Presence of viral RNA by RT-PCR." (Laboratory criteria) |
| Ck7 | Chikungunya virus-specific IgM in a single serum sample | "Presence of virus-specific IgM antibodies in single serum sample" (Laboratory criteria) |
| Ck8 | Four-fold rise in chikungunya IgG in samples taken at least three weeks apart | "Four-fold increase in IgG values in samples collected at least three weeks apart." (Laboratory criteria) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `Ck1 AND Ck2 AND Ck3 AND (Ck5 OR Ck6 OR Ck7 OR Ck8)` | "A suspected case with laboratory confirmation." (Confirmed case) |
| Medium | probable | `Ck1 AND Ck2 AND Ck3 AND Ck4` | "A patient meeting both the clinical and epidemiological criteria." (Probable case) |
| Weak | suspect | `Ck1 AND Ck2 AND Ck3` | "Any person with acute onset of fever >38.5°C and severe arthralgia/arthritis" (Suspected case) |

- WHO confirmed is a suspected case (fever > 38.5 C and severe joint pain) with lab confirmation; atypical or neurological cases without both signs fail.

#### rabies (DOID:11260), grade B

- Source: [WHO Expert Consultation on Rabies, 3rd report, TRS 1012 (2018), section 5.1](https://www.who.int/publications/i/item/WHO-TRS-1012) ([open copy](https://www.ivi.unibe.ch/e19135/e19136/e19137/e861515/files861519/WHOExpertConsultationononRabies_3rd_ger.pdf)) (verified; levels)
- Source: [CSTE 10-ID-16, human rabies 2011 case definition](https://ndc.services.cdc.gov/case-definitions/rabies-human-2011) (verified; laboratory test list)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| R0 | Acute neurological syndrome (encephalitis) with hyperactivity (furious rabies) or paralysis (paralytic rabies), progressing towards coma and death | "an acute neurological syndrome (i.e. encephalitis) dominated by forms of hyperactivity (furious rabies)" (WHO TRS 1012 s.5.1, clinical case definition) |
| R1 | Rabies/lyssavirus antigen detected by direct fluorescent antibody (preferably brain, or nerves around hair follicles at the nape of the neck) | "Detection of Lyssavirus antigens in a clinical specimen" (CSTE 2011, laboratory criteria) |
| R2 | Rabies virus isolated (cell culture or laboratory animal) from saliva or CNS tissue | "Isolation (in cell culture or in a laboratory animal) of a Lyssavirus from saliva" (CSTE 2011, laboratory criteria) |
| R3 | Rabies-specific antibody in CSF | "in the cerebrospinal fluid (CSF)" (CSTE 2011, laboratory criteria (Lyssavirus-specific antibody)) |
| R4 | Rabies-specific antibody in serum of an unvaccinated person | "in the serum of an unvaccinated person" (CSTE 2011, laboratory criteria (Lyssavirus-specific antibody)) |
| R5 | Rabies/lyssavirus RNA detected by RT-PCR (saliva, CSF, skin or tissue) | "Detection of Lyssavirus viral RNA (using reverse transcriptase-polymerase chain reaction [RT-PCR])" (CSTE 2011, laboratory criteria) |
| R6 | Reliable history of contact (usually a bite or scratch) with a suspected, probable or confirmed rabid animal | "a suspected case plus a reliable history of contact with a suspected, probably or confirmed rabid animal" (WHO TRS 1012 s.5.1, probable case) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `R0 AND (R1 OR R2 OR R3 OR R4 OR R5)` | "a suspected or probable case that is confirmed in the laboratory" (WHO TRS 1012 s.5.1) |
| Medium | probable | `R0 AND R6` | "a suspected case plus a reliable history of contact with a suspected, probably or confirmed rabid animal" (WHO TRS 1012 s.5.1) |
| Weak | suspected | `R0` | "a case that is compatible with a clinical case definition" (WHO TRS 1012 s.5.1) |

#### Japanese encephalitis (DOID:10844), grade B+

- Source: [WHO Vaccine-Preventable Diseases Surveillance Standards: Japanese encephalitis (2018)](https://cdn.who.int/media/docs/default-source/immunization/vpd_surveillance/vpd-surveillance-standards-publication/who-surveillancevaccinepreventable-10-japaneseencephalitis-r2.pdf?sfvrsn=f1771815_10&download=true) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| J0 | Acute encephalitis syndrome: acute fever plus a change in mental status (confusion, disorientation, coma, inability to talk) or new seizures (not simple febrile seizures) | "a change in mental status (including symptoms such as confusion, disorientation, coma or inability to talk) OR" (AES clinical case definition) |
| J1 | JE virus-specific IgM in a single CSF or serum sample (IgM-capture ELISA for JE) | "demonstrate the presence of JE virus-specific IgM antibody in a single sample of CSF or serum" (Laboratory confirmation) |
| J2 | JE virus antigen in brain tissue (immunohistochemistry or immunofluorescence) | "detection of JE virus antigens in brain tissue by immunohistochemistry or immunofluorescence assay" (Laboratory confirmation) |
| J3 | JE virus genome detected by RT-PCR (or equivalent) in CSF, serum, plasma, blood or brain tissue | "detection of JE virus genome in CSF, serum, plasma, blood, or brain tissue by" (Laboratory confirmation) |
| J4 | JE virus isolated from CSF, serum, plasma, blood or brain tissue | "isolation of JE virus in CSF, serum, plasma, blood or brain tissue" (Laboratory confirmation) |
| J5 | Four-fold or greater rise in JE-specific IgG by PRNT between acute and convalescent serum | "as measured by plaque reduction neutralization test (PRNT) in serum" (Laboratory confirmation) |
| J6 | A dengue-specific test was done on the JE-positive sample **(recorded)** | "a validated dengue-specific assay has to be carried out on all JE-positive specimens." (Laboratory confirmation) |
| J7 | Close in place and time to a laboratory-confirmed JE case during an outbreak | "that occurs in close geographical and temporal relationship to a laboratory-confirmed case of JE" (Probable JE) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | laboratory-confirmed | `J0 AND (J1 OR J2 OR J3 OR J4 OR J5)` | "An AES case that has been laboratory-confirmed as JE." (Final classification) |
| Medium | probable | `J0 AND J7` | "Probable JE: An AES or suspected JE case" (Final classification) |
| Weak | suspected | `J0` | "A suspected JE case is a person meeting the definition of AES." (Final classification) |

- WHO: commercial JE IgM tests have low specificity; a dengue test must be run on all JE-positive samples (J6, recorded).

#### yellow fever (DOID:9682), grade A-

- Source: [WHO Vaccine-Preventable Diseases Surveillance Standards: yellow fever (2020)](https://cdn.who.int/media/docs/default-source/immunization/vpd_surveillance/vpd-surveillance-standards-publication/who-surveillancevaccinepreventable-23-yellowfever-r1.pdf?sfvrsn=a8d50bc6_10&download=true) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| Y0 | Acute onset of fever, with jaundice appearing within 14 days of the first symptoms | "acute onset of fever, with jaundice appearing within 14 days of onset of the first symptoms" (Suspected case) |
| Y1 | Yellow fever IgM, with no yellow fever vaccination within 30 days of illness onset | "Presence of YF IgM antibody in the absence of YF immunization within 30 days of illness onset" (Probable case) |
| Y2 | Epidemiological link to a confirmed case or an outbreak (e.g. household, work or residence in the past month) | "Epidemiological link to a confirmed case or an outbreak" (Probable case) |
| Y3 | Negative differential neutralisation tests for other flaviviruses endemic in the area, or seroconversion on yellow fever neutralisation in paired samples; no yellow fever vaccination within 30 days before onset | "Negatives results of differential neutralization testing with flaviviruses endemic in the area of exposure" (Confirmed case) |
| Y4 | Yellow fever virus genome by RT-PCR (blood or organs), antigen by immunohistochemistry (liver or other organs), or virus isolation; no yellow fever vaccination within 14 days before onset | "Detection of YF antigen in liver, or other organs by immunohistochemistry" (Confirmed case) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed | `(Y0 AND (Y1 OR Y2) AND Y3) OR (Y0 AND Y4)` | "Confirmed case: A probable case AND at least one of the following:" (Confirmed case) |
| Medium | probable | `Y0 AND (Y1 OR Y2)` | "Probable case: A suspected case AND at least one of the following:" (Probable case) |
| Weak | suspected | `Y0` | "any person with acute onset of fever" (Suspected case) |

### Ectoparasite

#### scabies (DOID:8295), grade A-

- Source: [Engelman et al., 2020 IACS Consensus Criteria for the Diagnosis of Scabies, Br J Dermatol 2020;183:808-820, Table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC7687112/table/bjd18943-tbl-0001) ([open copy](https://minerva-access.unimelb.edu.au/server/api/core/bitstreams/6af414e2-8221-5232-8c60-96fadf34cdbf/content)) (verified)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| A1 | Mites, eggs or faeces seen on light microscopy of skin samples | "A1: Mites, eggs or faeces on light microscopy of skin samples" (Table 1, A. Confirmed scabies) |
| A2 | Mites, eggs or faeces seen on the patient with a high-powered imaging device | "A2: Mites, eggs or faeces visualized on an individual using a high‐powered imaging device" (Table 1, A. Confirmed scabies) |
| A3 | Mite seen on the patient by dermoscopy | "A3: Mite visualized on an individual using dermoscopy" (Table 1, A. Confirmed scabies) |
| B1 | Scabies burrows | "B1: Scabies burrows" (Table 1, B. Clinical scabies) |
| B2 | Typical lesions affecting the male genitalia | "B2: Typical lesions affecting male genitalia" (Table 1, B. Clinical scabies) |
| T1 | Typical lesions in a typical distribution | "B3: Typical lesions in a typical distribution and two history features" (Table 1, B. Clinical scabies) |
| T2 | Atypical lesions or atypical distribution | "C2: Atypical lesions or atypical distribution and two history features" (Table 1, C. Suspected scabies) |
| H1 | Itch | "H1: Itch" (Table 1, history features) |
| H2 | Positive contact history (close contact with someone who has itch or typical lesions) | "H2: Positive contact history" (Table 1, history features) |
| X1 | Other diagnoses were considered less likely than scabies **(J)** | "A diagnosis of clinical or suspected scabies should only be made if" (Table 1, footnote (continues: other diagnoses are considered less likely)) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | confirmed scabies (A) | `A1 OR A2 OR A3` | "A. Confirmed scabies" (Table 1 (At least one of: A1, A2, A3)) |
| Medium | clinical scabies (B) | `X1 AND (B1 OR B2 OR (T1 AND H1 AND H2))` | "B. Clinical scabies" (Table 1 (At least one of: B1, B2, B3)) |
| Weak | suspected scabies (C) | `X1 AND ((T1 AND (H1 OR H2)) OR (T2 AND H1 AND H2))` | "C1: Typical lesions in a typical distribution and one history feature" (Table 1, C. Suspected scabies) |

- IACS: levels B and C only when other diagnoses are less likely than scabies.
- The criteria are for common scabies, not crusted or other atypical forms.

### Fungi

#### paracoccidioidomycosis (DOID:12662), grade B+

- Source: [Donnelly et al., EORTC/MSGERC revised definitions of invasive fungal disease, Clin Infect Dis 2020;71:1367-1376 (endemic mycoses)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7486838/) (verified)
- Source: [Thompson et al., ECMM/ISHAM global guideline for the endemic mycoses, Lancet Infect Dis 2021](https://dukespace.lib.duke.edu/server/api/core/bitstreams/a3704fe6-3801-495d-8e17-d60bbbbf291d/content) (verified; supporting)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| F1 | Histopathology or direct microscopy of a specimen from an affected site shows the distinctive form of Paracoccidioides | "showing the distinctive form of the fungus" (EORTC/MSGERC 2020, endemic mycoses, proven) |
| F2 | Paracoccidioides grown in culture from a specimen from an affected site | "Recovery by culture of the fungus from specimens from an affected site" (EORTC/MSGERC 2020, endemic mycoses, proven) |
| F3 | Blood culture grows Paracoccidioides | "Blood culture that yields the fungus" (EORTC/MSGERC 2020, endemic mycoses, proven) |
| F4 | Geographic or occupational exposure (including remote) and a compatible clinical illness **(J)** | "Evidence for geographical or occupational exposure (including remote) to the fungus" (EORTC/MSGERC 2020, endemic mycoses, probable) |
| F5 | Serology positive for Paracoccidioides (e.g. immunodiffusion) | "Immunodiffusion assays (IMMY, Norman, OK, USA) are the most widely used reference assay." (ECMM/ISHAM 2021, paracoccidioidomycosis) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | proven | `F1 OR F2 OR F3` | "Recovery by culture of the fungus from specimens from an affected site" (EORTC/MSGERC 2020, endemic mycoses, proven) |
| Weak | exposure + compatible illness + serology (our level, not an EORTC level) | `F4 AND F5` | *Our level. EORTC/MSGERC has none here.* |

- EORTC/MSGERC 2020 has no probable level for these fungi, and says there are no approved serologic tests for S. schenckii or P. brasiliensis. So the Weak level (F4 + F5) is our own, and it is not kept for training.
- ECMM/ISHAM 2021: microscopy gives a proven diagnosis; immunodiffusion is the main non-invasive test.

#### sporotrichosis (DOID:14484), grade B

- Source: [Donnelly et al., EORTC/MSGERC revised definitions of invasive fungal disease, Clin Infect Dis 2020;71:1367-1376 (endemic mycoses)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7486838/) (verified)
- Source: [Thompson et al., ECMM/ISHAM global guideline for the endemic mycoses, Lancet Infect Dis 2021](https://dukespace.lib.duke.edu/server/api/core/bitstreams/a3704fe6-3801-495d-8e17-d60bbbbf291d/content) (verified; supporting)

| ID | Item (what the LLM checks) | Source's exact words (where) |
| --- | --- | --- |
| F1 | Histopathology or direct microscopy of a specimen from an affected site shows the distinctive form of Sporothrix | "showing the distinctive form of the fungus" (EORTC/MSGERC 2020, endemic mycoses, proven) |
| F2 | Sporothrix grown in culture from a specimen from an affected site | "Recovery by culture of the fungus from specimens from an affected site" (EORTC/MSGERC 2020, endemic mycoses, proven) |
| F3 | Blood culture grows Sporothrix | "Blood culture that yields the fungus" (EORTC/MSGERC 2020, endemic mycoses, proven) |
| F4 | Geographic or occupational exposure (including remote) and a compatible clinical illness **(J)** | "Evidence for geographical or occupational exposure (including remote) to the fungus" (EORTC/MSGERC 2020, endemic mycoses, probable) |
| F5 | Serology positive for Sporothrix (e.g. immunodiffusion) | "serological testing has little use in anything other than meningitis" (ECMM/ISHAM 2021, sporotrichosis) |

| Level | Source's label | Rule | Source's exact words (where) |
| --- | --- | --- | --- |
| Strong | proven | `F1 OR F2 OR F3` | "Recovery by culture of the fungus from specimens from an affected site" (EORTC/MSGERC 2020, endemic mycoses, proven) |
| Weak | exposure + compatible illness + serology (our level, not an EORTC level) | `F4 AND F5` | *Our level. EORTC/MSGERC has none here.* |

- EORTC/MSGERC 2020 has no probable level for these fungi, and says there are no approved serologic tests for S. schenckii or P. brasiliensis. So the Weak level (F4 + F5) is our own, and it is not kept for training.
- ECMM/ISHAM 2021: culture is the standard and most sensitive test; histopathology is often negative; serology has little use except in meningitis.

## 7. Choices made where sources differ

- Amebiasis: Ontario 2023 is used instead of CDC 1990, because it separates E. histolytica from look-alike amoebae and has a probable level.
- Scrub typhus: NCDC India 2024 is used, where a positive IgM ELISA confirms; PCR and IFA come from ICMR 2015.
- Visceral leishmaniasis: India NCVBDC 2020 gives the three levels; WHO TRS 949 is a second route to Strong.
- Cutaneous and mucocutaneous leishmaniasis: histology and PCR are accepted (IDSA/ASTMH 2016) as well as WHO's smear or culture.
- Chikungunya: the WHO chikungunya-specific definition is used; CSTE 2015 is a cross-check only.
- Echinococcosis: EU 2018/945 gives Strong; the WHO-IWGE possible level gives Weak (read from a secondary copy).
- Leprosy: WHO has one level; the Strong (smear or biopsy) / Medium (cardinal signs only) split is ours. Both are kept.
- Paracoccidioidomycosis and sporotrichosis: only EORTC/MSGERC proven is kept. Exposure + illness + positive serology is our own Weak level (not kept); EORTC says no serologic test is approved for these fungi.
- Schistosomiasis: WHO counts eggs only in urine or stool; tissue eggs, antigen and PCR are recorded, not used.

## 8. Related decisions (for the LLM step)

- Each case is checked against all its own labels, then against look-alike diseases until it has 5 checks in total; cases with too few look-alikes get fewer checks (no random diseases).
- Look-alikes are in `lookalike_map.csv`: 62 pairs among the 26 diseases, taken from the Differential Diagnosis sections of 25 StatPearls chapters (not from regex results). A pair counts in both directions. `strength` is `named` (the disease itself is named) or `group` (only a group term is named, e.g. 'rickettsial infections' for scrub typhus); `found_in` gives the chapter and the words it uses. All pairs were re-read on 28 Nov 2026.
- Each check is its own prompt: one case + one disease checklist. The prompt never says whether the disease is a label or a look-alike.
- When a case has more look-alikes than free slots, they are ranked by: (a) how many of the case's labels list it, (b) `named` before `group`, (c) a fixed random seed.
- With the current data (2,295 cases): 2,851 label checks + 6,843 look-alike checks = 9,694 checks; 960 cases get fewer than 5 checks.
- One LLM judge (one model) ticks every checklist for now. A second judge from another company, with a third model to break ties, is planned but not done yet (see the README).
- After the check, any disease with fewer than 25 cases at Strong or Medium is dropped (`make_release.py`, `--min-cases 25`).
- Filarial elephantiasis was dropped before this step (weak 1999 checklist, 27 cases).

# Evaluation results

- Created: 2026-12-20T12:29:22+00:00
- Corpus: OJ L 2024/1689, 12.7.2024 (original text, before amendments)
- Questions: 76
- LLM: none / extractive

## Retrieval (provision level)

| Config | Hit@1 | Hit@5 | Recall@5 | MRR | nDCG@10 | p50 ms |
|---|---|---|---|---|---|---|
| structural/bm25 | 0.493 | 0.831 | 0.824 | 0.641 | 0.688 | 0.4 |
| structural/hybrid-lsa | 0.479 | 0.817 | 0.810 | 0.633 | 0.672 | 4.9 |
| structural/lsa | 0.479 | 0.803 | 0.796 | 0.616 | 0.652 | 4.3 |
| fixed/hybrid-lsa | 0.352 | 0.831 | 0.817 | 0.572 | 0.645 | 4.7 |
| fixed/lsa | 0.338 | 0.803 | 0.789 | 0.556 | 0.623 | 4.3 |
| fixed/bm25 | 0.324 | 0.817 | 0.810 | 0.549 | 0.619 | 0.3 |
| unit/bm25 | 0.254 | 0.704 | 0.690 | 0.458 | 0.532 | 0.2 |
| unit/hybrid-lsa | 0.211 | 0.704 | 0.690 | 0.434 | 0.510 | 4.7 |
| unit/lsa | 0.169 | 0.592 | 0.578 | 0.367 | 0.442 | 4.1 |

## Misses of the best config (structural/bm25, not in top 5)

- **q001** How does the AI Act define an 'AI system'? — gold: art_3; got: rct_18, rct_12, rct_64, art_7, rct_79
- **q002** What is a 'deployer' under the AI Act? — gold: art_3; got: rct_23, art_99, art_71, art_50, art_91
- **q003** Who counts as a 'provider' of an AI system? — gold: art_3; got: rct_79, art_6, art_71, art_26, rct_109
- **q010** Can employers use AI to recognise the emotions of their employees? — gold: art_5; got: rct_18, rct_44, rct_57, rct_14, rct_9
- **q026** Which areas does Annex III list as high-risk? — gold: anx_III; got: art_7, art_112, art_71, art_49, art_43
- **q035** For remote biometric identification, how many people must verify a match before acting on it? — gold: art_14; got: art_3, rct_17, rct_39, rct_95, rct_73
- **q043** What does a provider based outside the EU need before offering a high-risk AI system in the Union? — gold: art_22; got: art_60, art_43, art_74, art_2, art_49
- **q050** Do chatbots have to tell users that they are talking to an AI? — gold: art_50; got: anx_XIII, rct_119, rct_102, art_53, art_55
- **q068** From when does the AI Act generally apply? — gold: art_113; got: rct_23, rct_64, art_2, art_8, rct_97
- **q069** From when do the prohibitions on AI practices apply? — gold: art_113; got: art_5, rct_29, art_53, art_55, rct_179
- **q070** When do the rules on general-purpose AI models start to apply? — gold: art_113; got: rct_97, art_53, art_55, rct_112, art_51
- **q071** Why does the AI Act's definition of an AI system exclude simple rule-based software? — gold: rct_12; got: rct_103, anx_IV, art_3, art_89, anx_XII

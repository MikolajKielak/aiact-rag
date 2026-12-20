# Evaluation results

- Created: 2026-12-20T15:14:50+00:00
- Corpus: OJ L 2024/1689, 12.7.2024 (original text, before amendments)
- Questions: 259
- LLM: none / extractive

## Retrieval: held-out test questions (171 answerable)

| Config | Hit@1 | Hit@5 [95% CI] | Recall@5 | MRR [95% CI] | nDCG@10 | p50 ms |
|---|---|---|---|---|---|---|
| structural/hybrid-lsa | 0.479 | 0.825 [0.77, 0.88] | 0.819 | 0.620 [0.56, 0.68] | 0.680 | 3.8 |
| structural/bm25 | 0.468 | 0.784 [0.72, 0.84] | 0.778 | 0.610 [0.55, 0.67] | 0.673 | 0.2 |
| fixed/bm25 | 0.415 | 0.813 [0.75, 0.87] | 0.810 | 0.581 [0.52, 0.64] | 0.644 | 0.2 |
| structural/lsa | 0.409 | 0.819 [0.76, 0.88] | 0.813 | 0.580 [0.52, 0.64] | 0.648 | 3.6 |
| fixed/hybrid-lsa | 0.386 | 0.813 [0.75, 0.87] | 0.810 | 0.569 [0.51, 0.62] | 0.639 | 3.8 |
| fixed/lsa | 0.380 | 0.807 [0.75, 0.87] | 0.801 | 0.552 [0.50, 0.61] | 0.627 | 3.5 |
| unit/bm25 | 0.363 | 0.702 [0.63, 0.77] | 0.696 | 0.513 [0.46, 0.57] | 0.582 | 0.2 |
| unit/hybrid-lsa | 0.316 | 0.702 [0.63, 0.77] | 0.696 | 0.480 [0.42, 0.54] | 0.556 | 3.8 |
| unit/lsa | 0.257 | 0.661 [0.59, 0.73] | 0.655 | 0.427 [0.37, 0.48] | 0.506 | 3.4 |

## Retrieval: dev questions, used for tuning (71 answerable)

| Config | Hit@1 | Hit@5 [95% CI] | Recall@5 | MRR [95% CI] | nDCG@10 | p50 ms |
|---|---|---|---|---|---|---|
| structural/bm25 | 0.507 | 0.845 [0.76, 0.93] | 0.838 | 0.653 [0.56, 0.74] | 0.700 | 0.2 |
| structural/hybrid-lsa | 0.493 | 0.845 [0.76, 0.93] | 0.845 | 0.645 [0.56, 0.73] | 0.692 | 3.8 |
| structural/lsa | 0.507 | 0.817 [0.72, 0.90] | 0.810 | 0.637 [0.55, 0.73] | 0.690 | 3.6 |
| fixed/hybrid-lsa | 0.366 | 0.817 [0.72, 0.90] | 0.803 | 0.569 [0.49, 0.65] | 0.642 | 3.8 |
| fixed/bm25 | 0.324 | 0.803 [0.70, 0.89] | 0.796 | 0.545 [0.47, 0.63] | 0.615 | 0.2 |
| fixed/lsa | 0.324 | 0.817 [0.72, 0.90] | 0.803 | 0.534 [0.45, 0.62] | 0.606 | 3.5 |
| unit/bm25 | 0.254 | 0.704 [0.59, 0.80] | 0.690 | 0.457 [0.38, 0.54] | 0.535 | 0.2 |
| unit/hybrid-lsa | 0.211 | 0.704 [0.59, 0.80] | 0.690 | 0.427 [0.35, 0.51] | 0.504 | 3.8 |
| unit/lsa | 0.169 | 0.606 [0.49, 0.72] | 0.592 | 0.368 [0.30, 0.45] | 0.446 | 3.4 |

## Dev misses of the best config (structural/bm25, not in top 5)

- **q001** How does the AI Act define an 'AI system'? — gold: art_3; got: rct_18, rct_12, art_7, rct_64, rct_79
- **q006** How is a general-purpose AI model defined? — gold: art_3; got: anx_XI, anx_XII, rct_104, rct_97, rct_112
- **q010** Can employers use AI to recognise the emotions of their employees? — gold: art_5; got: rct_18, rct_44, rct_57, rct_14, rct_9
- **q026** Which areas does Annex III list as high-risk? — gold: anx_III; got: art_7, art_112, art_71, art_49, art_43
- **q035** For remote biometric identification, how many people must verify a match before acting on it? — gold: art_14; got: art_3, rct_17, rct_39, rct_95, rct_73
- **q043** What does a provider based outside the EU need before offering a high-risk AI system in the Union? — gold: art_22; got: art_60, art_43, art_74, art_2, art_49
- **q050** Do chatbots have to tell users that they are talking to an AI? — gold: art_50; got: anx_XIII, rct_119, rct_102, art_53, art_55
- **q068** From when does the AI Act generally apply? — gold: art_113; got: rct_23, rct_64, art_2, art_8, rct_97
- **q069** From when do the prohibitions on AI practices apply? — gold: art_113; got: art_5, rct_29, art_53, rct_179, art_55
- **q070** When do the rules on general-purpose AI models start to apply? — gold: art_113; got: rct_97, art_53, art_55, rct_112, rct_100
- **q071** Why does the AI Act's definition of an AI system exclude simple rule-based software? — gold: rct_12; got: rct_103, anx_IV, art_3, art_89, art_7

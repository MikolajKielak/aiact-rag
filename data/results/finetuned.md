# Evaluation results

- Created: 2026-12-20T15:54:04+00:00
- Corpus: OJ L 2024/1689, 12.7.2024 (original text, before amendments)
- Questions: 259
- LLM: none / extractive

## Retrieval: held-out test questions (171 answerable)

| Config | Hit@1 | Hit@5 [95% CI] | Recall@5 | MRR [95% CI] | nDCG@10 | p50 ms |
|---|---|---|---|---|---|---|
| structural/hybrid+rerank | 0.708 | 0.901 [0.85, 0.94] | 0.895 | 0.797 [0.75, 0.85] | 0.829 | 206.3 |
| structural/hybrid[bge-small-aiact]+rerank | 0.708 | 0.895 [0.85, 0.94] | 0.889 | 0.796 [0.74, 0.85] | 0.825 | 202.8 |
| structural/dense | 0.532 | 0.813 [0.75, 0.87] | 0.810 | 0.664 [0.61, 0.72] | 0.715 | 12.4 |
| structural/hybrid | 0.520 | 0.871 [0.82, 0.92] | 0.866 | 0.664 [0.61, 0.72] | 0.719 | 12.7 |
| structural/dense[bge-small-aiact] | 0.544 | 0.830 [0.77, 0.88] | 0.825 | 0.661 [0.60, 0.72] | 0.711 | 12.7 |
| structural/hybrid[bge-small-aiact] | 0.515 | 0.854 [0.80, 0.91] | 0.851 | 0.657 [0.60, 0.71] | 0.717 | 13.8 |
| structural/bm25 | 0.468 | 0.784 [0.72, 0.84] | 0.778 | 0.610 [0.55, 0.67] | 0.673 | 0.2 |

## Retrieval: dev questions, used for tuning (71 answerable)

| Config | Hit@1 | Hit@5 [95% CI] | Recall@5 | MRR [95% CI] | nDCG@10 | p50 ms |
|---|---|---|---|---|---|---|
| structural/hybrid[bge-small-aiact]+rerank | 0.620 | 0.915 [0.85, 0.97] | 0.901 | 0.754 [0.67, 0.83] | 0.788 | 202.8 |
| structural/hybrid+rerank | 0.620 | 0.901 [0.83, 0.97] | 0.887 | 0.749 [0.67, 0.83] | 0.785 | 206.3 |
| structural/hybrid | 0.563 | 0.859 [0.77, 0.93] | 0.845 | 0.697 [0.61, 0.78] | 0.726 | 12.7 |
| structural/dense[bge-small-aiact] | 0.563 | 0.831 [0.75, 0.92] | 0.824 | 0.695 [0.61, 0.78] | 0.732 | 12.7 |
| structural/hybrid[bge-small-aiact] | 0.535 | 0.831 [0.75, 0.92] | 0.824 | 0.682 [0.60, 0.77] | 0.725 | 13.8 |
| structural/dense | 0.535 | 0.817 [0.72, 0.90] | 0.803 | 0.672 [0.58, 0.76] | 0.721 | 12.4 |
| structural/bm25 | 0.507 | 0.845 [0.76, 0.93] | 0.838 | 0.653 [0.56, 0.74] | 0.700 | 0.2 |

Best on dev: **structural/hybrid[bge-small-aiact]+rerank**. Its test MRR differs from structural/bm25 by +0.186 (95% CI +0.133 to +0.240, paired bootstrap).

## Dev misses of the best config (structural/hybrid[bge-small-aiact]+rerank, not in top 5)

- **q010** Can employers use AI to recognise the emotions of their employees? — gold: art_5; got: rct_44, art_3, art_50, rct_18, rct_63
- **q025** Is AI credit scoring considered high-risk under the AI Act? — gold: anx_III; got: rct_51, rct_58, art_6, rct_173, rct_63
- **q035** For remote biometric identification, how many people must verify a match before acting on it? — gold: art_14; got: rct_17, art_3, art_26, rct_54, rct_35
- **q068** From when does the AI Act generally apply? — gold: art_113; got: rct_179, art_111, rct_23, rct_177, art_2
- **q069** From when do the prohibitions on AI practices apply? — gold: art_113; got: rct_179, art_5, rct_29, art_99, art_112
- **q070** When do the rules on general-purpose AI models start to apply? — gold: art_113; got: art_111, rct_179, art_94, rct_112, rct_97

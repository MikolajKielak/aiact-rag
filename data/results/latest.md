# Evaluation results

- Created: 2026-12-20T15:22:21+00:00
- Corpus: OJ L 2024/1689, 12.7.2024 (original text, before amendments)
- Questions: 259
- LLM: none / extractive

## Retrieval: held-out test questions (171 answerable)

| Config | Hit@1 | Hit@5 [95% CI] | Recall@5 | MRR [95% CI] | nDCG@10 | p50 ms |
|---|---|---|---|---|---|---|
| structural/hybrid+rerank | 0.708 | 0.901 [0.85, 0.94] | 0.895 | 0.797 [0.75, 0.85] | 0.829 | 233.1 |
| fixed/hybrid+rerank | 0.544 | 0.883 [0.83, 0.93] | 0.877 | 0.693 [0.64, 0.75] | 0.746 | 149.5 |
| structural/dense | 0.532 | 0.813 [0.75, 0.87] | 0.810 | 0.664 [0.61, 0.72] | 0.715 | 13.3 |
| structural/hybrid | 0.520 | 0.871 [0.82, 0.92] | 0.866 | 0.664 [0.61, 0.72] | 0.719 | 13.5 |
| fixed/hybrid | 0.503 | 0.842 [0.78, 0.89] | 0.830 | 0.650 [0.59, 0.71] | 0.702 | 13.5 |
| structural/bm25 | 0.468 | 0.784 [0.72, 0.84] | 0.778 | 0.610 [0.55, 0.67] | 0.673 | 0.2 |
| fixed/bm25 | 0.415 | 0.813 [0.75, 0.87] | 0.810 | 0.581 [0.52, 0.64] | 0.644 | 0.2 |
| fixed/dense | 0.398 | 0.725 [0.66, 0.79] | 0.722 | 0.540 [0.48, 0.60] | 0.604 | 13.4 |
| unit/bm25 | 0.363 | 0.702 [0.63, 0.77] | 0.696 | 0.513 [0.46, 0.57] | 0.582 | 0.2 |
| unit/hybrid | 0.292 | 0.667 [0.60, 0.74] | 0.661 | 0.453 [0.40, 0.51] | 0.521 | 13.3 |
| unit/dense | 0.252 | 0.515 [0.44, 0.59] | 0.512 | 0.373 [0.32, 0.43] | 0.424 | 12.9 |

## Retrieval: dev questions, used for tuning (71 answerable)

| Config | Hit@1 | Hit@5 [95% CI] | Recall@5 | MRR [95% CI] | nDCG@10 | p50 ms |
|---|---|---|---|---|---|---|
| structural/hybrid+rerank | 0.620 | 0.901 [0.83, 0.97] | 0.887 | 0.749 [0.67, 0.83] | 0.785 | 233.1 |
| structural/hybrid | 0.563 | 0.859 [0.77, 0.93] | 0.845 | 0.697 [0.61, 0.78] | 0.726 | 13.5 |
| fixed/hybrid+rerank | 0.521 | 0.887 [0.80, 0.96] | 0.873 | 0.692 [0.61, 0.77] | 0.749 | 149.5 |
| structural/dense | 0.535 | 0.817 [0.72, 0.90] | 0.803 | 0.672 [0.58, 0.76] | 0.721 | 13.3 |
| structural/bm25 | 0.507 | 0.845 [0.76, 0.93] | 0.838 | 0.653 [0.56, 0.74] | 0.700 | 0.2 |
| fixed/hybrid | 0.451 | 0.887 [0.80, 0.96] | 0.866 | 0.635 [0.55, 0.72] | 0.691 | 13.5 |
| fixed/bm25 | 0.324 | 0.803 [0.70, 0.89] | 0.796 | 0.545 [0.47, 0.63] | 0.615 | 0.2 |
| fixed/dense | 0.324 | 0.761 [0.66, 0.86] | 0.739 | 0.518 [0.43, 0.60] | 0.594 | 13.4 |
| unit/hybrid | 0.310 | 0.761 [0.66, 0.86] | 0.739 | 0.494 [0.41, 0.58] | 0.545 | 13.3 |
| unit/bm25 | 0.254 | 0.704 [0.59, 0.80] | 0.690 | 0.457 [0.38, 0.54] | 0.535 | 0.2 |
| unit/dense | 0.268 | 0.592 [0.48, 0.70] | 0.570 | 0.424 [0.34, 0.52] | 0.473 | 12.9 |

Best on dev: **structural/hybrid+rerank**. Its test MRR differs from structural/bm25 by +0.187 (95% CI +0.134 to +0.242, paired bootstrap).

## Dev misses of the best config (structural/hybrid+rerank, not in top 5)

- **q002** What is a 'deployer' under the AI Act? — gold: art_3; got: rct_13, art_26, rct_91, art_49, rct_23
- **q010** Can employers use AI to recognise the emotions of their employees? — gold: art_5; got: rct_44, art_3, art_50, rct_18, rct_63
- **q025** Is AI credit scoring considered high-risk under the AI Act? — gold: anx_III; got: rct_51, rct_58, art_6, rct_173, rct_63
- **q035** For remote biometric identification, how many people must verify a match before acting on it? — gold: art_14; got: rct_17, art_3, art_26, rct_54, rct_35
- **q068** From when does the AI Act generally apply? — gold: art_113; got: rct_179, art_111, art_74, rct_23, rct_177
- **q069** From when do the prohibitions on AI practices apply? — gold: art_113; got: rct_179, art_5, rct_29, art_99, art_112
- **q070** When do the rules on general-purpose AI models start to apply? — gold: art_113; got: rct_179, art_94, rct_112, rct_97, art_53

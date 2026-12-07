# Next-edition forecasting method

## Target and temporal evaluation

The experiment uses the existing FIFA 15–23 male-player CSV. For each player and edition, the earliest dated update is retained, with the update number used to break date ties. A next-edition record requires the same player ID and a valid Overall score in the adjacent edition. Among observed records, a change of at least three points is Rise or Fall depending on its sign. Smaller changes are Similar. FIFA 23 supplies target values for FIFA 22. The UI offers retrospective forecasts through FIFA 22.

Current inputs include age, Overall, position group, and skill attributes. Recent history includes the immediately preceding Overall rating, the corresponding rating change, and a flag for available history. The model fits missing-value medians using training rows. The training starting editions are FIFA 15–20, FIFA 21 is used for validation, and FIFA 22 → FIFA 23 is held out for reporting. A separate run excludes EA Potential, and the two- and four-point threshold sensitivity runs use FIFA 21 only.

The first Random Forest predicts next-edition record availability. The second is trained on rows with a recorded future Overall score and predicts Fall, Similar, or Rise. The reported comparisons include a direct four-class forest, a two-stage current-snapshot forest, an age-and-Overall forest, a majority baseline, and a prior-change heuristic for Stage 2. The end-to-end evaluation includes first-stage classification errors. For the paired difference versus the direct forest, the bootstrap resamples FIFA 22 players.

## Explanation and interpretation

The interface uses class-specific TreeSHAP contributions in probability space. It displays the three largest and the three smallest absolute contributions, plus the strongest positive and negative contributions. For conditional rating forecasts, the interface varies individual observed skill values by up to five rating points, bounded at 99, then reports the resulting change in Rise probability. These are sensitivities of the fitted model. They do not establish the effect of training on real players or EA ratings.

`output/forecast_metrics.json` contains the calculated class reports, confusion matrices, subgroup scores, uncertainty interval, and ablations. Regenerate it using `python -m backend.train_forecast --sensitivity`. This experiment measures prediction of in-game dataset outcomes. Any claim of literature-wide novelty requires a separate comparison against related work.

## Held-out results

The local CSV contained 161,583 distinct player-edition snapshots. The training, validation, and held-out sets used 104,924, 18,887, and 19,239 starting rows, respectively. The input file's SHA-256 was `13389f463935d257e92811eebbd50405df1a982aa45233a63d1ce075daca133e`.

| End-to-end model | Macro F1 | Rise recall |
| --- | ---: | ---: |
| Two-stage Random Forest with history | 0.3511 | 26.69% |
| Two-stage Random Forest, current snapshot only | 0.3457 | 27.16% |
| Direct four-class Random Forest | 0.3453 | 47.16% |
| Age and Overall baseline | 0.2878 | 55.37% |
| Majority-class baseline | 0.1705 | 0.00% |

Stage 1 reached 0.7049 ROC AUC and 0.8327 average precision. Stage 2 reached 0.4175 macro F1 when evaluated among observed records. The paired 95% player bootstrap interval for the two-stage macro F1 difference versus the direct model was 0.0006 to 0.0109. Excluding EA Potential reduced the two-stage macro F1 to 0.3422. The small aggregate gain on this split came with a 20.47 percentage-point reduction in Rise recall compared with the direct forest.

[Full evaluation data](../output/forecast_metrics.json)

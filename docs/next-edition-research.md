# Next-edition forecasting method

## Target and temporal evaluation

The experiment uses the existing FIFA 15–23 male-player CSV. For each player and edition, the earliest dated update is retained, with the update number used to break date ties. A next-edition record requires the same player ID and a valid Overall score in the adjacent edition. Among observed records, a change of at least three points is Rise or Fall depending on its sign. Smaller changes are Similar. FIFA 23 supplies target values for FIFA 22. The UI offers retrospective forecasts through FIFA 22.

Current inputs include age, Overall, position group, and skill attributes. Recent history includes the immediately preceding Overall rating, the corresponding rating change, and a flag for available history. The model fits missing-value medians using training rows. The training starting editions are FIFA 15–20, FIFA 21 is used for validation, and FIFA 22 → FIFA 23 is held out for reporting. A separate run excludes EA Potential, and the two- and four-point threshold sensitivity runs use FIFA 21 only.

The first Random Forest predicts next-edition record availability. The second is trained on rows with a recorded future Overall score and predicts Fall, Similar, or Rise. The reported comparisons include a direct four-class forest, a two-stage current-snapshot forest, an age-and-Overall forest, a majority baseline, and a prior-change heuristic for Stage 2. The end-to-end evaluation includes first-stage classification errors. For the paired difference versus the direct forest, the bootstrap resamples FIFA 22 players.

## Explanation and interpretation

The interface uses class-specific TreeSHAP contributions in probability space. It displays the three largest and the three smallest absolute contributions, plus the strongest positive and negative contributions. For conditional rating forecasts, the interface varies individual observed skill values by up to five rating points, bounded at 99, then reports the resulting change in Rise probability. These are sensitivities of the fitted model. They do not establish the effect of training on real players or EA ratings.

`output/forecast_metrics.json` contains the calculated class reports, confusion matrices, subgroup scores, uncertainty interval, and ablations. Regenerate it using `python -m backend.train_forecast --sensitivity`. This experiment measures prediction of in-game dataset outcomes. Any claim of literature-wide novelty requires a separate comparison against related work.

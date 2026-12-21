"""Fit only the deployed forests. The full experiment remains in train_forecast."""

import pandas as pd
from .schema import ROOT, FEATURES, COLUMNS, CURRENT
from .train_forecast import prepare_snapshots, fit_two_stage, save_bundle

if __name__ == '__main__':
    data = ROOT / 'data/FIFA_Male_Players_2015_2023.csv'
    cols = set(COLUMNS + ['fifa_update_date', 'fifa_update', 'long_name', *CURRENT])
    source = prepare_snapshots(pd.read_csv(data, usecols=lambda name: name in cols, low_memory=False))
    usable = source[source['eligible']]
    train = usable[usable.fifa_version <= 20]
    test = usable[usable.fifa_version == 22]
    features = list(FEATURES)
    save_bundle(source, test, features, fit_two_stage(train, features))

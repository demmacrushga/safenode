"""Unusual-load detection on SIMULATED data. Shows the method only."""
import numpy as np
from sklearn.ensemble import IsolationForest

rng = np.random.default_rng(7)


def normal_load(hours):
    base = 6 + 5 * ((hours >= 18) & (hours <= 23)) + 2 * ((hours >= 5) & (hours <= 8))
    return base + rng.normal(0, 0.8, hours.size)


def features(hours, amps):
    angle = 2 * np.pi * hours / 24
    return np.column_stack([np.sin(angle), np.cos(angle), amps])


train_hours = np.tile(np.arange(24), 28)
model = IsolationForest(contamination=0.02, random_state=7)
model.fit(features(train_hours, normal_load(train_hours)))

test_hours = np.tile(np.arange(24), 14)
amps = normal_load(test_hours)
truth = np.zeros(test_hours.size, dtype=bool)
chosen = rng.choice(test_hours.size, 15, replace=False)
amps[chosen] += rng.uniform(5, 12, chosen.size)   # injected overloads
truth[chosen] = True

flagged = model.predict(features(test_hours, amps)) == -1
caught = int((flagged & truth).sum())
false = int((flagged & ~truth).sum())
print(f"Injected overloads caught: {caught} of {truth.sum()}")
print(f"False warnings: {false} in {(~truth).sum()} normal hours")

# Compare with the simplest alternative: one fixed current limit.
limit = np.quantile(normal_load(train_hours), 0.98)
simple = amps > limit
print(f"Fixed limit ({limit:.1f} A): caught {int((simple & truth).sum())}, "
      f"false warnings {int((simple & ~truth).sum())}")

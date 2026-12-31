# Can we measure impact without an experiment?

*Personal portfolio project on public data. Not work for a client or employer.*

A 1970s US job-training programme was tested with a real randomised trial, so the true answer is known: training raised yearly earnings by about **$1,794**. This project hides the trial's control group, replaces it with 15,992 ordinary survey respondents, and checks which methods find their way back.

**Short answer: careful methods got close, but a warning test shows that was partly luck.**

## Results

| Method | Estimated effect |
| --- | --- |
| **Randomised trial (truth)** | **+$1,794** (95% interval $580 to $3,180) |
| Simple comparison | -$8,498 |
| Before-after against others (difference-in-differences) | +$3,621 |
| Regression | +$1,215 |
| Matching to 5 similar people | +$1,503 |
| Weighting | +$1,252 |
| Weighting plus regression (doubly robust) | +$1,539 |

![Estimates](figures/estimates.png)

- **The simple comparison is not just wrong, it has the wrong sign.** Trainees were poorer to begin with, so training looks harmful.
- **Difference-in-differences overshoots.** Trainees' earnings had just dropped before the programme, so part of their later rise would probably have happened anyway.
- **Matching and weighting land inside the true range**, because they compare trainees with similar people.

## The warning: a placebo test

1975 is the year before the programme, so training could not have changed those earnings. A trustworthy method should therefore find an effect of **zero** there. None did:

| Method | "Effect" on 1975 earnings (should be $0) |
| --- | --- |
| Regression | -$1,086 |
| Matching | -$1,471 |
| Weighting | -$1,421 |
| Doubly robust | -$1,304 |

Without 1975 earnings to adjust for, trainees still differ from the "similar" people in ways the data does not show. In real life there is no trial to check against, so this test would be the only clue. **Conclusion: use these methods when a trial is impossible, always run a placebo test, and say out loud that the answer may be wrong.**

## Limits

185 trainees, one programme, one place and time. Weighting really uses only about 263 of the 15,992 survey people. Matching ranges come from a simple bootstrap, which is approximate.

## Run it

```bash
pip install -r requirements.txt
python impact.py    # about 2 minutes
```

## Credits

Data: LaLonde (1986) and Dehejia and Wahba (1999), through the `causaldata` collection in [Rdatasets](https://github.com/vincentarelbundock/Rdatasets).

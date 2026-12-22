# Contributing

`bleedcheck/checks.py` has all rules and runs without Krita. `bleedcheck/plugin.py` is the window.

```sh
python3 -m pytest tests/test_checks.py
xvfb-run bash tests/krita.sh    # in the real Krita; it puts plugins into your Krita folder and writes kritarc, so use a test account
```

A new rule needs a test with a picture that has the problem and one that looks alike and is fine.

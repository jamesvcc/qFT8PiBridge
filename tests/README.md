# Tests

The current tests validate the repository foundation only:

```bash
python3 -m unittest discover -s tests -v
```

Add application tests alongside the implementation. Hardware and radio acceptance must be recorded separately from software fixtures. No test should transmit automatically.

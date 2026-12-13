# Tests

The current tests validate the repository foundation only:

```bash
python3 -m unittest discover -s tests -v
```

Add application tests alongside the implementation. Hardware and radio acceptance must be recorded separately from software fixtures. No test should transmit automatically.

Source header validation checks the actual start of applicable Git-tracked and non-ignored new source files against the [header standard](../docs/development/SOURCE_HEADERS.md). Run only these checks with `python3 -m unittest discover -s tests -p 'test_source_headers.py' -v`.

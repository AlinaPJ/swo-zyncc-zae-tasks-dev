# Tests

## File structure

The structure here closely matches the file structure in the rest of the
repository, but with each file and directory prefixed with `test_`. Each of
those `test_….py` files contain test cases to verify if functions in their
counterpart files work as expected.

For example, the file:
`tests/test_transformations/test_oracle_db/test_validators.py`
contains tests for functions in: `transformations/oracle_db/validators.py`.

## TestCases

In each `test_*.py` module there will be one or more test cases. These should
inherit from `taskrunner.test.utils.ZaeTestCase`. This ensures caches (cached
functions) are cleared between tests and that paths in settings are overwritten
with temporary locations which are removed after tests.

If any tests in a test case need to interact with the database use the
`taskrunner.test.utils.SimpleArangoZaeTestCase` instead. This sets the `db`
attribute of the test case to a database handler and ensures that the `testing`
database is used, to prevent interference with the normal database.
This class does not clear objects from the database between tests, if that is
desired use `taskrunner.test.utils.ArangoZaeTestCase` instead.

## Fake data

**We do not want any identifiable client data in this repository.**
All tests must use fake or anonymised data.

For creating models with fake data the factories from `taskrunner.test.factories`
can be used. These use Faker to fill the models with random values.

Test files are often based on real data but manually modified to a more minimal
sample and with all identifiable data replaced with fake data.

When manually specifying values we use [Star Trek](https://memory-alpha.fandom.com/)
references, usually starting with names of chief medical officers:
- Julian 'Jules' Bashir
- Beverly Crusher
- EMH Mark I 'The Doctor'
- Phlox
- Leonard 'Bones' McCoy
- Katherine Pulaski
- T'Ana
- Joseph M'Benga

Then other concepts such as ships and stations:
- USS Enterprise NCC-1701
- USS Defiant NX-74205
- USS Voyager NCC-74656
- USS Reliant NCC-1864
- USS Cerritos NCC-75567
- Deep Space 9
- Deep Space Station K-7

And other main characters, factions, or other concepts.

## Test running

Normally you do not have to worry about running these tests. If new commits are
pushed to the tasks repository on GitHub the test will be executed in
GitHub Actions. If any tests fail you can get notified by GitHub. The
pipeline results are also checked before branches are merged into dev or master.

Any tests that use the database should be executed using the `make` commands for
running tests, since these also set the `DATABASE_NAME` environment variable to
`testing`, to ensure the test database does not interfere with the default
database. Specific tests can be selected by adding a `tests` arg. For example:

```bash
make unittests
make unittests tests=tests.test_transformations.test_utils
```

When running the ZAE via docker compose the following command can be used to
execute the tests:

```bash
docker compose exec -w /tasks python make unittests
```

In the pipelines in addition to the unittests defined in this directory, linting
checks are performed. The linting tests check the code style and consistency.

## Override settings

Tests which use functions using settings can override those settings by also
importing the `settings` object and using its `override` method. This overrides
the specified setting with the new value until the end of that test.

```python
from taskrunner.consts import settings

settings.override(self, taskrunner_branch='main')
```

Some settings relate to directory paths, and should point to existing directories.
To create a temporary directory which is also cleaned up at the end of a test use
the `tempfile` module.

```python
import tempfile

output_path = tempfile.TemporaryDirectory()
self.addCleanup(output_path.cleanup)

settings.override(self, output_path=output_path.name)
```

# Test ORust programs

Write named test blocks with `expect` assertions. Keep tests close to the
behavior they exercise and use fresh values in each test to avoid accidental
state sharing.

```orust
int add(int left, int right) {
  return left + right;
}

test "adds two amounts" {
  expect(add(2, 3) == 5);
}

test "zero leaves the amount unchanged" {
  expect(add(8, 0) == 8);
}
```

## Run tests

From a project directory, run

```sh
orust test
```

Use `orust test src/main.or` to select a source entry point. The command
generates Rust and invokes Cargo's test runner. Pass `--features` with a
comma-separated feature list when needed. `--offline` requires dependencies
to be available in Cargo's cache.

## Test state and boundaries

For classes, construct an instance in the test, invoke the method, and check
the resulting state. Include empty collections, optional values, invalid
inputs, and error paths where relevant. Use a separate test for each case so
a failure identifies the behavior that changed.

## Test documentation examples

Put a fenced ORust example under an `@example` tag and run
`orust test src/main.or --doc`. The compiler extracts and compiles examples,
and reports failures against the documentation comment location. Keep
examples deterministic and avoid network access or private credentials.

## Check the toolchain

Run `orust check` before investigating a failing test. If the error comes from
Rust's type or borrow checker, inspect `orust emit src/main.or` and review
the [diagnostics reference](diagnostics.md). For compiler contributions, run
`cargo test --workspace` and the checks in the
[release guide](../maintainers/releasing.md).

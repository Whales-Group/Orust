# Errors and recovery

Use an `error` declaration to describe an expected failure and a `throws`
clause to expose it in a function signature. The generated Rust uses
`Result` with the declared error type or the runtime error type.

## Declare a failure

```orust
error Missing { String path }

String load(String path) throws Missing {
  if (path == "") {
    throw new Missing(path);
  }
  return path;
}
```

Include enough context for recovery, such as the path that failed validation.
Avoid storing credentials or other sensitive values in errors that may be
logged.

## Multiple variants

An error can contain named variants when the caller needs to distinguish
different failures.

```orust
error ParseError {
  Missing(String path) => "missing";
  Invalid(String path) => "invalid";
}

String parse(String path) throws ParseError {
  if (path == "") {
    throw new ParseError.Missing(path);
  }
  return path;
}
```

## Handle asynchronous failures

```orust
error Missing { String path }

Future<String> load(String path) async throws Missing {
  if (path == "") {
    throw new Missing(path);
  }
  return path;
}

async void main() {
  try {
    var contents = await load("notes.txt");
    print(contents);
  } catch (error) {
    print("Could not load the path");
  }
}
```

A throwing operation can propagate to a throwing caller. Catch a failure
where you can take a meaningful action, such as retrying with a corrected
input. Async functions return lazy futures that must be awaited or spawned.
See [async semantics](async.md) for task ownership and join errors.

## Panics and expected failures

An invalid index or an unwrap of an absent value can panic at runtime.
Validate external input and represent expected failures explicitly. The
runtime provides friendly messages for recognized panics, but it does not
turn a panic into a recoverable result. Test both normal and failure paths
with [test blocks](../tooling/testing.md).

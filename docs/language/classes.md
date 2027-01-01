# Classes and interfaces

Classes group state and behavior. Methods can read and update fields on the
current instance. ORust emits Rust types and implementations, so ownership
and borrowing rules still apply to values passed between functions.

## Fields and methods

```orust
class Counter {
  int value = 0;

  void increment() {
    value = value + 1;
  }
}

void main() {
  var counter = new Counter();
  counter.increment();
  print(counter.value);
}
```

A default field value can be used when constructing the class. A method
that changes state receives mutable access in the generated Rust. Keep
mutable borrows short when callers also need to read the value.

## Constructors

Use initializing parameters to assign fields from constructor arguments.
Defaults and named arguments are useful when a value has optional settings.

```orust
class Reader {
  String text;
  Reader(this.text = "hello");

  factory Reader.from(String text) {
    return new Reader(text);
  }
}

void main() {
  var reader = new Reader(text: "notes");
  var other = new Reader.from("more notes");
  print(reader.text);
  print(other.text);
}
```

Factory constructors can return an instance through another constructor.
Keep validation at construction boundaries so callers do not have to repeat
it at every use.

## Interfaces and generics

```orust
interface Speak {
  String speak();
}

class Dog implements Speak {
  String speak() { return "woof"; }
}
```

An interface maps to a Rust trait. An interface may extend another interface
and declare associated types. Classes provide the required methods and
associated types. A generic bound allows static dispatch, while an owned
interface value is represented as a boxed trait object. Rust checks object
compatibility and the signatures of implementations.

## Visibility and modules

Declarations are private by default. Use `export` for a class or interface
that other modules should import. Use `private` for implementation details
and `internal` for crate-level visibility where appropriate. See
[modules](modules.md) for import paths and re-exports and
[traits](traits.md) for associated types and built-in capabilities.

## Ownership at API boundaries

Use `lend` when a function only needs to read an instance, and `lend mut`
when it needs exclusive mutable access. Use `copy` for an owned clone when
the type supports it. See [ownership and cleanup](drop.md) for lifetime and
drop behavior.

# Bank Ledger

A small ORust bank-ledger example, split into account, transaction, bank, and
report modules. It prints sample account balances and transaction history.

Amounts are represented as integer cents. The account model includes a
withdrawal eligibility check, and the report includes a UTC timestamp produced
with the Rust `chrono` crate through ORust's Rust interop.

Run `orust run` from this directory. The CLI generates Rust under
`target/rust`; Cargo resolves `chrono` and builds the application.

#[test]
fn only_shared_classes_get_reference_counted_storage() {
    let shared = orust_syntax::parse("shared class Counter { int count = 0; int get() { return count; } void inc() { count = count + 1; } }").unwrap();
    let output = orust_emit::emit(&shared);
    assert!(output.contains("Rc<RefCell<CounterData>>"));
    assert!(output.contains("fn borrow(&self)"));
    assert!(output.contains("fn borrow_mut(&self)"));
    assert!(output.contains("let __orust_shared = self.0.borrow(); __orust_shared.count"));
    assert!(output.contains("let mut __orust_shared = self.0.borrow_mut(); __orust_shared.count = __orust_shared.count + 1"));
    let ordinary = orust_syntax::parse("class Counter { int count = 0; }").unwrap();
    assert!(!orust_emit::emit(&ordinary).contains("Rc<RefCell"));
}

#[test]
fn shared_classes_use_async_mutex_when_spawn_is_present() {
    let program = orust_syntax::parse(
        "shared class Counter { int count = 0; int get() async { return count; } } async void main() { var counter = new Counter(); spawn counter.get(); }",
    )
    .unwrap();
    let output = orust_emit::emit(&program);
    assert!(output.contains("Arc<Mutex<CounterData>>"));
    assert!(output.contains("use orust_runtime::tokio::sync::Mutex;"));
    assert!(output.contains("async fn get(&self"));
    assert!(output.contains("let __orust_shared = self.0.lock().await; __orust_shared.count"));
    assert!(!output.contains("Rc<RefCell<CounterData>>"));
}

#[test]
fn unsupported_shared_control_flow_is_not_silently_discarded() {
    let program = orust_syntax::parse(
        "shared class Counter { int count = 0; void reset() { if (count > 0) { count = 0; } } }",
    )
    .unwrap();
    let output = orust_emit::emit(&program);
    assert!(
        output.contains("compile_error!(\"control flow in shared methods is not supported yet\")"),
        "{output}"
    );
}

use orust_syntax::parse;

#[test]
fn invalid_semantic_fixture_reports_registered_codes() {
    let source = include_str!("../../tests/cases/semantic-types-invalid.or");
    let program = parse(source).expect("invalid semantic fixture must parse");
    let diagnostics = orust_lower::analyze(&program);
    assert_eq!(diagnostics.len(), 4, "{diagnostics:?}");
    for (code, needle) in [
        ("OR0700", "Thing"),
        ("OR0701", "Duplicate"),
        ("OR0702", "Parcel"),
        ("OR0703", "key"),
    ] {
        assert!(
            diagnostics
                .iter()
                .any(|d| d.code == code && d.message.contains(needle)),
            "missing {code} mentioning {needle}: {diagnostics:?}"
        );
    }
}

#[test]
fn valid_semantic_fixture_has_no_diagnostics() {
    let source = include_str!("../../tests/cases/semantic-types-valid.or");
    let program = parse(source).expect("valid semantic fixture must parse");
    let diagnostics = orust_lower::analyze(&program);
    assert!(diagnostics.is_empty(), "{diagnostics:?}");
}

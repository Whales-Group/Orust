//! Semantic analysis for ORust. The syntax AST retains source type text for
//! emitter compatibility; this crate parses that text into a typed view.
use orust_syntax::{Class, Function, Item, Program, Span};
use std::collections::{HashMap, HashSet};

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Type {
    Named {
        path: Vec<String>,
        args: Vec<Type>,
        nullable: bool,
    },
    Ref {
        mutable: bool,
        inner: Box<Type>,
    },
    Tuple(Vec<Type>),
    Function(Vec<Type>),
    Record,
    Opaque(String),
}
impl Type {
    pub fn parse(source: &str) -> Self {
        let s = source.trim();
        if let Some(t) = s.strip_prefix("&mut ") {
            return Self::Ref {
                mutable: true,
                inner: Box::new(Self::parse(t)),
            };
        }
        if let Some(t) = s.strip_prefix('&') {
            return Self::Ref {
                mutable: false,
                inner: Box::new(Self::parse(t)),
            };
        }
        if s.starts_with("record{") && s.ends_with('}') {
            return Self::Record;
        }
        if s.starts_with("function(") && s.ends_with(')') {
            return Self::Function(
                split_top(&s[9..s.len() - 1], ',')
                    .into_iter()
                    .map(Self::parse)
                    .collect(),
            );
        }
        if s.starts_with('(') && s.ends_with(')') {
            return Self::Tuple(
                split_top(&s[1..s.len() - 1], ',')
                    .into_iter()
                    .map(Self::parse)
                    .collect(),
            );
        }
        let (base, nullable) = s.strip_suffix('?').map_or((s, false), |v| (v, true));
        if let Some(open) = base.find('<') {
            if base.ends_with('>') {
                let path = base[..open].trim().split("::").map(str::to_owned).collect();
                let args = split_top(&base[open + 1..base.len() - 1], ',')
                    .into_iter()
                    .map(Self::parse)
                    .collect();
                return Self::Named {
                    path,
                    args,
                    nullable,
                };
            }
        }
        if base.is_empty() {
            return Self::Opaque(s.to_owned());
        }
        Self::Named {
            path: base.split("::").map(str::to_owned).collect(),
            args: Vec::new(),
            nullable,
        }
    }
}
fn split_top(s: &str, sep: char) -> Vec<&str> {
    if s.trim().is_empty() {
        return vec![];
    }
    let mut depth = 0i32;
    let mut start = 0;
    let mut out = vec![];
    for (i, c) in s.char_indices() {
        match c {
            '<' | '(' | '{' => depth += 1,
            '>' | ')' | '}' => depth -= 1,
            _ => {}
        }
        if c == sep && depth == 0 {
            out.push(s[start..i].trim());
            start = i + c.len_utf8();
        }
    }
    out.push(s[start..].trim());
    out
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SemanticDiagnostic {
    pub code: &'static str,
    pub message: String,
    pub span: Span,
}
#[derive(Clone, Copy)]
struct Symbol {
    arity: usize,
}

pub fn analyze(program: &Program) -> Vec<SemanticDiagnostic> {
    let mut out = Vec::new();
    let mut symbols = HashMap::<String, Symbol>::new();
    for item in &program.items {
        let (name, sym) = match &item.node {
            Item::Class(c) => (
                &c.name,
                Symbol {
                    arity: c.generics.len(),
                },
            ),
            Item::Interface(i) => (&i.name, Symbol { arity: 0 }),
            Item::Enum(e) => (
                &e.name,
                Symbol {
                    arity: e.generics.len(),
                },
            ),
            Item::Error(e) => (&e.name, Symbol { arity: 0 }),
            Item::TypeAlias(a) => (
                &a.name,
                Symbol {
                    arity: a.generics.len(),
                },
            ),
            Item::Newtype(n) => (&n.name, Symbol { arity: 0 }),
            _ => continue,
        };
        if symbols.insert(name.clone(), sym).is_some() {
            out.push(SemanticDiagnostic {
                code: "OR0701",
                message: format!("type {name} is declared more than once"),
                span: item.span,
            });
        }
    }
    let mut imports: HashSet<String> = program
        .rust_uses
        .iter()
        .filter_map(|s| s.split("::").last().map(str::to_owned))
        .collect();
    // Generic parameters and associated types are valid names in their declaring scope.
    for item in &program.items {
        match &item.node {
            Item::Class(c) => {
                imports.extend(c.generics.iter().cloned());
                imports.extend(c.associated_types.iter().map(|(name, _)| name.clone()));
                for f in &c.methods {
                    imports.extend(f.generics.iter().cloned());
                }
            }
            Item::Function(f) => imports.extend(f.generics.iter().cloned()),
            Item::Interface(i) => {
                imports.extend(i.associated_types.iter().cloned());
                for f in &i.methods {
                    imports.extend(f.generics.iter().cloned());
                }
            }
            Item::Enum(e) => imports.extend(e.generics.iter().cloned()),
            Item::TypeAlias(a) => imports.extend(a.generics.iter().cloned()),
            _ => {}
        }
    }

    let builtins: HashSet<&str> = [
        "void", "int", "double", "bool", "String", "dynamic", "Never", "List", "Map", "Set",
        "Future", "Iterator", "Stream", "Channel", "Task", "Option", "Result", "Box", "Vec",
        "HashMap", "HashSet", "Fn", "FnMut", "FnOnce", "u8", "u16", "u32", "u64", "u128", "usize",
        "i8", "i16", "i32", "i64", "i128", "isize", "f32", "f64", "str", "Self", "Error",
    ]
    .into_iter()
    .collect();
    for item in &program.items {
        match &item.node {
            Item::Class(c) => {
                for f in &c.fields {
                    check_ty(&f.ty, f.span, &symbols, &builtins, &imports, &mut out);
                }
                for ctor in &c.constructors {
                    for p in &ctor.params {
                        check_ty(&p.ty, p.span, &symbols, &builtins, &imports, &mut out);
                    }
                }
                for m in &c.methods {
                    check_fn(m, &symbols, &builtins, &imports, &mut out);
                }
                check_impls(c, program, &mut out, item.span);
            }
            Item::Function(f) => check_fn(f, &symbols, &builtins, &imports, &mut out),
            Item::Interface(i) => {
                for f in &i.methods {
                    check_fn(f, &symbols, &builtins, &imports, &mut out)
                }
            }
            Item::TypeAlias(a) => {
                check_ty(&a.ty, item.span, &symbols, &builtins, &imports, &mut out)
            }
            Item::Newtype(n) => {
                check_ty(&n.inner, item.span, &symbols, &builtins, &imports, &mut out)
            }
            Item::Enum(e) => {
                for v in &e.variants {
                    for t in &v.fields {
                        check_ty(t, v.span, &symbols, &builtins, &imports, &mut out)
                    }
                }
            }
            Item::Error(e) => {
                for f in &e.fields {
                    check_ty(&f.ty, f.span, &symbols, &builtins, &imports, &mut out)
                }
            }
            Item::Extension(e) => {
                for f in &e.methods {
                    check_fn(f, &symbols, &builtins, &imports, &mut out)
                }
            }
        }
    }
    out
}
fn check_fn(
    f: &Function,
    s: &HashMap<String, Symbol>,
    b: &HashSet<&str>,
    i: &HashSet<String>,
    o: &mut Vec<SemanticDiagnostic>,
) {
    for p in &f.params {
        check_ty(&p.ty, p.span, s, b, i, o)
    }
    check_ty(&f.return_type, f.span, s, b, i, o)
}
fn check_ty(
    src: &str,
    span: Span,
    s: &HashMap<String, Symbol>,
    b: &HashSet<&str>,
    imports: &HashSet<String>,
    o: &mut Vec<SemanticDiagnostic>,
) {
    check_node(&Type::parse(src), src, span, s, b, imports, o)
}
fn check_node(
    t: &Type,
    src: &str,
    span: Span,
    s: &HashMap<String, Symbol>,
    b: &HashSet<&str>,
    imports: &HashSet<String>,
    o: &mut Vec<SemanticDiagnostic>,
) {
    match t {
        Type::Named { path, args, .. } => {
            let Some(n) = path.last() else { return };
            if path.len() == 1
                && !b.contains(n.as_str())
                && !s.contains_key(n)
                && !imports.contains(n)
            {
                o.push(SemanticDiagnostic {
                    code: "OR0700",
                    message: format!("unknown type {n} in {src}"),
                    span,
                });
                return;
            }
            if let Some(sym) = s.get(n) {
                if args.len() != sym.arity {
                    o.push(SemanticDiagnostic {
                        code: "OR0702",
                        message: format!(
                            "type {n} expects {} type argument(s), but {src} supplies {}",
                            sym.arity,
                            args.len()
                        ),
                        span,
                    });
                }
            }
            for a in args {
                check_node(a, src, span, s, b, imports, o)
            }
        }
        Type::Ref { inner, .. } => check_node(inner, src, span, s, b, imports, o),
        Type::Tuple(v) | Type::Function(v) => {
            for a in v {
                check_node(a, src, span, s, b, imports, o)
            }
        }
        Type::Record | Type::Opaque(_) => {}
    }
}
fn check_impls(c: &Class, p: &Program, o: &mut Vec<SemanticDiagnostic>, span: Span) {
    for impl_ty in &c.implements {
        let name = impl_ty.split('<').next().unwrap_or(impl_ty).trim();
        let Some(i) = p.items.iter().find_map(|x| match &x.node {
            Item::Interface(v) if v.name == name => Some(v),
            _ => None,
        }) else {
            continue;
        };
        let methods: HashSet<&str> = c.methods.iter().map(|m| m.name.as_str()).collect();
        for m in &i.methods {
            if m.body.is_empty() && !methods.contains(m.name.as_str()) {
                o.push(SemanticDiagnostic {
                    code: "OR0703",
                    message: format!(
                        "class {} implements {} but is missing method {}",
                        c.name, i.name, m.name
                    ),
                    span,
                });
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use orust_syntax::parse;

    #[test]
    fn parses_nested_generic_and_nullable_types() {
        let ty = Type::parse("Map<String, List<int>>?");
        assert!(matches!(ty, Type::Named { nullable: true, args, .. } if args.len() == 2));
    }

    #[test]
    fn diagnoses_unknown_types_and_wrong_generic_arity() {
        let program =
            parse("class Box<T> { T value; } void f(Box<int, bool> value, Ghost missing) {}")
                .unwrap();
        let diagnostics = analyze(&program);
        assert!(diagnostics
            .iter()
            .any(|d| d.code == "OR0700" && d.message.contains("Ghost")));
        assert!(diagnostics
            .iter()
            .any(|d| d.code == "OR0702" && d.message.contains("Box")));
        assert!(!diagnostics
            .iter()
            .any(|d| d.message.contains("unknown type T")));
    }

    #[test]
    fn diagnoses_missing_interface_methods() {
        let program =
            parse("interface Speak { void speak(); } class Dog implements Speak {} ").unwrap();
        let diagnostics = analyze(&program);
        assert!(diagnostics
            .iter()
            .any(|d| d.code == "OR0703" && d.message.contains("speak")));
    }
}

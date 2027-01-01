//! Rendering of ORust documentation comments and tags as Rust attributes and docs.

use orust_syntax::{DocBlock, DocTag, Item, Program, Span};

fn source_line(source: &str, offset: usize) -> usize {
    source[..offset.min(source.len())]
        .bytes()
        .filter(|byte| *byte == b'\n')
        .count()
        + 1
}

pub(super) fn emit_item_docs(
    out: &mut String,
    program: &Program,
    span: Span,
    include_comments: bool,
) {
    if include_comments {
        for comment in program
            .leading_trivia(span)
            .into_iter()
            .filter(|comment| !comment.kind.is_doc())
        {
            out.push_str(&comment.text);
            out.push('\n');
        }
    }
    let item_line = source_line(&program.source, span.start);
    let candidates = program
        .comments
        .iter()
        .filter(|comment| comment.kind.is_doc() && comment.span.end <= span.start)
        .collect::<Vec<_>>();
    let Some(last) = candidates
        .iter()
        .rposition(|comment| comment.line_end + 1 >= item_line)
    else {
        return;
    };
    let mut first = last;
    while first > 0 && candidates[first - 1].line_end + 1 >= candidates[first].line_start {
        first -= 1;
    }
    let text = candidates[first..=last]
        .iter()
        .map(|comment| comment.text.as_str())
        .collect::<Vec<_>>()
        .join("\n");
    if let Some(comment) = candidates.get(first) {
        let doc = DocBlock::parse(
            &text,
            Span {
                start: comment.span.start,
                end: candidates[last].span.end,
            },
        );
        let doc = if doc.tags.iter().any(|tag| matches!(tag, DocTag::InheritDoc)) {
            program.resolved_docs_for_span(span).unwrap_or(doc)
        } else {
            doc
        };
        emit_doc_attributes(out, &doc, program);
        render_doc_block(out, &doc, program);
    }
}

fn emit_doc_attributes(out: &mut String, doc: &DocBlock, program: &Program) {
    for tag in &doc.tags {
        match tag {
            DocTag::Internal => out.push_str("#[doc(hidden)]\n"),
            DocTag::Deprecated { since, note } => {
                // `deprecated(note = ...)` is itself rendered as Markdown by rustdoc,
                // but it has no reliable item scope for intra-doc links. Keep the
                // renamed target readable without emitting a link that can warn or ICE.
                let note = rewrite_doc_links(note, program)
                    .replace("[`", "")
                    .replace("`]", "")
                    .replace('"', "\\\"");
                if let Some(since) = since {
                    out.push_str(&format!(
                        "#[deprecated(since = \"{}\", note = \"{}\")]\n",
                        since.replace('"', "\\\""),
                        note
                    ));
                } else {
                    out.push_str(&format!("#[deprecated(note = \"{note}\")]\n"));
                }
            }
            _ => {}
        }
    }
}

fn render_doc_block(out: &mut String, doc: &DocBlock, program: &Program) {
    for line in doc.body.lines() {
        out.push_str("///");
        if !line.is_empty() {
            out.push(' ');
            out.push_str(&rewrite_doc_links(line, program));
        }
        out.push('\n');
    }
    let sections = [
        "# Type parameters",
        "# Arguments",
        "# Returns",
        "# Errors",
        "# Panics",
        "# Examples",
        "# See also",
        "# Authors",
    ];
    for heading in sections {
        let matching = doc
            .tags
            .iter()
            .filter(|tag| matches_doc_section(tag, heading))
            .collect::<Vec<_>>();
        if matching.is_empty() {
            continue;
        }
        out.push_str("///\n/// ");
        out.push_str(heading);
        out.push('\n');
        for tag in matching {
            match tag {
                DocTag::TypeParam { name, desc } | DocTag::Param { name, desc } => {
                    out.push_str(&format!("/// - `{name}`: {desc}\n"));
                }
                DocTag::Returns(desc) | DocTag::Panics(desc) => {
                    out.push_str(&format!("/// {desc}\n"));
                }
                DocTag::Throws { ty, desc } => {
                    out.push_str(&format!("/// [`{ty}`]: {desc}\n"));
                }
                DocTag::Example { title, code } => {
                    if let Some(title) = title {
                        out.push_str(&format!("/// {title}\n"));
                    }
                    out.push_str("/// ```orust\n");
                    for line in code.lines() {
                        out.push_str("/// ");
                        out.push_str(line);
                        out.push('\n');
                    }
                    out.push_str("/// ```\n");
                }
                DocTag::See(link) => {
                    out.push_str(&format!("/// {}\n", rewrite_doc_links(link, program)))
                }
                DocTag::Author { name, email, url } => {
                    let mut value = name.clone();
                    if let Some(email) = email {
                        value.push_str(&format!(" <{email}>"));
                    }
                    if let Some(url) = url {
                        value.push_str(&format!(" ({url})"));
                    }
                    out.push_str(&format!("/// - {value}\n"));
                }
                _ => {}
            }
        }
    }
    for tag in &doc.tags {
        match tag {
            DocTag::Since(version) => out.push_str(&format!("///\n/// *Since {version}*\n")),
            DocTag::Version(version) => out.push_str(&format!("///\n/// *Version {version}*\n")),
            DocTag::License(license) => out.push_str(&format!("///\n/// License: {license}\n")),
            DocTag::Copyright(copyright) => {
                out.push_str(&format!("///\n/// Copyright: {copyright}\n"))
            }
            DocTag::Note(text) => out.push_str(&format!("///\n/// > Note: {text}\n")),
            DocTag::Warning(text) => out.push_str(&format!("///\n/// > Warning: {text}\n")),
            DocTag::Deprecated { since, note } => {
                let prefix = since
                    .as_deref()
                    .map_or(String::new(), |value| format!("since {value} "));
                out.push_str(&format!(
                    "///\n/// Deprecated {prefix}{}\n",
                    rewrite_doc_links(note, program)
                ));
            }
            DocTag::Category(_) | DocTag::Todo(_) | DocTag::Internal | DocTag::InheritDoc => {}
            DocTag::Unknown { name, text } => {
                out.push_str("/// @");
                out.push_str(name);
                if !text.is_empty() {
                    out.push(' ');
                    out.push_str(text);
                }
                out.push('\n');
            }
            _ => {}
        }
    }
}

fn matches_doc_section(tag: &DocTag, heading: &str) -> bool {
    match heading {
        "# Type parameters" => matches!(tag, DocTag::TypeParam { .. }),
        "# Arguments" => matches!(tag, DocTag::Param { .. }),
        "# Returns" => matches!(tag, DocTag::Returns(_)),
        "# Errors" => matches!(tag, DocTag::Throws { .. }),
        "# Panics" => matches!(tag, DocTag::Panics(_)),
        "# Examples" => matches!(tag, DocTag::Example { .. }),
        "# See also" => matches!(tag, DocTag::See(_)),
        "# Authors" => matches!(tag, DocTag::Author { .. }),
        _ => false,
    }
}

fn rust_member_name(name: &str) -> String {
    let mut result = String::new();
    for (index, ch) in name.chars().enumerate() {
        if ch.is_ascii_uppercase() && index != 0 {
            result.push('_');
        }
        result.push(ch.to_ascii_lowercase());
    }
    result
}

fn rewrite_doc_links(text: &str, program: &Program) -> String {
    let mut result = text.to_owned();
    for item in &program.items {
        let (orust_name, rust_name) = match &item.node {
            Item::Class(value) => (
                &value.name,
                value.rust_name.as_deref().unwrap_or(&value.name),
            ),
            Item::Function(value) => (
                &value.name,
                value.rust_name.as_deref().unwrap_or(&value.name),
            ),
            Item::Interface(value) => (
                &value.name,
                value.rust_name.as_deref().unwrap_or(&value.name),
            ),
            Item::Enum(value) => (
                &value.name,
                value.rust_name.as_deref().unwrap_or(&value.name),
            ),
            Item::Error(value) => (
                &value.name,
                value.rust_name.as_deref().unwrap_or(&value.name),
            ),
            Item::TypeAlias(value) => (
                &value.name,
                value.rust_name.as_deref().unwrap_or(&value.name),
            ),
            Item::Newtype(value) => (
                &value.name,
                value.rust_name.as_deref().unwrap_or(&value.name),
            ),
            Item::Extension(_) => continue,
        };
        result = result.replace(&format!("[{orust_name}]"), &format!("[`{rust_name}`]"));
        result = result.replace(
            &format!("{{@link {orust_name}}}"),
            &format!("[`{rust_name}`]"),
        );
        let prefix = format!("[{orust_name}.");
        if let Some(start) = result.find(&prefix) {
            if let Some(end) = result[start..].find(']') {
                let member_start = start + prefix.len();
                let member_end = start + end;
                let member = &result[member_start..member_end];
                result.replace_range(
                    start..=member_end,
                    &format!("[`{rust_name}::{}`]", rust_member_name(member)),
                );
            }
        }
    }
    for item in &program.items {
        let Item::Class(class) = &item.node else {
            continue;
        };
        let class_name = class.rust_name.as_deref().unwrap_or(&class.name);
        for method in &class.methods {
            let rust_method = method.rust_name.as_deref().unwrap_or(method.name.as_str());
            result = result.replace(
                &format!("[{}]", method.name),
                &format!("[`{class_name}::{rust_method}`]"),
            );
            result = result.replace(
                &format!("{{@link {}}}", method.name),
                &format!("[`{class_name}::{rust_method}`]"),
            );
        }
    }
    result
}

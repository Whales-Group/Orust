// Tree-sitter grammar for ORust. The compiler remains the source of truth.
const commaSep = rule => optional(seq(rule, repeat(seq(",", rule)), optional(",")));
const modifiers = $ => repeat(choice($.annotation, "pub", "export", "private", "internal", "static", "final", "factory", "async", "copy", "lend", "mut", "shared"));
const binary = ($, operators, precedence, right = false) =>
  (right ? prec.right : prec.left)(precedence, seq(
    field("left", $._expression), field("operator", operators.length === 1 ? operators[0] : choice(...operators)), field("right", $._expression)
  ));

module.exports = grammar({
  name: "orust",
  word: $ => $.identifier,
  extras: $ => [/\s/, $.comment],
  conflicts: $ => [
    [$.pattern, $._expression],
    [$.switch_statement, $.parenthesized_expression],
    [$.while_statement, $.parenthesized_expression],
    [$.if_statement, $.parenthesized_expression],
    [$.record_type, $.parenthesized_expression],
    [$.type, $._expression],
  ],
  rules: {
    source_file: $ => repeat($._declaration),
    _declaration: $ => choice(
      $.class_declaration, $.interface_declaration, $.enum_declaration, $.error_declaration,
      $.function_declaration, $.type_declaration, $.import_declaration,
      $.rust_block, $.rust_import, $.extension_declaration, $.test_declaration
    ),
    annotation: $ => prec.right(seq("@", field("name", $.identifier), optional($.arguments))),
    class_declaration: $ => seq(modifiers($), "class", field("name", $.identifier),
      optional($.type_parameters), optional(seq("extends", $.type)),
      optional(seq("implements", commaSep($.type))), $.class_body),
    interface_declaration: $ => seq(modifiers($), "interface", field("name", $.identifier),
      optional($.type_parameters), optional(seq("extends", commaSep($.type))), $.class_body),
    extension_declaration: $ => seq("extension", optional($.identifier), "on", $.type, $.class_body),
    class_body: $ => seq("{", repeat(choice(
      $.function_declaration, $.constructor_declaration, $.variable_declaration, $.rust_block
    )), "}"),
    enum_declaration: $ => seq(modifiers($), "enum", field("name", $.identifier),
      optional($.type_parameters), "{", commaSep($.enum_variant), optional(";"), "}"),
    error_declaration: $ => seq(modifiers($), "error", field("name", $.identifier), "{",
      repeat(choice($.error_variant, $.error_field)), "}"),
    error_variant: $ => seq($.identifier, $.parameter_list, "=>", $.string_literal, optional(choice(",", ";"))),
    error_field: $ => seq($.type, $.identifier, optional(";")),
    test_declaration: $ => seq("test", $.string_literal, $.block),
    enum_variant: $ => seq(field("name", $.identifier), optional($.parameter_list)),
    type_declaration: $ => seq(modifiers($), choice("typedef", "type"), field("name", $.identifier),
      optional($.type_parameters), choice(seq("=", $.type), seq("(", $.type, ")")), ";"),
    import_declaration: $ => seq(choice("import", "export"), $.string_literal,
      optional(seq("as", $.identifier)), optional(seq(choice("show", "hide"), commaSep($.identifier))), ";"),
    rust_import: $ => seq("rust", "use", repeat1(choice($.identifier, "::", "*", "{", "}", ",")), ";"),
    function_declaration: $ => seq(modifiers($), field("return_type", $.type),
      field("name", $.identifier), optional($.type_parameters), $.parameter_list,
      optional("async"), optional(seq("throws", commaSep($.type))), choice($.block, ";")),
    constructor_declaration: $ => seq(modifiers($), field("name", $.identifier), optional(seq(".", $.identifier)), $.parameter_list, choice($.block, ";")),
    type_parameters: $ => seq("<", commaSep($.identifier), ">"),
    type: $ => seq(choice("void", "int", "double", "bool", "String", "Future", $.identifier,
      $.record_type), optional($.type_arguments), optional("?")),
    record_type: $ => seq("(", choice(seq("{", commaSep($.record_field), "}"), commaSep($.type)), ")"),
    record_field: $ => seq($.type, $.identifier),
    type_arguments: $ => seq("<", commaSep($.type), ">"),
    parameter_list: $ => seq("(", commaSep($.parameter), ")"),
    parameter: $ => seq(repeat(choice("lend", "copy", "mut")), choice(
      seq($.type, $.identifier), seq("this", ".", $.identifier)
    ), optional(seq("=", $._expression))),
    block: $ => seq("{", repeat($._statement), "}"),
    _statement: $ => choice($.variable_declaration, $.return_statement, $.if_statement,
      $.while_statement, $.for_statement, $.switch_statement, $.try_statement,
      $.rust_block, $.rust_statement, $.expression_statement, $.block,
      seq(choice("break", "continue"), ";")),
    variable_declaration: $ => seq(modifiers($), choice("var", $.type),
      field("name", $.identifier), optional(seq("=", $._expression)), ";"),
    return_statement: $ => seq(choice("return", "throw"), optional($._expression), ";"),
    if_statement: $ => prec.right(seq("if", optional("("), $._expression, optional(seq("case", $.pattern)), optional(")"),
      $.block, optional(seq("else", choice($.block, $.if_statement))))),
    while_statement: $ => seq("while", optional("("), $._expression, optional(seq("case", $.pattern)), optional(")"), $.block),
    for_statement: $ => seq("for", optional("("), choice(
      seq(optional(choice("var", $.type)), $.identifier, "in", $._expression),
      seq(optional(choice($.variable_declaration, seq($._expression, ";"), ";")),
        optional($._expression), ";", optional($._expression))
    ), optional(")"), $.block),
    switch_statement: $ => seq("switch", optional("("), $._expression, optional(")"),
      "{", repeat($.switch_case), "}"),
    switch_case: $ => seq(choice(seq("case", choice($._expression, $.pattern)), "default"), ":", repeat($._statement)),
    pattern: $ => seq(optional(choice("var", "final", "lend")), $.identifier, optional("?")),
    try_statement: $ => seq("try", $.block, repeat1(seq("catch", optional(seq("(", $.identifier, ")")), $.block))),
    expression_statement: $ => seq($._expression, ";"),
    _expression: $ => choice($.identifier, $.number_literal, $.string_literal,
      "true", "false", "null", "this", $.parenthesized_expression, $.list_expression,
      $.call_expression, $.member_expression, $.index_expression, $.new_expression,
      $.unary_expression, $.binary_expression, $.assignment_expression, $.closure_expression),
    parenthesized_expression: $ => seq("(", commaSep(choice($._expression, $.named_expression)), ")"),
    named_expression: $ => seq(field("name", $.identifier), ":", $._expression),
    list_expression: $ => seq("[", commaSep($._expression), "]"),
    arguments: $ => seq("(", commaSep(choice($._expression, $.named_expression)), ")"),
    call_expression: $ => prec(12, seq(field("function", $._expression), $.arguments)),
    member_expression: $ => prec.left(12, seq(field("object", $._expression), choice(".", "?.", "::"), field("property", $.identifier))),
    index_expression: $ => prec(12, seq($._expression, "[", $._expression, "]")),
    new_expression: $ => prec(11, seq("new", $.type, optional(seq(".", $.identifier)), $.arguments)),
    closure_expression: $ => prec.right(seq("|", commaSep($.identifier), "|", choice($._expression, $.block))),
    unary_expression: $ => prec(10, seq(choice("!", "-", "+", "await", "spawn", "lend", "copy", "mut"), $._expression)),
    binary_expression: $ => choice(
      binary($, ["..", "..="], 1), binary($, ["??"], 2, true), binary($, ["||"], 2), binary($, ["&&"], 3),
      binary($, ["==", "!="], 4), binary($, ["<", ">", "<=", ">="], 5),
      binary($, ["+", "-"], 6), binary($, ["*", "/", "%"], 7)
    ),
    assignment_expression: $ => binary($, ["=", "+=", "-=", "*=", "/="], 0, true),
    rust_block: $ => seq("rust", $.rust_braced),
    rust_statement: $ => seq("rust", $.rust_statement_text, ";"),
    rust_statement_text: $ => token(prec(-1, /[^\s;{}][^;{}]*/)),
    rust_braced: $ => seq("{", repeat(choice($.rust_braced, $.string_literal, $.rust_text)), "}"),
    rust_text: $ => token(prec(-1, /[^{}"]+/)),
    comment: $ => token(choice(seq("//", /[^\n]*/), seq("/*", /[^*]*\*+([^/*][^*]*\*+)*/, "/"))),
    string_literal: $ => token(choice(
      seq('"', repeat(choice(/[^"\\]/, /\\./)), '"'),
      seq("'", repeat(choice(/[^'\\]/, /\\./)), "'")
    )),
    number_literal: $ => token(choice(
      /0[xX][0-9a-fA-F_]+[a-zA-Z0-9_]*/,
      /0[bB][01_]+[a-zA-Z0-9_]*/, /0[oO][0-7_]+[a-zA-Z0-9_]*/,
      /[0-9][0-9_]*(\.[0-9][0-9_]*)?([a-zA-Z][a-zA-Z0-9_]*)?/
    )),
    identifier: $ => /[a-zA-Z_][a-zA-Z0-9_]*/,
  }
});

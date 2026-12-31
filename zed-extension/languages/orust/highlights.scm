(comment) @comment
(string_literal) @string
(number_literal) @number
(identifier) @variable
(type (identifier) @type)
(class_declaration name: (identifier) @type)
(interface_declaration name: (identifier) @type)
(enum_declaration name: (identifier) @type)
(type_declaration name: (identifier) @type)
(function_declaration name: (identifier) @function)
(constructor_declaration name: (identifier) @constructor)
(parameter (identifier) @variable.parameter)
(variable_declaration name: (identifier) @variable)
(member_expression property: (identifier) @property)
(annotation name: (identifier) @attribute)
["void" "int" "double" "bool" "String" "Future"] @type.builtin
["true" "false"] @boolean
["class" "interface" "enum" "error" "extension" "on" "extends" "implements"
 "typedef" "type" "import" "export" "as" "show" "hide" "rust" "use"
 "pub" "private" "internal" "static" "final" "factory" "async" "await"
 "spawn" "copy" "lend" "mut" "shared" "var" "new" "this" "null"
 "return" "throw" "throws" "if" "else" "while" "for" "in" "switch"
 "case" "default" "try" "catch" "break" "continue"] @keyword
["{" "}" "(" ")" "[" "]"] @punctuation.bracket
["," ";" ":" "."] @punctuation.delimiter
["=" "+" "-" "*" "/" "%" "==" "!=" "<" ">" "<=" ">=" "&&" "||"
 "!" "?" "??" "?." "::" "+=" "-=" "*=" "/="] @operator
(error_declaration name: (identifier) @type)
(error_variant (identifier) @variant)
(test_declaration "test" @keyword)
(closure_expression (identifier) @variable.parameter)

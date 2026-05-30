from src import markdown_parser as mdp

import pytest


@pytest.mark.parametrize(
    [
        "parser_type",
        "lines",
        "expected_view",
    ],
    [
        (
            mdp._HeaderParser,
            [
                "# Head 1",
                "## Head 1.1",
                "### Head 1.1.1",
                "## Head 1.2",
                "# Head 2",
                "### Head 2.1.1",
                "## Head 2.2",
            ],
            """\
|- Head 1
|-|- Head 1.1
|-|-|- Head 1.1.1
|-|- Head 1.2
|- Head 2
|-|-|- Head 2.1.1
|-|- Head 2.2""",
        ),
        (
            mdp._CodeblockParser,
            [
                "```python",
                "a = f(x)",
                "b = g(y)",
                "```",
            ],
            "<Codeblock(language=python, num_lines=2)>",
        ),
    ],
)
def test_parsers(parser_type: type[mdp._IParser], lines: str, expected_view: str):
    parser = parser_type()
    root = mdp.MarkdownContent()
    node = root
    handled = []
    for line in lines:
        h, node = parser.parse(line, node)
        handled.append(h)

    assert all(handled)
    assert root.display().strip() == expected_view


def test_table_parser():
    lines = [
        "| Col-1 | Col-2 | Col-3 |",
        "|-------|-------|-------|",
        "| v-1.1 | v-1.2 | v-1.3 |",
        "| v-2.1 | v-2.2 | v-2.3 |",
        "",
    ]
    values_map = {
        "Col-1": ["v-1.1", "v-2.1"],
        "Col-2": ["v-1.2", "v-2.2"],
        "Col-3": ["v-1.3", "v-2.3"],
    }

    parser = mdp._TableParser()
    root = mdp.MarkdownContent()
    node = root
    handled = []

    for line in lines:
        h, node = parser.parse(line, node)
        handled.append(h)

    table = root.contents[0]
    if not isinstance(table, mdp.MarkdownTable):
        raise RuntimeError

    assert all(handled[:-1]) and not handled[-1]
    assert len(root.contents) == 1
    assert table.header == ["Col-1", "Col-2", "Col-3"]
    for key, values in values_map.items():
        for idx, value in enumerate(values):
            retrieved = table.cell(key, idx)
            assert retrieved.strip() == value


def test_markdown_parser():
    test = """\
# Head 1
Lorem ipsum

## Head 1.1
Hello, world

```python
# comment should not become header
def foo():
    print("bar")
```

### Head 1.1.1 has a table
| Col-1 | Col-2 | Col-3 |
|-------|-------|-------|
| v-1.1 | v-1.2 | v-1.3 |
| v-2.1 | v-2.2 | v-2.3 |

### Head 1.1.2
This is a sibling of the current node.

## Head 2.2
Another heading

# Head 2
Hello, world, again!

# Final head
Bye.
"""
    expected_display = """\
|- Head 1
   Lorem ipsum
   
|-|- Head 1.1
     Hello, world
     
     <Codeblock(language=python, num_lines=3)>
     
|-|-|- Head 1.1.1 has a table
       <MarkdownTable(header=Col-1,Col-2,Col-3, num_rows=2)>
       
|-|-|- Head 1.1.2
       This is a sibling of the current node.
       
|-|- Head 2.2
     Another heading
     
|- Head 2
   Hello, world, again!
   
|- Final head
   Bye.
"""

    parser = mdp.MarkdownParser(test)
    root = parser.parse()
    assert root.display() == expected_display

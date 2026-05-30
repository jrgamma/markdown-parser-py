from __future__ import annotations

import abc
from typing import TypeAlias

import dataclasses
import re

__all__ = [
    "MarkdownParser",
    "MarkdownTable",
    "Codeblock",
    "MarkdownContent",
]

_ContentType: TypeAlias = "str | Codeblock | MarkdownTable"


@dataclasses.dataclass
class MarkdownTable:
    header: list[str] = dataclasses.field(default_factory=list)
    rows: list[list[str]] = dataclasses.field(default_factory=list)

    def __str__(self) -> str:
        return f"{self.__class__.__name__}(header={','.join(self.header)}, num_rows={len(self.rows)})"

    def __repr__(self) -> str:
        return str(self)

    def cell(self, key: str, row: int) -> str:
        """Gets the cell of the table.

        Args
        ----
            key (str): the header of the column
            row (int): the 0-indexed row of the table

        Returns
        -------
            the value in the corresponding cell
        """
        return self.rows[row][self.header.index(key)]


@dataclasses.dataclass
class Codeblock:
    language: str
    contents: list[str] = dataclasses.field(default_factory=list)
    indent: int = 0

    def append_content(self, text: str):
        self.contents.append(text[self.indent :])

    def __str__(self) -> str:
        return f"{self.__class__.__name__}(language={self.language}, num_lines={len(self.contents)})"

    def __repr__(self) -> str:
        return str(self)

    def to_string(self):
        return [f"```{self.language}"] + self.contents + ["```"]


@dataclasses.dataclass
class MarkdownContent:
    level: int = 0
    header: str = ""
    contents: list[_ContentType] = dataclasses.field(default_factory=list)
    parent: MarkdownContent | None = None
    children: list[MarkdownContent] = dataclasses.field(default_factory=list)

    def add_child(self, child: MarkdownContent) -> None:
        child.parent = self
        self.children.append(child)

    def add_content_line(self, text: str) -> None:
        self.contents.append(text.strip())

    def get_parent(self, level: int) -> MarkdownContent | None:
        if self.level <= level:
            return self
        if self.parent is not None:
            return self.parent.get_parent(level)

    def display(self, *, levels: int | None = None, header_only: bool = False, max_contents: int | None = 10) -> str:
        """User-friendly display of the node.

        Args
        ----
            levels (int): (optional) the maximum heading levels to show. When None, all levels are shown
            header_only (bool): (optional) whether to display header only. When True, the contents will also be shown
            max_contents (int): (optional) the maximum number of content lines to display

        Returns
        -------
            the string representation for display
        """
        if levels is not None and levels < self.level:
            return ""
        out = ""
        if self.header:
            out += f'{"|-" * self.level} {self.header}\n'
        if not header_only:
            indent = " " * (2 * self.level + 1)
            for content in self.contents[slice(max_contents)]:
                if isinstance(content, str):
                    content_str = content
                else:
                    content_str = f"<{content!s}>"
                out += indent + content_str + "\n"
            if max_contents and (len(self.contents) > max_contents):
                out += indent + "...\n"
        for child in self.children:
            out += child.display(levels=levels, header_only=header_only, max_contents=max_contents)
        return out

    def __str__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"level={self.level}"
            f", header={self.header}"
            f", num_contents={len(self.contents)}"
            f", parent={hex(id(self.parent)) if self.parent else None}"
            f", num_children={len(self.children)}"
            ")"
        )

    def __repr__(self) -> str:
        return str(self)


class _IParser:
    """Interface for a parser object.

    Each parser should only be responsible to parse a type of content.
    """

    @abc.abstractmethod
    def parse(self, line: str, node: MarkdownContent) -> tuple[bool, MarkdownContent]:
        """Parses a line of data given the current node.

        Args
        ----
            line (str): the line to parse
            node (MarkdownContent): the current node of the parsing

        Returns
        -------
            flag (bool): indicates whether the line is handled - True if handled, False otherwise
            next_node (MarkdownContent): the next node of the parsing
        """
        raise NotImplementedError("Subclass to implement.")


class _HeaderParser(_IParser):

    _re_header = re.compile(r"(#+)\s+(.*)")

    def __init__(self) -> None:
        super().__init__()
        self._current_level = 0

    def _match_header(self, line: str) -> tuple[int, str] | None:
        if m := self._re_header.match(line):
            h, text = m.groups()
            level = len(h)
            return level, text

    def parse(self, line: str, node: MarkdownContent) -> tuple[bool, MarkdownContent]:
        handled = False
        if header_match := self._match_header(line):
            new_level, text = header_match
            new_node = MarkdownContent(level=new_level, header=text)
            if new_level > self._current_level:
                node.add_child(new_node)
            else:
                parent_node = node.get_parent(new_level - 1)
                if parent_node is None:
                    raise RuntimeError(f"Cannot find level<{new_level - 1}> parent for {node!s}\nWhen parsing line ({line})")
                parent_node.add_child(new_node)
            node = new_node
            self._current_level = new_level
            handled = True
        return handled, node


class _CodeblockParser(_IParser):

    def __init__(self) -> None:
        super().__init__()
        self._ctx: Codeblock | None = None
        self._id = "```"

    def parse(self, line: str, node: MarkdownContent) -> tuple[bool, MarkdownContent]:
        handled = False
        if line.strip().startswith(self._id):
            if self._ctx is None:
                language = line.strip(self._id).strip()
                indent = line.index("`")
                self._ctx = Codeblock(language, indent=indent)
            else:  # codeblock has ended so add to the node
                node.contents.append(self._ctx)
                self._ctx = None
            handled = True
        elif self._ctx is not None:
            self._ctx.append_content(line)
            handled = True
        return handled, node


class _TableParser(_IParser):

    def __init__(self) -> None:
        super().__init__()
        self._ctx: MarkdownTable | None = None

    def parse(self, line: str, node: MarkdownContent) -> tuple[bool, MarkdownContent]:
        handled = False
        if line.strip().startswith("|") and line.endswith("|"):
            contents = [x.strip() for x in line.split("|")[1:-1]]
            if self._ctx is None:
                table = MarkdownTable(header=contents)
                self._ctx = table
            elif not all(x == "-" for x in "".join(contents)):
                self._ctx.rows.append(contents)
            handled = True
        elif self._ctx is not None:  # table has finished
            node.contents.append(self._ctx)
            self._ctx = None
        return handled, node


class MarkdownParser:

    def __init__(self, text: str) -> None:
        """Markdown Parser.

        Args
        ----
            text (str): the raw Markdown text to be parsed
        """
        self._text = text
        self._parsers: list[_IParser] = [
            _CodeblockParser(),
            _HeaderParser(),
            _TableParser(),
        ]
        """Chain of responsibility of parsers."""

    def parse(self) -> MarkdownContent:
        """Performs the parsing.

        Returns
        -------
            the root node of the Markdown text
        """
        root = MarkdownContent()
        current_node = root
        for line in self._text.splitlines():
            for subparser in self._parsers:
                handled, current_node = subparser.parse(line, current_node)
                if handled:
                    break
            else:
                current_node.add_content_line(line)
        return root

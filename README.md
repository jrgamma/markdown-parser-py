# ⚡ Python Markdown Parser in ~250 Lines
A single-file Markdown parser in Python that supports the following:
- ✅ Using headings as document tree
- ✅ Tables
- ✅ Code block

Architecturally:
- ✅ Type hints
- ✅ Well documented
- ✅ Clean code
- ✅ Easily extensible
- ✅ User-friendly displays
- ✅ Unit tests


## 🚀 How to use it
No installation required. Simply copy the file `src/markdown_parser.py` and use it in your project.
Works with any Python 3 version, but type hint follows `Python >= 3.10` style.

## 📝 Example Usage
```python
from src.markdown_parser import *

text = ...  # raw Markdown text here

# instantiate parser
parser = MarkdownParser(test)
# performs parsing
root = parser.parse()
```

### 🔍 What is the output?
The output is a `MarkdownContent` object which has a very user-friendly and intuitive `display` function to peek the contents.

For example, given the following raw text:
````markdown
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
| ----- | ----- | ----- |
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
````

The display of the root node is:
```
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
```
As shown, each sub-heading has corresponding indent to view the tree structure of the document.  Besides, for special items such as table or code block, it displays a summary of the object instead.

The contents of each node can be retrieved with the `contents` attribute, and the parse tree can be traversed by assessing its children nodes.


### 🛠️ Extending the parser
Currently the parser supports only
- headings
- code blocks
- tables

But the design follows the [Chain of Responsibility](https://refactoring.guru/design-patterns/chain-of-responsibility) design pattern which allows for more custom items to be specially handled.  Simply subclass `_IParser` and instantiate within the main `MarkdownParser`'s constructor.

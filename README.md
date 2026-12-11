# writer-md

Shared parsing for [iA Writer](https://ia.net/writer)'s Markdown flavor, factored out of `loom` and `glamtool`.

Covers the pieces of the format that are specific to iA Writer rather than plain CommonMark:

- **Front matter** — `split_front_matter()` splits a leading `---` YAML block from the body. Optional by default; pass `required=True` for callers that treat it as mandatory.
- **Content blocks** — `expand_content_blocks()` expands bare file references (`photo.jpg`, `/notes.md`, `data.csv`) into images, recursively-included and variable-substituted text, CSV tables, or fenced code blocks, per [iA Writer's content block spec](https://ia.net/writer/support/general/markdown-content-block).
- **Annotations** — `strip_annotations()` removes a trailing iA Writer Annotations block (the `---` / hash-line / `...` footer iA Writer appends when a document has inline annotations).
- **Variables** — `substitute_variables()` replaces `[%key]` placeholders with metadata values.
- **Markdown engine** — `create_renderer()` / `render()` wrap a `markdown-it-py` instance configured for this flavor (CommonMark + tables + strikethrough). Lines beginning with `//` are omitted as comments; slashes inside code blocks or inline text are preserved.

This package only parses. It has no opinion on what happens to the result — static site generation, CMS publishing, etc. are left to the consuming tool.

## Development

```bash
uv sync
uv run pytest
```

To try the renderer on a Markdown file without updating a consuming application:

```bash
./render.sh /path/to/note.md
./render.sh /path/to/note.md > /tmp/note.html
```

The script uses this checkout via `uv` and writes HTML to standard output. You can
also invoke it by its full path from another directory; relative input paths are
resolved from your current directory.

"""writer_md: shared parsing for iA Writer's Markdown flavor.

Front matter, content blocks, annotations, and `[%variable]` substitution,
plus a canonical markdown-it configuration -- the pieces that don't change
between "render to a static site" and "publish to a CMS".
"""

from __future__ import annotations

from writer_md.annotations import strip_annotations
from writer_md.content_blocks import expand_content_blocks
from writer_md.errors import WriterMdError
from writer_md.frontmatter import split_front_matter
from writer_md.markdown import create_renderer, render
from writer_md.metadata import metadata_list, normalize_metadata
from writer_md.variables import substitute_variables

__all__ = [
    "WriterMdError",
    "create_renderer",
    "expand_content_blocks",
    "metadata_list",
    "normalize_metadata",
    "render",
    "split_front_matter",
    "strip_annotations",
    "substitute_variables",
]

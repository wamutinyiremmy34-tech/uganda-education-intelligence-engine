"""
Bulk JSON Knowledge Import Engine.

Imports already-generated Canonical Knowledge Object (CKO) JSON files
directly into the Knowledge Base — single files, multiple files, a folder
(CLI), or a ZIP archive — bypassing the document-extraction pipeline
(``app.pipeline``/``app.acquisition``) entirely, since these files are
already structured CKOs rather than raw documents needing extraction.

See ``README.md`` in this package for the full design.
"""

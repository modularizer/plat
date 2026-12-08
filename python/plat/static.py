"""Serve packaged browser files and single files from a PLAT server.

A controller declares one :class:`StaticFolder` per directory it ships, and PLAT serves every
request below that folder's route prefix from disk. A method that answers one file returns a
:class:`FileResponse`; a method that answers a document the caller builds returns an
:class:`HttpDocument`. Both are responses, not schemas, so neither appears in OpenAPI.

Resolution is deliberately small: a request either names a file inside the folder, names the
folder or one of its directories (which answers its index document), or names the stem of one
file, preferring the page document when a script shares that stem. Anything else is a miss, so
a page address that a folder does not declare cannot be served by accident.
"""

from __future__ import annotations

import mimetypes
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

INDEX_DOCUMENT = "index.html"
"""The document a folder answers for its own address and for a directory address."""

DOCUMENT_SUFFIXES = frozenset({".html", ".htm"})
"""The suffixes an address without one of its own stands for when a page shares its stem."""

MEDIA_TYPES: Mapping[str, str] = {
    ".css": "text/css; charset=utf-8",
    ".glb": "model/gltf-binary",
    ".gltf": "model/gltf+json",
    ".hdr": "image/vnd.radiance",
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json",
    ".mjs": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".wasm": "application/wasm",
    ".woff2": "font/woff2",
}
"""Content types the browser depends on, kept explicit where the platform table is vague."""


def media_type_of(path: Path) -> str:
    """Return the content type a browser needs for this file."""
    known = MEDIA_TYPES.get(path.suffix.lower())
    if known is not None:
        return known
    guessed, _encoding = mimetypes.guess_type(path.name)
    return guessed or "application/octet-stream"


@dataclass(frozen=True)
class HttpDocument:
    """Return a body a controller builds itself, with the media type a browser must read."""

    content: bytes | str
    media_type: str
    status_code: int = 200
    headers: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Redirect:
    """Answer a request by sending the browser to another address."""

    location: str
    status_code: int = 302
    headers: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Require an address and a redirect status."""
        if not self.location:
            raise ValueError("A redirect needs an address")
        if not 300 <= self.status_code <= 399:
            raise ValueError("A redirect status is 3xx")

    def document(self) -> HttpDocument:
        """Return the body and headers this redirect is served with."""
        return HttpDocument(
            b"",
            "text/plain; charset=utf-8",
            status_code=self.status_code,
            headers={**self.headers, "Location": self.location},
        )


@dataclass(frozen=True)
class FileResponse:
    """Return one file, or bytes with a download name, from a controller method."""

    path: Path | None = None
    data: bytes | None = None
    filename: str | None = None
    media_type: str | None = None
    status_code: int = 200
    headers: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Refuse a response that names neither the file nor the bytes it returns."""
        if (self.path is None) == (self.data is None):
            raise ValueError("A file response carries one path or one byte payload")

    @classmethod
    def from_path(cls, path: str | Path, *, media_type: str | None = None) -> FileResponse:
        """Return the file at this path, refusing a path that is not a readable file."""
        resolved = Path(path)
        if not resolved.is_file():
            raise ValueError(f"{resolved} is not a readable file")
        return cls(path=resolved, filename=resolved.name, media_type=media_type)

    @classmethod
    def from_bytes(
        cls, data: bytes, filename: str, *, media_type: str | None = None
    ) -> FileResponse:
        """Return these bytes under a download name and its own content type."""
        return cls(data=data, filename=filename, media_type=media_type)

    def content_type(self) -> str:
        """Return the declared content type, or the one this payload's name implies."""
        if self.media_type is not None:
            return self.media_type
        if self.path is not None:
            return media_type_of(self.path)
        return media_type_of(Path(self.filename or "download"))

    def payload(self) -> bytes:
        """Read the bytes this response serves."""
        if self.data is not None:
            return self.data
        assert self.path is not None
        return self.path.read_bytes()


@dataclass(frozen=True)
class ServedFile:
    """Name the file one request resolved to and the type to serve it with."""

    path: Path
    relative: str
    media_type: str


@dataclass(frozen=True)
class StaticFolder:
    """Serve one directory of packaged files below a PLAT route prefix.

    The attribute name is the prefix: ``root`` serves the directory at ``/`` and any other
    name serves it at ``/<name>``. ``pages`` adds addresses that answer the folder's index
    document, which is how a single-page application owns its own routes. ``transform``
    rewrites each HTML document before it is sent, so a development reload script or a
    page-specific security policy stays with the folder that owns the document.
    """

    directory: Path | str
    index: str = INDEX_DOCUMENT
    page_index: str | None = None
    prefix: str | None = None
    pages: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()
    max_age: int | None = None
    cache_control: str | None = None
    transform: Callable[[str, Path], HttpDocument] | None = None

    def __post_init__(self) -> None:
        """Require a directory that exists and bounds that a wrong declaration cannot exceed."""
        root = Path(self.directory)
        if not root.is_dir():
            raise ValueError(f"{root} is not a directory this server can serve")
        object.__setattr__(self, "directory", root.resolve())
        if self.max_age is not None and self.max_age < 0:
            raise ValueError("A static folder's maximum age cannot be negative")
        if self.prefix is not None and not self.prefix.startswith("/"):
            raise ValueError("A static folder's prefix is an absolute address")

    @property
    def root(self) -> Path:
        """Return the resolved directory this folder serves."""
        return Path(self.directory)

    def index_document(self) -> Path:
        """Return the index document, refusing a folder whose declaration names none."""
        document = self.root / self.index
        if not document.is_file():
            raise ValueError(f"{document} is not a file this server can serve")
        return document

    def resolve(self, relative: str) -> ServedFile | None:
        """Return the file this request names, or None when the folder holds none of them."""
        cleaned = relative.strip("/")
        segments = [segment for segment in cleaned.split("/") if segment]
        if any(segment in {".", ".."} for segment in segments):
            return None
        if not cleaned:
            document = self._inside(self.index)
            return None if document is None else self._served(document)
        candidate = self._inside(cleaned)
        if candidate is not None and candidate.is_dir():
            candidate = candidate / self.index
        if candidate is not None and candidate.is_file():
            return self._served(candidate)
        if cleaned and "." not in candidate_name(cleaned):
            stem_match = self._stem_match(cleaned)
            if stem_match is not None:
                return self._served(stem_match)
        return None

    def page(self) -> ServedFile | None:
        """Return the document a declared page address answers with."""
        document = self.root / (self.page_index or self.index)
        return self._served(document) if document.is_file() else None

    def _inside(self, relative: str) -> Path | None:
        """Resolve a relative request inside the folder, refusing an escape or a symlink out."""
        if any(fnmatch(relative, pattern) for pattern in self.exclude):
            return None
        candidate = (self.root / relative).resolve()
        if not candidate.is_relative_to(self.root):
            return None
        return candidate

    def _stem_match(self, relative: str) -> Path | None:
        """Return the file an extensionless path names: its page document, else its one file.

        An address like ``/library`` means the page beside the scripts that page loads, so a
        document wins over a neighbouring script of the same stem. Anything else that is not a
        single file stays unresolved instead of guessing.
        """
        parent = (self.root / relative).parent
        stem = Path(relative).name
        if not parent.is_dir():
            return None
        matches = [path for path in parent.iterdir() if path.is_file() and path.stem == stem]
        pages = [path for path in matches if path.suffix.lower() in DOCUMENT_SUFFIXES]
        if len(pages) == 1:
            return pages[0]
        return matches[0] if len(matches) == 1 else None

    def _served(self, path: Path) -> ServedFile | None:
        """Describe one resolved file, refusing it when it left the folder or is excluded."""
        resolved = path.resolve()
        if not resolved.is_relative_to(self.root):
            return None
        relative = resolved.relative_to(self.root).as_posix()
        if any(fnmatch(relative, pattern) for pattern in self.exclude):
            return None
        return ServedFile(path=resolved, relative=relative, media_type=media_type_of(resolved))


def candidate_name(relative: str) -> str:
    """Return the last path segment a request names, so suffix checks read clearly."""
    return Path(relative).name


def as_response(value: HttpDocument | FileResponse | Redirect) -> Any:
    """Build the framework response a document, file or redirect is sent as.

    A middleware that answers a request itself needs a real response object, and it must
    reach one through PLAT instead of importing the web framework its server runs on.
    """
    from fastapi.responses import Response

    if isinstance(value, Redirect):
        value = value.document()
    if isinstance(value, HttpDocument):
        return Response(
            status_code=value.status_code,
            content=value.content,
            media_type=value.media_type,
            headers=dict(value.headers),
        )
    return Response(
        status_code=value.status_code,
        content=value.payload(),
        media_type=value.content_type(),
        headers=dict(value.headers),
    )


if __name__ == "__main__":
    from pathlib import Path as ConsolePath
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as temporary:
        example_directory = ConsolePath(temporary)
        (example_directory / "index.html").write_text("<title>Example</title>", encoding="utf-8")
        (example_directory / "library.html").write_text("<title>Library</title>", encoding="utf-8")
        (example_directory / "viewer.js").write_text("export const name = 'viewer';\n", encoding="utf-8")
        (example_directory / "vendor").mkdir()
        (example_directory / "vendor" / "three.js").write_text("export {};\n", encoding="utf-8")
        example_folder = StaticFolder(example_directory)
        for example_request in ("", "viewer.js", "library", "vendor/three.js", "../secret"):
            example_resolved = example_folder.resolve(example_request)
            print(
                example_request or "/",
                "->",
                None if example_resolved is None else example_resolved.relative,
            )
        print("page:", example_folder.page().relative)
        print(
            "bytes:",
            FileResponse.from_bytes(b"id,name\n1,part\n", "parts.csv").content_type(),
        )

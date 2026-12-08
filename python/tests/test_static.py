"""Verify packaged files, page addresses and document answers from a PLAT server."""

from __future__ import annotations

import socket
import tempfile
import unittest
from pathlib import Path

import httpx
from pydantic import BaseModel

from plat import (
    Controller,
    FileResponse,
    GET,
    HttpDocument,
    Redirect,
    StaticFolder,
    create_server,
)
from plat.static import media_type_of


def _free_port() -> int:
    """Ask the operating system for one unused loopback port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as candidate:
        candidate.bind(("127.0.0.1", 0))
        return int(candidate.getsockname()[1])


class EitherRequest(BaseModel):
    """Name the address segment one declared route reads."""

    name: str


def _packaged_folder(directory: Path) -> Path:
    """Write a small packaged viewer into this directory and return it."""
    directory.joinpath("index.html").write_text("<title>Viewer</title>", encoding="utf-8")
    directory.joinpath("library.html").write_text("<title>Library</title>", encoding="utf-8")
    directory.joinpath("viewer.js").write_text("export const name = 'viewer';\n", encoding="utf-8")
    directory.joinpath("vendor").mkdir()
    directory.joinpath("vendor", "three.js").write_text("export {};\n", encoding="utf-8")
    directory.joinpath("private.map").write_text("{}", encoding="utf-8")
    return directory


class StaticFolderTest(unittest.TestCase):
    """Resolve requests the way a browser addresses a packaged bundle."""

    def setUp(self) -> None:
        """Build one packaged folder that every case reads."""
        self._temporary = tempfile.TemporaryDirectory()
        self.directory = _packaged_folder(Path(self._temporary.name))
        self.folder = StaticFolder(self.directory, exclude=("*.map",))

    def tearDown(self) -> None:
        """Remove the packaged folder."""
        self._temporary.cleanup()

    def test_a_file_is_served_with_its_own_content_type(self) -> None:
        """A request for a packaged script answers that script."""
        served = self.folder.resolve("viewer.js")
        assert served is not None
        self.assertEqual(served.relative, "viewer.js")
        self.assertEqual(served.media_type, "text/javascript; charset=utf-8")

    def test_the_folder_and_a_directory_answer_their_index_document(self) -> None:
        """The empty address and a directory address both answer index.html."""
        self.assertEqual(self.folder.page().relative, "index.html")
        served = self.folder.resolve("")
        assert served is not None
        self.assertEqual(served.relative, "index.html")

    def test_an_extensionless_address_answers_the_one_file_with_that_stem(self) -> None:
        """A page address without a suffix answers library.html."""
        served = self.folder.resolve("library")
        assert served is not None
        self.assertEqual(served.relative, "library.html")
        self.assertEqual(served.media_type, "text/html; charset=utf-8")

    def test_an_extensionless_address_prefers_the_page_beside_its_scripts(self) -> None:
        """A page and a script that share a stem still answer the page address."""
        self.directory.joinpath("library.js").write_text("export {};", encoding="utf-8")
        served = self.folder.resolve("library")
        assert served is not None
        self.assertEqual(served.relative, "library.html")
        self.assertEqual(self.folder.resolve("viewer").media_type, "text/javascript; charset=utf-8")

    def test_a_nested_file_is_served(self) -> None:
        """A vendored file below a subdirectory is served from that path."""
        served = self.folder.resolve("vendor/three.js")
        assert served is not None
        self.assertEqual(served.relative, "vendor/three.js")

    def test_an_unknown_address_is_not_served(self) -> None:
        """A name the folder does not hold resolves to nothing."""
        self.assertIsNone(self.folder.resolve("missing.js"))
        self.assertIsNone(self.folder.resolve("vendor/missing.js"))

    def test_an_escape_is_refused(self) -> None:
        """A traversal that leaves the folder resolves to nothing."""
        self.assertIsNone(self.folder.resolve("../outside.js"))
        self.assertIsNone(self.folder.resolve("vendor/../../outside.js"))

    def test_an_excluded_file_is_refused(self) -> None:
        """A pattern the declaration excludes is not published."""
        self.assertIsNone(self.folder.resolve("private.map"))

    def test_a_missing_directory_is_refused_when_declared(self) -> None:
        """A folder that does not exist fails at declaration time."""
        with self.assertRaises(ValueError):
            StaticFolder(self.directory / "absent")

    def test_a_negative_maximum_age_is_refused(self) -> None:
        """A cache lifetime below zero is a declaration error."""
        with self.assertRaises(ValueError):
            StaticFolder(self.directory, max_age=-1)

    def test_a_relative_prefix_is_refused(self) -> None:
        """A prefix that is not an absolute address is a declaration error."""
        with self.assertRaises(ValueError):
            StaticFolder(self.directory, prefix="assets")

    def test_a_page_document_is_served_for_page_addresses_only(self) -> None:
        """The address answers the index while page templates answer the page document."""
        folder = StaticFolder(self.directory, page_index="library.html")
        page = folder.page()
        assert page is not None
        self.assertEqual(page.relative, "library.html")
        served = folder.resolve("")
        assert served is not None
        self.assertEqual(served.relative, "index.html")

    def test_a_redirect_requires_its_own_address_and_a_3xx_status(self) -> None:
        """A redirect carries an address and a redirect status."""
        with self.assertRaises(ValueError):
            Redirect("")
        with self.assertRaises(ValueError):
            Redirect("/", status_code=200)
        self.assertEqual(Redirect("/home").document().headers["Location"], "/home")

    def test_platform_media_types_are_explicit(self) -> None:
        """The browser-facing types this server must not guess are declared."""
        self.assertEqual(media_type_of(Path("model.glb")), "model/gltf-binary")
        self.assertEqual(media_type_of(Path("viewer.css")), "text/css; charset=utf-8")
        self.assertEqual(media_type_of(Path("unknown.bin")), "application/octet-stream")


class StaticServingTest(unittest.TestCase):
    """Serve a packaged folder over HTTP and stop the server again."""

    def setUp(self) -> None:
        """Declare a folder that points at this case's packaged directory."""
        self._temporary = tempfile.TemporaryDirectory()
        directory = _packaged_folder(Path(self._temporary.name))
        self.directory = directory

        @Controller("served")
        class ServedViewer:
            """Serve the packaged folder at the root and one page address."""

            root = StaticFolder(
                directory,
                exclude=("*.map",),
                pages=("/{environment}/{part}",),
                transform=lambda text, _path: HttpDocument(
                    text.replace("</title>", " with reload</title>"),
                    "text/html; charset=utf-8",
                    headers={"X-Page": "viewer"},
                ),
            )
            chat_assets = StaticFolder(directory, prefix="/chat-assets", cache_control="no-cache")
            private = StaticFolder(directory, prefix="/private", exclude=("*.js",))

            @GET("/either/{name}")
            def either(self, request: EitherRequest) -> HttpDocument | Redirect:
                """Answer one declared address with a document or a redirect."""
                if request.name == "go":
                    return Redirect("/")
                return HttpDocument(request.name, "text/plain")

            @GET("/chat")
            def shortAddress(self) -> Redirect:
                """Send the short address to the workspace home page."""
                return Redirect("/")

            @GET("/frames/{run_identifier}")
            def frame(self) -> FileResponse:
                """Answer one declared address with the frame it names."""
                return FileResponse.from_bytes(b"frame-bytes", "frame.png", media_type="image/png")

            @GET()
            def partDocument(self) -> HttpDocument:
                """Answer a document a method builds with its own media type."""
                return HttpDocument("<title>Built</title>", "text/html; charset=utf-8")

            @GET()
            def modelFile(self) -> FileResponse:
                """Answer one payload with its own content type."""
                return FileResponse.from_bytes(
                    b"glTF-binary", "model.glb", media_type="model/gltf-binary"
                )

        self.server = create_server(
            {"openapi": True, "swagger": False, "redoc": False, "rpc": False},
            ServedViewer,
        )
        self.port = _free_port()
        self.server.serve_in_background(self.port)

    def tearDown(self) -> None:
        """Stop the server and remove the packaged folder."""
        self.server.stop()
        self._temporary.cleanup()

    def _get(self, path: str) -> httpx.Response:
        """Fetch one address from the running server."""
        return httpx.get(f"http://127.0.0.1:{self.port}{path}")

    def test_packaged_files_are_served(self) -> None:
        """A script and a vendored file come back with their content types."""
        script = self._get("/viewer.js")
        self.assertEqual(script.status_code, 200)
        self.assertIn("text/javascript", script.headers["content-type"])
        self.assertEqual(self._get("/vendor/three.js").status_code, 200)

    def test_the_index_and_an_extensionless_page_are_served(self) -> None:
        """The root address and a stem address both answer a document."""
        root = self._get("/")
        self.assertEqual(root.status_code, 200)
        self.assertIn("<title>Viewer", root.text)
        self.assertEqual(root.headers["x-page"], "viewer")
        library = self._get("/library")
        self.assertEqual(library.status_code, 200)
        self.assertIn("Library", library.text)

    def test_a_declared_page_address_answers_the_transformed_index(self) -> None:
        """A page template serves the index document after the folder's rewrite."""
        page = self._get("/studio/triangle")
        self.assertEqual(page.status_code, 200)
        self.assertIn("with reload", page.text)
        self.assertEqual(page.headers["x-page"], "viewer")

    def test_an_unknown_address_is_not_found(self) -> None:
        """A name the folder does not hold is a 404, not the index document."""
        self.assertEqual(self._get("/missing.js").status_code, 404)
        self.assertEqual(self._get("/private.map").status_code, 404)

    def test_a_document_response_keeps_its_media_type(self) -> None:
        """A method that returns a document serves HTML, not a JSON body."""
        document = self._get("/partDocument")
        self.assertEqual(document.status_code, 200)
        self.assertIn("text/html", document.headers["content-type"])
        self.assertIn("<title>Built</title>", document.text)

    def test_a_file_response_keeps_its_media_type(self) -> None:
        """A method that returns bytes serves them under the declared type."""
        model = self._get("/modelFile")
        self.assertEqual(model.status_code, 200)
        self.assertEqual(model.headers["content-type"], "model/gltf-binary")
        self.assertEqual(model.content, b"glTF-binary")

    def test_a_document_method_is_not_an_operation(self) -> None:
        """A document answer is a route, so it carries no tool schema."""
        self.assertNotIn("partDocument", self.server.tools)
        self.assertNotIn("modelFile", self.server.tools)

    def test_a_redirect_method_keeps_its_declared_address(self) -> None:
        """A method that declares a path is served there and answers with a redirect."""
        short = httpx.get(f"http://127.0.0.1:{self.port}/chat", follow_redirects=False)
        self.assertEqual(short.status_code, 302)
        self.assertEqual(short.headers["location"], "/")

    def test_a_declared_path_with_a_placeholder_is_served(self) -> None:
        """One placeholder below a declared path is part of the address, not a query."""
        frame = self._get("/frames/run-1")
        self.assertEqual(frame.status_code, 200)
        self.assertEqual(frame.headers["content-type"], "image/png")
        self.assertEqual(frame.content, b"frame-bytes")

    def test_a_folder_can_declare_its_own_prefix(self) -> None:
        """A folder named for the attribute still serves the prefix it declares."""
        asset = self._get("/chat-assets/viewer.js")
        self.assertEqual(asset.status_code, 200)
        self.assertIn("text/javascript", asset.headers["content-type"])
        self.assertEqual(asset.headers["cache-control"], "no-cache")
        self.assertEqual(
            self._get("/chat-assets/library.html").headers["cache-control"], "no-cache"
        )

    def test_a_folder_keeps_its_exclusions_under_a_prefix(self) -> None:
        """A file the prefix excludes is not published there."""
        self.assertEqual(self._get("/private/viewer.js").status_code, 404)
        self.assertEqual(self._get("/private/viewer.css").status_code, 404)

    def test_one_method_can_answer_a_document_or_a_redirect(self) -> None:
        """A union of response types stays a route and keeps each answer's own shape."""
        document = self._get("/either/plain")
        self.assertEqual(document.status_code, 200)
        self.assertEqual(document.text, "plain")
        redirect = httpx.get(
            f"http://127.0.0.1:{self.port}/either/go", follow_redirects=False
        )
        self.assertEqual(redirect.status_code, 302)
        self.assertEqual(redirect.headers["location"], "/")
        self.assertNotIn("either", self.server.tools)

    def test_a_page_template_can_answer_its_own_document(self) -> None:
        """A folder can serve one document at its address and another for its pages."""
        self.assertEqual(self._get("/studio/triangle").status_code, 200)
        self.assertEqual(self._get("/library").status_code, 200)


if __name__ == "__main__":
    unittest.main()

import mimetypes
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx


class ELNClient:
    """Connect using an URL and an existing ELN API token.

    The URL should exclude ``/api``.
    """

    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        timeout: float = 30.0,
    ) -> None:
        self._http = httpx.Client(
            base_url=base_url.rstrip("/") + "/",
            headers={"Authorization": f"Bearer {token}"},
            timeout=timeout,
        )

    def list_labbooks(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
        search: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return a list of labbooks, optionally filter by keyword"""
        params: dict[str, str | int] = {"limit": limit, "offset": offset}
        if search is not None:
            params["search"] = search
        response = self._http.get("api/labbooks/", params=params)
        response.raise_for_status()
        return response.json()

    def list_entries(self, labbook_id: str | UUID) -> list[dict[str, Any]]:
        """Return the elements in a labbook."""
        labbook_id = UUID(str(labbook_id))
        response = self._http.get(f"api/labbooks/{labbook_id}/elements/")
        response.raise_for_status()
        return response.json()

    def get_note(self, note_id: str | UUID) -> dict[str, Any]:
        """Read a note and its privileges."""
        response = self._http.get(f"api/notes/{UUID(str(note_id))}/")
        response.raise_for_status()
        return response.json()

    def search(
        self,
        query: str,
        *,
        types: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Search accessible labbooks and indexed entries."""
        selected = ["labbook", "note", "file", "picture"] if types is None else types
        if not selected or set(selected) - {"labbook", "note", "file", "picture"}:
            raise ValueError("types must contain labbook, note, file, or picture")
        response = self._http.get(
            "api/search/", params={"search": query, "model": ",".join(selected)}
        )
        response.raise_for_status()
        return response.json()

    def search_labbook(
        self, labbook_id: str | UUID, query: str
    ) -> list[dict[str, Any]]:
        """Search indexed notes, files, and pictures within one labbook."""
        response = self._http.get(
            f"api/labbooks/{UUID(str(labbook_id))}/search/",
            params={"search": query},
        )
        response.raise_for_status()
        return response.json()

    def add_note(
        self,
        labbook_id: str | UUID,
        subject: str,
        content: str,
        *,
        width: int = 10,
        height: int = 10,
    ) -> dict[str, Any]:
        """Append a note to a labbook"""
        response = self._http.post(
            "api/notes/",
            json={
                "labbook_pk": str(UUID(str(labbook_id))),
                "subject": subject,
                "content": content,
            },
        )
        response.raise_for_status()
        note = response.json()
        self._append_element(labbook_id, note["pk"], 30, width, height)
        return note

    def add_picture(
        self,
        labbook_id: str | UUID,
        path: str | Path,
        *,
        title: str | None = None,
        width: int = 10,
        height: int = 10,
    ) -> dict[str, Any]:
        """Upload a image to a labbook; title defaults to its filename."""
        picture = self._upload(
            "api/pictures/", "background_image", labbook_id, path, title=title
        )
        self._append_element(labbook_id, picture["pk"], 40, width, height)
        return picture

    def add_file(
        self,
        labbook_id: str | UUID,
        path: str | Path,
        *,
        title: str | None = None,
        description: str = "",
        width: int = 10,
        height: int = 10,
    ) -> dict[str, Any]:
        """Upload a file to a labbook; title defaults to its filename."""
        attachment = self._upload(
            "api/files/",
            "path",
            labbook_id,
            path,
            title=title,
            description=description,
        )
        self._append_element(labbook_id, attachment["pk"], 50, width, height)
        return attachment

    def _append_element(
        self,
        labbook_id: str | UUID,
        child_id: str,
        content_type: int,
        width: int,
        height: int,
    ) -> None:
        response = self._http.post(
            f"api/labbooks/{UUID(str(labbook_id))}/elements/bottom",
            json={
                "child_object_id": child_id,
                "child_object_content_type": content_type,
                "width": width,
                "height": height,
            },
        )
        response.raise_for_status()

    def _upload(
        self,
        endpoint: str,
        field: str,
        labbook_id: str | UUID,
        path: str | Path,
        *,
        title: str | None,
        description: str | None = None,
    ) -> dict[str, Any]:
        labbook_pk = str(UUID(str(labbook_id)))
        path = Path(path)
        data = {
            "labbook_pk": labbook_pk,
            "title": path.name if title is None else title,
        }
        if description is not None:
            data.update(name=path.name, description=description)
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        with path.open("rb") as stream:
            response = self._http.post(
                endpoint,
                data=data,
                files={field: (path.name, stream, content_type)},
            )
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        """Close pooled HTTP connections."""
        self._http.close()

    def __enter__(self) -> "ELNClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

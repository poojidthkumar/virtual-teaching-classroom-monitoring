"""Library: documents of the Reading Room website for every signed-in user."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.deps import AUTH_RESPONSES, get_current_user
from app.services import library

router = APIRouter(prefix="/api/library", tags=["library"], dependencies=[Depends(get_current_user)], responses=AUTH_RESPONSES)


class LibraryDocument(BaseModel):
    title: str
    category: str
    pages: int
    url: str


class LibraryOut(BaseModel):
    site: str
    live: bool          # False: the website could not be read, this is the stored list
    documents: list[LibraryDocument]


def get_documents():
    """The function that reads the list (tests replace it with a fake)."""
    return library.documents


@router.get("", response_model=LibraryOut)
def list_documents(read=Depends(get_documents)):
    documents, live = read()
    return LibraryOut(site=library.LIBRARY_URL, live=live, documents=documents)

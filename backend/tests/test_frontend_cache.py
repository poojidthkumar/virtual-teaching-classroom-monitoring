"""After an update the browser must not mix old and new page files."""


def test_page_files_are_checked_each_time(client):
    path = "/ui/student/student-lesson-view/teacher3d.js"
    first = client.get(path)
    assert first.status_code == 200 and first.headers["Cache-Control"] == "no-cache"
    again = client.get(path, headers={"If-None-Match": first.headers["ETag"]})
    assert again.status_code == 304 and again.headers["Cache-Control"] == "no-cache"
    assert client.get("/").headers["Cache-Control"] == "no-cache"


def test_answers_of_the_api_are_never_stored(client):
    assert client.get("/api/public/intro/student").headers["Cache-Control"] == "no-store"


def test_fonts_are_kept_so_the_text_does_not_change_while_a_page_opens(client):
    font = client.get("/ui/design/fonts/PT_Serif-Web-Regular.woff2")
    assert font.status_code == 200 and font.headers["Cache-Control"] == "max-age=604800"
    assert client.get("/ui/design/fonts/missing.woff2").headers["Cache-Control"] == "no-cache"

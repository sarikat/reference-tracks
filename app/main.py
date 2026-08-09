from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import db, metadata

BASE = Path(__file__).resolve().parent


def parse_timecode(text: str) -> int:
    """Parse '1:32' or 'seconds' into an integer number of seconds."""
    text = text.strip()
    if ":" in text:
        minutes, seconds = text.split(":", 1)
        return int(minutes) * 60 + int(seconds)
    return int(text)


def create_app(db_path="reftracks.db"):
    app = FastAPI()
    app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
    templates = Jinja2Templates(directory=BASE / "templates")
    conn = db.connect(db_path)
    db.init_schema(conn)
    app.state.conn = conn

    @app.get("/")
    def home(request: Request):
        projects = db.list_projects(app.state.conn)
        return templates.TemplateResponse(
            "projects.html", {"request": request, "projects": projects}
        )

    @app.post("/projects")
    def create_project(title: str = Form(...), notes: str = Form("")):
        db.create_project(app.state.conn, title=title, notes=notes or None)
        return RedirectResponse("/", status_code=303)

    @app.get("/projects/{pid}")
    def project_detail(request: Request, pid: int):
        conn = app.state.conn
        project = db.get_project(conn, pid)
        refs = []
        for r in db.references_for_project(conn, pid):
            refs.append(
                {
                    "ref": r,
                    "tags": db.tags_for_link(conn, r["id"], pid),
                    "timestamps": db.timestamps_for_reference(conn, r["id"]),
                    "embed": metadata.embed_url(r["source"], r["url"]),
                }
            )
        return templates.TemplateResponse(
            "project_detail.html",
            {"request": request, "project": project, "refs": refs},
        )

    @app.get("/add")
    def add_form(request: Request, url: str = ""):
        meta = None
        if url:
            try:
                meta = metadata.fetch_metadata(url)
            except Exception:
                meta = {
                    "source": "",
                    "url": url,
                    "title": "",
                    "artist": "",
                    "thumbnail": "",
                }
        projects = db.list_projects(app.state.conn)
        return templates.TemplateResponse(
            "add_reference.html",
            {"request": request, "meta": meta, "url": url, "projects": projects},
        )

    @app.post("/references")
    def create_reference_route(
        title: str = Form(...),
        artist: str = Form(""),
        source: str = Form(...),
        url: str = Form(...),
        notes: str = Form(""),
        project_ids: list[int] = Form(default=[]),
        tags: str = Form(""),
    ):
        conn = app.state.conn
        rid = db.create_reference(
            conn,
            title=title,
            artist=artist,
            source=source,
            url=url,
            notes=notes or None,
        )
        tag_list = [t.strip() for t in tags.split(",") if t.strip()]
        for pid in project_ids:
            db.link_reference(conn, rid, pid, tags=tag_list)
        target = f"/projects/{project_ids[0]}" if project_ids else "/"
        return RedirectResponse(target, status_code=303)

    @app.get("/references/{rid}/edit")
    def edit_form(request: Request, rid: int, project_id: int = 0):
        conn = app.state.conn
        ref = db.get_reference(conn, rid)
        tags = db.tags_for_link(conn, rid, project_id) if project_id else []
        return templates.TemplateResponse(
            "edit_reference.html",
            {
                "request": request,
                "ref": ref,
                "project_id": project_id,
                "tags": ", ".join(tags),
                "timestamps": db.timestamps_for_reference(conn, rid),
            },
        )

    @app.post("/references/{rid}/edit")
    def update_reference_route(
        rid: int,
        title: str = Form(...),
        artist: str = Form(""),
        notes: str = Form(""),
        tags: str = Form(""),
        project_id: int = Form(0),
    ):
        conn = app.state.conn
        db.update_reference(conn, rid, title=title, artist=artist, notes=notes or None)
        if project_id:
            tag_list = [t.strip() for t in tags.split(",") if t.strip()]
            db.set_link_tags(conn, rid, project_id, tag_list)
        target = f"/projects/{project_id}" if project_id else "/library"
        return RedirectResponse(target, status_code=303)

    @app.post("/references/{rid}/delete")
    def delete_reference_route(rid: int, project_id: int = Form(0)):
        db.delete_reference(app.state.conn, rid)
        target = f"/projects/{project_id}" if project_id else "/library"
        return RedirectResponse(target, status_code=303)

    @app.post("/references/{rid}/timestamps")
    def add_timestamp_route(
        rid: int,
        time: str = Form(...),
        label: str = Form(""),
        project_id: int = Form(0),
    ):
        try:
            seconds = parse_timecode(time)
        except ValueError:
            seconds = None
        if seconds is not None:
            db.add_timestamp(app.state.conn, rid, seconds, label or None)
        return RedirectResponse(
            f"/references/{rid}/edit?project_id={project_id}", status_code=303
        )

    @app.post("/timestamps/{tid}/delete")
    def delete_timestamp_route(
        tid: int, reference_id: int = Form(...), project_id: int = Form(0)
    ):
        db.delete_timestamp(app.state.conn, tid)
        return RedirectResponse(
            f"/references/{reference_id}/edit?project_id={project_id}",
            status_code=303,
        )

    @app.get("/library")
    def library(request: Request, source: str = ""):
        conn = app.state.conn
        refs = []
        for r in db.list_references(conn, source=source or None):
            refs.append(
                {"ref": r, "projects": db.projects_for_reference(conn, r["id"])}
            )
        return templates.TemplateResponse(
            "library.html", {"request": request, "refs": refs, "source": source}
        )

    return app


app = create_app()

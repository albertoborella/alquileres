from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from sqlmodel import Session, select
from typing import List
from db import get_session
from models import Inmueble, InmuebleCrear, InmuebleRead, Contrato, TipoInmueble

router = APIRouter(prefix="/inmuebles", tags=["Inmuebles"])
templates = Jinja2Templates(directory="templates")


# -------------------------
# Función auxiliar
# -------------------------
def _inmuebles_with_contrato_vigente(session: Session):
    hoy = date.today()
    inmuebles = session.exec(select(Inmueble)).all()
    data = []
    for inm in inmuebles:
        contrato_vigente = session.exec(
            select(Contrato)
            .where(Contrato.inmueble_id == inm.id)
            .where(Contrato.fecha_inicio <= hoy)
            .where(Contrato.fecha_fin >= hoy)
        ).first()
        data.append({"inmueble": inm, "contrato": contrato_vigente})
    return data


# -------------------------
# Endpoints HTML (con plantillas)
# -------------------------
@router.get("/", response_class=HTMLResponse, name="inmuebles")
def listar_inmuebles(request: Request, session: Session = Depends(get_session)):
    data = _inmuebles_with_contrato_vigente(session)
    return templates.TemplateResponse("inmuebles.html", {"request": request, "inmuebles": data})


@router.get("/form", response_class=HTMLResponse, name="inmueble_form")
def inmueble_form(request: Request):
    return templates.TemplateResponse("inmueble_form.html", {"request": request})


@router.post("/form", response_class=HTMLResponse, name="inmueble_create")
async def inmueble_create(
    request: Request,
    propietario: str = Form(...),
    tipo: str = Form(...),          # "rural" | "urbano"
    direccion: str = Form(...),
    localidad: str = Form(...),
    session: Session = Depends(get_session)
):
    try:
        nuevo = Inmueble(
            propietario=propietario,
            tipo=TipoInmueble(tipo),
            direccion=direccion,
            localidad=localidad,
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Tipo de inmueble inválido")

    session.add(nuevo)
    session.commit()
    session.refresh(nuevo)

    data = _inmuebles_with_contrato_vigente(session)

    html = templates.get_template("partials/inmuebles_table.html").render(
        {"request": request, "inmuebles": data}
    )

    # Snippet OOB para vaciar modal
    extra = """<div id="modal-inmueble" hx-swap-oob="true"></div>"""

    return HTMLResponse(content=html + extra, status_code=200)


# -------------------------
# Endpoints API puros (JSON)
# -------------------------
@router.post("/", response_model=InmuebleRead)
def create(inmueble: InmuebleCrear, session: Session = Depends(get_session)):
    db_inmueble = Inmueble.model_validate(inmueble)
    session.add(db_inmueble)
    session.commit()
    session.refresh(db_inmueble)
    return db_inmueble


@router.get("/{inmueble_id}", response_model=InmuebleRead)
def buscar_inmueble(inmueble_id: int, session: Session = Depends(get_session)):
    inmueble = session.get(Inmueble, inmueble_id)
    if not inmueble:
        raise HTTPException(status_code=404, detail="No existe ese inmueble")
    return inmueble


@router.put("/{inmueble_id}", response_model=InmuebleRead)
def modif_inmueble(inmueble_id: int, inmueble_data: InmuebleCrear, session: Session = Depends(get_session)):
    db_inmueble = session.get(Inmueble, inmueble_id)
    if not db_inmueble:
        raise HTTPException(status_code=404, detail="No existe el inmueble")
    for key, value in inmueble_data.model_dump().items():
        setattr(db_inmueble, key, value)
    session.add(db_inmueble)
    session.commit()
    session.refresh(db_inmueble)
    return db_inmueble


@router.delete("/delete/{inmueble_id}", response_class=HTMLResponse, name="inmueble_delete")
def delete_inmueble_htmx(inmueble_id: int, request: Request, session: Session = Depends(get_session)):
    inmueble = session.get(Inmueble, inmueble_id)
    if not inmueble:
        raise HTTPException(status_code=404, detail="Inmueble no encontrado")

    # Si querés prevenir borrado cuando hay contrato vigente:
    hoy = date.today()
    contrato_vigente = session.exec(
        select(Contrato)
        .where(Contrato.inmueble_id == inmueble_id)
        .where(Contrato.fecha_inicio <= hoy)
        .where(Contrato.fecha_fin >= hoy)
    ).first()
    if contrato_vigente:
        # devolvemos la misma tabla pero con un mensaje (o status 400)
        data = _inmuebles_with_contrato_vigente(session)
        html = templates.get_template("partials/inmuebles_table.html").render(
            {"request": request, "inmuebles": data, "error_message": "No se puede eliminar: contrato vigente"}
        )
        return HTMLResponse(content=html, status_code=400)

    # elimina
    session.delete(inmueble)
    session.commit()

    # recalcular tabla y devolver fragmento actualizado
    data = _inmuebles_with_contrato_vigente(session)
    html = templates.get_template("partials/inmuebles_table.html").render(
        {"request": request, "inmuebles": data}
    )
    return HTMLResponse(content=html, status_code=200)

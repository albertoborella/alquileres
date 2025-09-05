from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates 
from sqlmodel import Session, select 
from typing import List
from models import Contrato, ContratoCrear, ContratoRead, Inquilino, Inmueble
from db import get_session

router = APIRouter(prefix="/contratos", tags=["Contratos"])
templates = Jinja2Templates(directory="templates")

@router.post("/create", response_class=HTMLResponse, name="contrato_create")
def contrato_create(
    request: Request,
    inmueble_id: int = Form(...),
    inquilino_id: int = Form(...),
    fecha_inicio: date = Form(...),
    fecha_fin: date = Form(...),
    monto_mensual: float = Form(...),
    session: Session = Depends(get_session),
):
    contrato = Contrato(
        inmueble_id=inmueble_id,
        inquilino_id=inquilino_id,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        monto_mensual=monto_mensual
    )
    session.add(contrato)
    session.commit()
    session.refresh(contrato)

    inmuebles = session.exec(select(Inmueble)).all()
    return templates.TemplateResponse("inmuebles.html", {
        "request": request,
        "inmuebles": inmuebles
    })


@router.get("/", response_model=List[ContratoRead])
def listar_contratos(session: Session = Depends(get_session)):
    contratos = session.exec(select(Contrato)).all()
    if not contratos:
        HTTPException(status_code=404, detail="No hay contrato")
    return contratos


@router.get("/vigentes", response_class=HTMLResponse, name='contratos_vigentes')
def contratos_vigentes(request: Request, session: Session = Depends(get_session)):
    hoy = date.today()
    statement = (
        select(Contrato).where(Contrato.fecha_inicio <= hoy, Contrato.fecha_fin >= hoy)
        .join(Contrato.inmueble)
        .join(Contrato.inquilino)
        )
    contratos = session.exec(statement).all()
    return templates.TemplateResponse("contratos_vigentes.html", {"request": request, "contratos": contratos})

@router.get("/{contrato_id}", response_model=ContratoRead)
def buscar_contrato(contrato_id: int, session: Session = Depends(get_session)):
    contrato = session.get(Contrato, contrato_id)
    if not contrato:
        raise HTTPException(status_code=404, detail="Contrato no encontrado")
    return contrato

@router.put("/{contrato_id}", response_model=ContratoRead)
def actualizar_contrato(contrato_id: int, contrato_data: ContratoCrear, session: Session = Depends(get_session)):
    contrato = session.get(Contrato, contrato_id)
    if not contrato:
        raise HTTPException(status_code=404, detail="contrato no encontrado")
    for key, value in contrato_data.model_dump().items():
        setattr(contrato, key, value)
    session.add(contrato)
    session.commit()
    session.refresh(contrato)
    return contrato

@router.delete("/{contrato_id}")
def eliminar_contrato(contrato_id: int, session: Session = Depends(get_session)):
    contrato = session.get(Contrato, contrato_id)
    if not contrato:
        raise HTTPException(status_code=404, detail="contrato no encontrado")
    session.delete(contrato)
    session.commit()
    return {"message": f"contrato ID: {contrato.id} ha sido eliminado"}

@router.get("/form/{inmueble_id}", response_class=HTMLResponse, name="contrato_form")
def contrato_form(inmueble_id: int, request: Request, session: Session = Depends(get_session)):
    inquilinos = session.exec(select(Inquilino)).all()
    return templates.TemplateResponse("contrato_form.html", {
        "request": request,
        "inmueble_id": inmueble_id,
        "inquilinos": inquilinos
    })
    
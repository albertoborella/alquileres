from datetime import date
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from sqlmodel import Session, select 
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from sqlalchemy import func
from typing import List
from models import Pago, PagoCrear, PagoRead, Contrato
from db import get_session

templates = Jinja2Templates(directory="templates")
router = APIRouter(prefix="/pagos", tags=["Pagos"])

@router.post("/", response_model=PagoRead)
def crear_pago(pago: PagoCrear, session: Session = Depends(get_session)):
    contrato = session.get(Contrato, pago.contrato_id)
    if not contrato:
        raise HTTPException(status_code=404, detail="No existe ese contrato")
    nuevo_pago = Pago.model_validate(pago)
    session.add(nuevo_pago)
    session.commit()
    session.refresh(nuevo_pago)
    return nuevo_pago

@router.get("/", response_model=List[PagoRead])
def mostrar_pagos(session: Session = Depends(get_session)):
    todos_pagos = session.exec(select(Pago)).all()
    return todos_pagos
    
@router.get("/{pago_id}", response_model=PagoRead)
def buacar_pago(pago_id: int, session: Session = Depends(get_session)):
    pago = session.get(Pago, pago_id)
    if not pago:
        HTTPException(status_code=404, detail="El pago no fue encontrado")
    return pago

@router.put("/{pago_id}", response_model=PagoRead)
def modificar_pago(pago_id: int, pago_data: PagoCrear, session: Session = Depends(get_session)):
    db_pago = session.get(Pago, pago_id)
    if not db_pago:
        raise HTTPException(status_code=404, detail="Pago no registrado")
    if not session.get(Contrato, pago_data.contrato_id):
        raise HTTPException(status_code=404, detail="Contrato no encontrado")
    for key, value in pago_data.model_dump().items():
        setattr(db_pago, key, value)
    session.add(db_pago)
    session.commit()
    session.refresh(db_pago)
    return db_pago

@router.delete("/{pago_id}")
def eliminar_pago(pago_id: int, session: Session = Depends(get_session)):
    del_pago = session.get(Pago, pago_id)
    if not del_pago:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    session.delete(del_pago)
    session.commit()
    return {"msg": "pago eliminado"}

@router.get("/form/{contrato_id}", response_class=HTMLResponse)
def pago_form(request: Request, contrato_id: int, session: Session = Depends(get_session)):
    return templates.TemplateResponse("pago_form.html", {"request": request, "contrato_id": contrato_id})

# Cerrar modal (vacía el div)
@router.get("/form/cerrar", response_class=HTMLResponse)
def cerrar_form():
    return HTMLResponse("")

@router.post("/form/{contrato_id}", response_class=HTMLResponse)
def crear_pago_form(
    request: Request,
    contrato_id: int,
    fecha: date = Form(...),
    monto: float = Form(...),
    metodo: str = Form(None),
    session: Session = Depends(get_session)
):
    contrato = session.get(Contrato, contrato_id)
    if not contrato:
        raise HTTPException(status_code=404, detail="Contrato no encontrado")

    nuevo_pago = Pago(contrato_id=contrato_id, fecha=fecha, monto=monto, metodo=metodo)
    session.add(nuevo_pago)
    session.commit()

    pagos = session.exec(select(Pago).where(Pago.contrato_id == contrato_id)).all()

    # devolvemos solo la tabla actualizada
    return templates.TemplateResponse("tabla_pagos.html", 
                                      {"request": request, "pagos": pagos, "success_message": "✅ Pago registrado correctamente", "contrato_id": contrato_id})


# Eliminar pago
@router.delete("/{pago_id}", response_class=HTMLResponse)
def eliminar_pago(request: Request, pago_id: int, session: Session = Depends(get_session)):
    pago = session.get(Pago, pago_id)
    if not pago:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    contrato_id = pago.contrato_id
    session.delete(pago)
    session.commit()

    pagos = session.exec(select(Pago).where(Pago.contrato_id == contrato_id)).all()

    return templates.TemplateResponse("tabla_pagos.html", 
                                      {"request": request, "pagos": pagos})

@router.get("/form/total/{contrato_id}", response_class=HTMLResponse)
def total_pagado(request: Request, contrato_id: int, session: Session = Depends(get_session)):
    total = session.exec(select(func.sum(Pago.monto)).where(Pago.contrato_id == contrato_id)).one()
    total = total if total else 0
    #return templates.TemplateResponse("total_pagado.html", {"request": request, "total": total})
    return f"<div style='margin-top:10px; padding:6px; background:#e7f1ff; border:1px solid #b6d4fe; border-radius:5px; color:#084298;'>💰 Total cobrado: ${total:,.2f}</div>"




from fastapi import APIRouter, Depends, Request, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select, and_
from db import get_session
from models import Inmueble, Inquilino, Contrato, Pago
from datetime import date
import calendar

templates = Jinja2Templates(directory="templates")
router = APIRouter(prefix="/reportes", tags=["Reportes"])

@router.get("/inmuebles_inquilinos", response_class=HTMLResponse)
def listar_inmuebles_con_inquilinos(request: Request, session: Session = Depends(get_session)):
    statement = (
        select(
            Inmueble.propietario,
            Inmueble.tipo,
            Inmueble.localidad,
            Inquilino.nombre,
            Inquilino.apellido,
            Contrato.fecha_inicio,
            Contrato.fecha_fin
        )
        .join(Contrato, Contrato.inmueble_id == Inmueble.id)
        .join(Inquilino, Contrato.inquilino_id == Inquilino.id)
    )
    
    results = session. exec(statement).all()
    data = [
        {
            "propietario": r[0],
            "tipo": r[1],
            "localidad": r[2],
            "inquilino": f"{ r[3]}  {r[4]}",
            "fecha_inicio": r[5],
            "fecha_fin": r[6]
        }
        for r in results
    ]
    return templates.TemplateResponse(
        "reporte_inmueble_inquilinos.html",
         {"request": request, "data": data},
           status_code=200)

@router.get("/contrato/{contrato_id}", response_class=HTMLResponse)
def reporte_contrato(contrato_id: int, request: Request, session: Session = Depends(get_session)):
    contrato = session.get(Contrato, contrato_id)
    if not contrato:
        raise HTTPException(status_code=404, detail="Contrato no encontrado")

    inmueble = contrato.inmueble
    pagos = session.exec(select(Pago).where(Pago.contrato_id == contrato_id)).all()

    # Indexamos pagos por mes (ej: "2025-01")
    pagos_dict = {pago.fecha.strftime("%Y-%m"): pago for pago in pagos}

    # Construimos lista mes a mes desde inicio hasta fin
    meses = []
    fecha_cursor = contrato.fecha_inicio.replace(day=1)
    while fecha_cursor <= contrato.fecha_fin:
        key = fecha_cursor.strftime("%Y-%m")
        meses.append({
            "mes": fecha_cursor.strftime("%B %Y"),  # Enero 2025, Febrero 2025...
            "pago": pagos_dict.get(key)
        })
        # Avanzar un mes
        if fecha_cursor.month == 12:
            fecha_cursor = fecha_cursor.replace(year=fecha_cursor.year + 1, month=1)
        else:
            fecha_cursor = fecha_cursor.replace(month=fecha_cursor.month + 1)

    return templates.TemplateResponse(
        "reporte_contrato.html",
        {
            "request": request,
            "contrato": contrato,
            "inmueble": inmueble,
            "meses": meses,
            "pagos": pagos,
            "total": sum(p.monto for p in pagos)
        }
    )

@router.get("/mensual", response_class=HTMLResponse, name="reporte_mensual")
def reporte_mensual(
    request: Request,
    year: int = Query(..., description="Año del reporte"),
    month: int = Query(..., ge=1, le=12, description="Mes del reporte"),
    session: Session = Depends(get_session)
):
    # rango de fechas del mes seleccionado
    inicio_mes = date(year, month, 1)
    if month == 12:
        fin_mes = date(year + 1, 1, 1)
    else:
        fin_mes = date(year, month + 1, 1)

    contratos = session.exec(
        select(Contrato)
        .where(Contrato.fecha_inicio <= fin_mes)
        .where(Contrato.fecha_fin >= inicio_mes)
    ).all()

    resultados = []
    total_cobrado = 0

    for contrato in contratos:
        inmueble = contrato.inmueble
        pagos_mes = session.exec(
            select(Pago).where(
                and_(
                    Pago.contrato_id == contrato.id,
                    Pago.fecha >= inicio_mes,
                    Pago.fecha < fin_mes
                )
            )
        ).all()

        for pago in pagos_mes:
            resultados.append({
                "propietario": inmueble.propietario,
                "tipo": inmueble.tipo.name,
                "localidad": inmueble.localidad,
                "fecha_inicio": contrato.fecha_inicio,
                "fecha_fin": contrato.fecha_fin,
                "monto": pago.monto,
                "fecha_pago": pago.fecha,
            })
            total_cobrado += pago.monto

    # 👉 Convertimos número de mes a nombre (en español)
    nombre_mes = calendar.month_name[month]
    meses_es = {
        "January": "Enero", "February": "Febrero", "March": "Marzo",
        "April": "Abril", "May": "Mayo", "June": "Junio",
        "July": "Julio", "August": "Agosto", "September": "Septiembre",
        "October": "Octubre", "November": "Noviembre", "December": "Diciembre"
    }
    nombre_mes = meses_es[nombre_mes]

    context = {
        "request": request,
        "year": year,
        "month": nombre_mes,   # 👈 ya no pasamos el número
        "resultados": resultados,
        "total_cobrado": total_cobrado
    }

    if request.headers.get("HX-Request") == "true":
        return templates.TemplateResponse("partials/reporte_mensual_table.html", context)

    return templates.TemplateResponse("reporte_mensual.html", context)
            
   
@router.get("/form-mensual", response_class=HTMLResponse, name="form_reporte_mensual")
def form_reporte_mensual(request: Request):
    return templates.TemplateResponse(
        "partials/reporte_mensual_form.html",
        {"request": request}
    )


@router.get("/close-modal", response_class=HTMLResponse, name="close_modal")
def close_modal():
    return HTMLResponse(content="", status_code=200)


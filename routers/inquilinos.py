from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from typing import List
from db import get_session
from models import Inquilino, InquilinoCrear, InquilinoRead 

router = APIRouter(prefix="/inquilinos", tags=["Inquilinos"])

@router.post("/", response_model= InquilinoRead)
def crear(inquilino: InquilinoCrear, session: Session = Depends(get_session)):
    db_inquilino = Inquilino.model_validate(inquilino)
    session.add(db_inquilino)
    session.commit()
    session.refresh(db_inquilino)
    return db_inquilino

@router.get("/", response_model=List[InquilinoRead])
def listar_inquilinos(session: Session = Depends(get_session)):
    inquilinos = session.exec(select(Inquilino)).all()
    return inquilinos

@router.get("/{inquilino_id}", response_model=InquilinoRead)
def buscar_inquilino(inquilino_id: int, session: Session = Depends(get_session)):
    inquilino = session.get(Inquilino, inquilino_id)
    if not inquilino:
        raise HTTPException(status_code=404, detail="No se encuentra el inquilino en la db")
    return inquilino

@router.put("/{inquilino_id}", response_model=InquilinoRead)
def actualizar_inquilino(inquilino_id: int, inquilino_data: InquilinoCrear, session: Session = Depends(get_session)):
    db_inquilino = session.get(Inquilino, inquilino_id)
    if not db_inquilino:
        raise HTTPException(status_code=404, detail="No existe ese inquilino")
    for key, value in inquilino_data.model_dump().items():
        setattr(db_inquilino, key, value)
    session.add(db_inquilino)
    session.commit()
    session.refresh(db_inquilino)
    return db_inquilino

@router.delete("/{inquilino_id}")
def borrar_inquilino(inquilino_id:int, session: Session = Depends(get_session)):
    db_inquilino = session.get(Inquilino, inquilino_id)
    if not db_inquilino:
        raise HTTPException(status_code=404, detail="No existe el inquilino")
    session.delete(db_inquilino)
    session.commit()
    return {"message": f"El inquilino ID:{db_inquilino.id} ha sido eliminado"}
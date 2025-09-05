from datetime import date
from enum import Enum
from typing import List
from sqlmodel import SQLModel, Field, Relationship


class TipoInmueble(str, Enum):
    RURAL = "rural"
    URBANO = "urbano"
    BIENES = "bienes"

#----------------------------------
# TABLA DE INMUEBLES
#----------------------------------
class InmuebleBase(SQLModel):
    propietario: str
    tipo: TipoInmueble = Field(index=True)
    direccion: str 
    localidad: str

class Inmueble(InmuebleBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    # Relación: un inmueble puede tener varios contratos de alquileres
    contratos: List["Contrato"] = Relationship(back_populates="inmueble")

class InmuebleCrear(InmuebleBase):
    pass

class InmuebleRead(InmuebleBase):
    id: int


#----------------------------------
# TABLA DE INQUILINOS
#----------------------------------
class InquilinoBase(SQLModel):
    nombre: str
    apellido: str
    dni: str
    telefono: str | None
    email: str

class Inquilino(InquilinoBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    # Relacion: Un inquilino puede tener varios contratos de alquiler
    contratos: List["Contrato"] = Relationship(back_populates="inquilino")

class InquilinoCrear(InquilinoBase):
    pass

class InquilinoRead(InquilinoBase):
    id: int


#----------------------------------
# TABLA DE CONTRATOS DE ALQUILER
#----------------------------------
class ContratoBase(SQLModel):
    fecha_inicio: date
    fecha_fin: date
    monto_mensual: float | None = None

class Contrato(ContratoBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    # Relacion con inmuebles
    inmueble_id: int = Field(foreign_key="inmueble.id")
    inmueble: Inmueble | None = Relationship(back_populates="contratos")
    # Relacion con inquilino
    inquilino_id: int = Field(foreign_key="inquilino.id")
    inquilino: Inquilino | None = Relationship(back_populates="contratos")
    # Relacion con pagos
    pagos: List["Pago"] = Relationship(back_populates="contrato")

class ContratoCrear(ContratoBase):
    inmueble_id: int
    inquilino_id: int

class ContratoRead(ContratoBase):
    id: int
    inmueble_id: int
    inquilino_id: int


#----------------------------------
# TABLA DE PAGOS
#----------------------------------
class PagoBase(SQLModel):
    fecha: date
    monto: float
    metodo: str | None

class Pago(PagoBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    # Relacion con contrato
    contrato_id: int = Field(foreign_key="contrato.id")
    contrato: Contrato = Relationship(back_populates="pagos")

class PagoCrear(PagoBase):
    contrato_id: int

class PagoRead(PagoBase):
    id: int
    contrato_id: int
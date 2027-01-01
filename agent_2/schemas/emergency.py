from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class EmergencyService(BaseModel):
    code: str
    name: str


class Incident(BaseModel):
    type: str
    description: str
    date: datetime


class Victim(BaseModel):
    description: str
    conscious: Optional[bool] = None
    breathing: Optional[bool] = None
    injuries: list[str] = []
    additional_information: Optional[str] = None


class Location(BaseModel):
    latitude: float
    longitude: float
    address: Optional[str] = None


class Reporter(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    relation: Optional[str] = None


class EmergencyRequest(BaseModel):
    report_id: str
    conversation_id: str

    # Ce champ est facultatif
    emergency_service: Optional[EmergencyService] = None

    incident: Incident
    victims: list[Victim]
    location: Location
    reporter: Reporter

    additional_information: Optional[str] = None
    status: str = "PENDING"
    created_at: datetime

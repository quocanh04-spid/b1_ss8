from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field
from typing import Optional, Literal

app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

class CarrierCreate(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: Literal["ACTIVE", "INACTIVE", "SUSPENDED"]

class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: str
    shift: Literal["MORNING", "AFTERNOON", "NIGHT"]

@app.post("/carriers", status_code=status.HTTP_201_CREATED)
def create_carrier(data: CarrierCreate):
    if any(c["code"].lower() == data.code.lower() for c in carriers):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Carrier code already exists"
        )

    new_carrier = {
        "id": max([c["id"] for c in carriers], default=0) + 1,
        **data.model_dump()
    }

    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers")
def get_carriers(
    keyword: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    min_weight: Optional[int] = None
):
    results = carriers

    if keyword:
        keyword = keyword.lower()
        results = [
            c for c in results
            if keyword in c["code"].lower()
            or keyword in c["name"].lower()
        ]

    if status_filter:
        results = [
            c for c in results
            if c["status"] == status_filter
        ]

    if min_weight is not None:
        results = [
            c for c in results
            if c["max_weight_capacity"] >= min_weight
        ]

    return results

@app.get("/carriers/{carrier_id}")
def get_carrier(carrier_id: int):
    carrier = next(
        (c for c in carriers if c["id"] == carrier_id),
        None
    )

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found"
        )

    return carrier

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, data: CarrierCreate):
    carrier = next(
        (c for c in carriers if c["id"] == carrier_id),
        None
    )

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found"
        )

    duplicate = next(
        (
            c for c in carriers
            if c["code"].lower() == data.code.lower()
            and c["id"] != carrier_id
        ),
        None
    )

    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Carrier code already exists"
        )

    carrier.update(data.model_dump())

    return carrier

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    carrier = next(
        (c for c in carriers if c["id"] == carrier_id),
        None
    )

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found"
        )

    carriers.remove(carrier)

    return {
        "message": "Carrier deleted successfully"
    }

@app.post("/shipments", status_code=status.HTTP_201_CREATED)
def create_shipment(data: ShipmentCreate):
    carrier = next(
        (c for c in carriers if c["id"] == data.carrier_id),
        None
    )

    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found"
        )

    if carrier["status"] != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Carrier is not active"
        )

    if data.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Weight exceeds carrier capacity"
        )

    duplicated_schedule = next(
        (
            s for s in shipments
            if s["carrier_id"] == data.carrier_id
            and s["dispatch_date"] == data.dispatch_date
            and s["shift"] == data.shift
        ),
        None
    )

    if duplicated_schedule:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Carrier already has shipment in this shift"
        )

    new_shipment = {
        "id": max([s["id"] for s in shipments], default=0) + 1,
        **data.model_dump()
    }

    shipments.append(new_shipment)

    return new_shipment

@app.get("/shipments")
def get_shipments():
    return shipments
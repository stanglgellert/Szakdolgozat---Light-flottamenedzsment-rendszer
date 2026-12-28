from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Boolean, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from typing import Optional, List
from datetime import datetime
import os
import shutil
import re

app = FastAPI(title="Fleet Management API")

DATABASE_URL = "sqlite:///./fleet_v3.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def calculate_max_mileage(contract_duration_str: str, contract_mileage_str: str) -> Optional[int]:
    try:
        dur_match = re.search(r'\d+', str(contract_duration_str or ''))
        mil_match = re.search(r'\d+', str(contract_mileage_str or ''))
        if dur_match and mil_match:
            months = int(dur_match.group())
            annual_mileage = int(mil_match.group())
            return int(annual_mileage * (months / 12.0))
    except Exception:
        pass
    return None

class DBVehicle(Base):
    __tablename__ = "vehicles"
    
    id = Column(Integer, primary_key=True, index=True)
    license_plate = Column(String, index=True)
    brand = Column(String)
    model = Column(String)
    trim = Column(String)
    color = Column(String)
    mileage = Column(String)
    year = Column(String)
    fuel_type = Column(String)
    transmission = Column(String)
    engine = Column(String)
    lease_amount = Column(String)
    car_image = Column(String, default="Képek/carcover.png")
    in_service = Column(Boolean, default=False)
    maintenance_reason = Column(String, nullable=True)

    interior = Column(String, default="Add meg!")
    wheels = Column(String, default="Add meg!")
    headlights = Column(String, default="Add meg!")
    extras = Column(String, default="Add meg!")
    
    contract_start = Column(String, default="Add meg!")
    contract_end = Column(String, default="Add meg!")
    contract_duration = Column(String, default="Add meg!")
    contract_mileage = Column(String, default="Add meg!")
    
    tech_inspection = Column(String, default="Add meg!")
    vignette = Column(String, default="Add meg!")
    fuel_card = Column(String, default="Add meg!")
    parking_permit = Column(String, default="Add meg!")

    company_name = Column(String, default="Írja be a lízing cég nevét!")
    company_logo = Column(String, default="")
    sales_phone = Column(String, default="Add meg!")
    sales_email = Column(String, default="Add meg!")
    assistance_phone = Column(String, default="Add meg!")
    assistance_email = Column(String, default="Add meg!")

    is_archived = Column(Boolean, default=False)
    archived_at = Column(String, nullable=True)

    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True)
    driver = relationship("DBDriver", back_populates="vehicles")

    maintenance_records = relationship("DBMaintenanceRecord", back_populates="vehicle", cascade="all, delete-orphan")
    comments = relationship("DBVehicleComment", back_populates="vehicle", cascade="all, delete-orphan")
    lease_history = relationship("DBLeaseHistory", back_populates="vehicle", cascade="all, delete-orphan")
    mileage_history = relationship("DBMileageHistory", back_populates="vehicle", cascade="all, delete-orphan")

class DBLeaseHistory(Base):
    __tablename__ = "lease_history"
    
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"))
    amount = Column(String)
    created_at = Column(String)
    
    vehicle = relationship("DBVehicle", back_populates="lease_history")

class DBMileageHistory(Base):
    __tablename__ = "mileage_history"
    
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"))
    mileage = Column(String)
    created_at = Column(String)
    
    vehicle = relationship("DBVehicle", back_populates="mileage_history")

class DBDriver(Base):
    __tablename__ = "drivers"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    position = Column(String, default="Add meg!")
    handover_date = Column(String, nullable=True)
    private_use = Column(Boolean, default=True)
    profile_image = Column(String, default="Képek/driver_placeholder.png")
    
    vehicles = relationship("DBVehicle", back_populates="driver")
    documents = relationship("DBDriverDocument", back_populates="driver", cascade="all, delete-orphan")

class DBDriverDocument(Base):
    __tablename__ = "driver_documents"
    id = Column(Integer, primary_key=True, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"))
    custom_name = Column(String)
    filename = Column(String)
    file_path = Column(String)
    uploaded_at = Column(String)
    driver = relationship("DBDriver", back_populates="documents")

class DBDriverHistory(Base):
    __tablename__ = "driver_history"
    id = Column(Integer, primary_key=True, index=True)
    driver_name = Column(String)
    action = Column(String)
    details = Column(String)
    created_at = Column(String)

class DBVehicleHistory(Base):
    __tablename__ = "vehicle_history"
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)
    field_name = Column(String)
    old_value = Column(String)
    new_value = Column(String)
    updated_at = Column(String)

class DBDeletedVehicleHistory(Base):
    __tablename__ = "deleted_vehicle_history"
    id = Column(Integer, primary_key=True, index=True)
    license_plate = Column(String)
    brand = Column(String)
    model = Column(String)
    deleted_at = Column(String)

class DBMaintenanceRecord(Base):
    __tablename__ = "maintenance_records"
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"))
    custom_name = Column(String)
    filename = Column(String)
    file_path = Column(String)
    uploaded_at = Column(String)
    vehicle = relationship("DBVehicle", back_populates="maintenance_records")

class DBVehicleComment(Base):
    __tablename__ = "vehicle_comments"
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"))
    comment_text = Column(String)
    created_at = Column(String)
    vehicle = relationship("DBVehicle", back_populates="comments")

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

os.makedirs("Képek/drivers", exist_ok=True)
os.makedirs("Képek/cars", exist_ok=True)
os.makedirs("Képek/logos", exist_ok=True)
os.makedirs("Dokumentumok/drivers", exist_ok=True)
os.makedirs("Dokumentumok/maintenance", exist_ok=True)
os.makedirs("static", exist_ok=True)

app.mount("/Képek", StaticFiles(directory="Képek"), name="Képek")
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/Dokumentumok", StaticFiles(directory="Dokumentumok"), name="Dokumentumok")

class VehicleCreate(BaseModel):
    license_plate: str
    brand: str
    model: str
    trim: str
    color: str
    year: str
    fuel_type: str
    transmission: str
    engine: str
    mileage: str
    lease_amount: str
    contract_start: Optional[str] = "Add meg!"
    contract_end: Optional[str] = "Add meg!"
    contract_duration: Optional[str] = "Add meg!"
    contract_mileage: Optional[str] = "Add meg!"
    car_image: Optional[str] = "Képek/carcover.png"
    in_service: Optional[bool] = False
    tech_inspection: Optional[str] = "Add meg!"
    vignette: Optional[str] = "Add meg!"
    fuel_card: Optional[str] = "Add meg!"
    parking_permit: Optional[str] = "Add meg!"
    company_name: Optional[str] = "Írja be a lízing cég nevét!"
    sales_phone: Optional[str] = "Add meg!"
    sales_email: Optional[str] = "Add meg!"
    assistance_phone: Optional[str] = "Add meg!"
    assistance_email: Optional[str] = "Add meg!"
    interior: Optional[str] = "Add meg!"
    wheels: Optional[str] = "Add meg!"
    headlights: Optional[str] = "Add meg!"
    extras: Optional[str] = "Add meg!"

class DriverCreate(BaseModel):
    name: str
    position: str
    vehicle_ids: Optional[List[int]] = []
    private_use: bool = True

class DriverFullUpdate(BaseModel):
    name: str
    position: str
    vehicle_ids: Optional[List[int]] = []

class DriverUpdate(BaseModel):
    private_use: bool

class InlineUpdate(BaseModel):
    field: str
    value: str

class LeaseUpdate(BaseModel):
    amount: str

    @field_validator('amount')
    def validate_amount(cls, v):
        cleaned = re.sub(r'[^\d]', '', str(v))
        if not cleaned or not str(v).strip().isdigit() or int(cleaned) < 0:
            raise ValueError("A bérleti díj csak pozitív egész szám lehet!")
        return str(int(cleaned))

class MileageUpdate(BaseModel):
    mileage: str

    @field_validator('mileage')
    def validate_mileage(cls, v):
        cleaned = re.sub(r'[^\d]', '', str(v))
        if not cleaned or int(cleaned) < 0:
            raise ValueError("A kilométeróra állása csak pozitív egész szám lehet!")
        return cleaned

class CommentCreate(BaseModel):
    text: str

class MaintenanceReasonRequest(BaseModel):
    reason: str

@app.get("/")
def read_root(): return FileResponse(os.path.join("static", "Dashboard.html"))

@app.get("/dashboard")
def read_dashboard(): return FileResponse(os.path.join("static", "Dashboard.html"))

@app.get("/vehicles")
def read_vehicles(): return FileResponse(os.path.join("static", "Vehicle.html"))

@app.get("/drivers")
def read_drivers(): return FileResponse(os.path.join("static", "Drivers.html"))

@app.get("/api/dashboard/stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    total_vehicles = db.query(DBVehicle).filter(DBVehicle.is_archived == False).count()
    assigned_vehicles = db.query(DBVehicle).filter(DBVehicle.driver_id.isnot(None), DBVehicle.is_archived == False).count()
    active_drivers = db.query(DBDriver).join(DBDriver.vehicles).filter(DBVehicle.is_archived == False).distinct().count()
    in_maintenance = db.query(DBVehicle).filter(DBVehicle.in_service == True, DBVehicle.is_archived == False).count()
    
    today = datetime.now().date()
    vehicles = db.query(DBVehicle).filter(DBVehicle.is_archived == False).all()
    total_lease_cost = 0
    upcoming_deadlines = []
    brand_costs = {}
    model_costs = {}
    
    for v in vehicles:
        cost = 0
        if v.lease_amount:
            cleaned = re.sub(r'[^\d]', '', str(v.lease_amount))
            if cleaned:
                cost = int(cleaned)
                total_lease_cost += cost

        b = v.brand or "Ismeretlen"
        brand_costs[b] = brand_costs.get(b, 0) + cost

        m = v.model or "Ismeretlen"
        model_costs[m] = model_costs.get(m, 0) + cost

        vehicle_name = f"{v.brand} {v.model} ({v.license_plate})"

        if v.tech_inspection and v.tech_inspection not in ["Add meg!", "Nincs adat", "Nincs"]:
            try:
                clean_date_str = v.tech_inspection.strip().rstrip('.').replace('.', '-')
                inspect_date = datetime.strptime(clean_date_str, "%Y-%m-%d").date()
                days_left = (inspect_date - today).days

                if days_left <= 30:
                    upcoming_deadlines.append({
                        "vehicle_id": v.id,
                        "type": "Forgalmi / Műszaki lejár",
                        "vehicle": vehicle_name,
                        "date": v.tech_inspection,
                        "days_left": days_left,
                        "urgent": days_left <= 0
                    })
            except ValueError:
                pass

        if v.contract_end and v.contract_end not in ["Add meg!", "Nincs adat", "Nincs"]:
            try:
                clean_date_str = v.contract_end.strip().rstrip('.').replace('.', '-')
                contract_date = datetime.strptime(clean_date_str, "%Y-%m-%d").date()
                days_left = (contract_date - today).days

                if days_left <= 120:
                    upcoming_deadlines.append({
                        "vehicle_id": v.id,
                        "type": "Szerződés lejárat",
                        "vehicle": vehicle_name,
                        "date": v.contract_end,
                        "days_left": days_left,
                        "urgent": days_left <= 0
                    })
            except ValueError:
                pass

    upcoming_deadlines.sort(key=lambda x: x["days_left"])

    fuel_distribution = {}
    fuel_counts = db.query(DBVehicle.fuel_type, func.count(DBVehicle.id)).filter(DBVehicle.is_archived == False).group_by(DBVehicle.fuel_type).all()
    for fuel, count in fuel_counts:
        fuel_distribution[fuel or "Egyéb"] = count

    return {
        "total_vehicles": total_vehicles,
        "assigned_vehicles": assigned_vehicles,
        "active_drivers": active_drivers,
        "in_maintenance": in_maintenance,
        "total_lease_cost": f"{total_lease_cost:,}".replace(",", " ") + " HUF",
        "fuel_distribution": fuel_distribution,
        "brand_costs": brand_costs,
        "model_costs": model_costs,
        "upcoming_deadlines": upcoming_deadlines
    }

@app.get("/api/dashboard/lease-history-stats")
def get_lease_history_stats(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    vehicles = db.query(DBVehicle).all()
    vehicle_histories = {}
    
    # 1. Járművenkénti történet
    for v in vehicles:
        v_label = f"{v.brand} {v.model} ({v.license_plate})"
        history_records = db.query(DBLeaseHistory).filter(DBLeaseHistory.vehicle_id == v.id).order_by(DBLeaseHistory.id.asc()).all()
        
        points = []
        for h in history_records:
            cleaned = re.sub(r'[^\d]', '', str(h.amount or '0'))
            val = int(cleaned) if cleaned else 0
            points.append({"date": h.created_at, "amount": val})
            
        if not v.is_archived:
            current_cleaned = re.sub(r'[^\d]', '', str(v.lease_amount or '0'))
            current_val = int(current_cleaned) if current_cleaned else 0
            points.append({"date": "Jelenlegi", "amount": current_val})
        else:
            points.append({"date": "Jelenlegi", "amount": 0})
        
        vehicle_histories[v.id] = {"name": v_label, "points": points}
        
    # 2. Teljes flotta idősáv (időben visszafelé rekonstruálva az összköltséget)
    fleet_timeline = {}
    car_amounts = {}
    total_current = 0
    
    for v in vehicles:
        if not v.is_archived:
            cleaned = re.sub(r'[^\d]', '', str(v.lease_amount or '0'))
            val = int(cleaned) if cleaned else 0
            car_amounts[v.id] = val
            total_current += val
        else:
            car_amounts[v.id] = 0

    today_display = datetime.now().strftime("%Y.%m.%d %H:%M")
    fleet_total = total_current
    
    all_history = db.query(DBLeaseHistory).order_by(DBLeaseHistory.id.desc()).all()
    
    today_date_check = datetime.now().strftime("%Y-%m-%d")
    current_key = f"Jelenlegi ({today_display})"
    if (not start_date or today_date_check >= start_date) and (not end_date or today_date_check <= end_date):
        fleet_timeline[current_key] = total_current

    for h in all_history:
        cleaned = re.sub(r'[^\d]', '', str(h.amount or '0'))
        old_val = int(cleaned) if cleaned else 0
        current_val_in_timeline = car_amounts.get(h.vehicle_id, 0)
        
        date_str = h.created_at if h.created_at else "Ismeretlen"
        clean_date = date_str.split(" ")[0].replace('.', '-')
        
        if (not start_date or clean_date >= start_date) and (not end_date or clean_date <= end_date):
            if date_str not in fleet_timeline:
                fleet_timeline[date_str] = fleet_total
        
        # Visszalépés a módosítás előtti állapotra
        fleet_total = fleet_total - current_val_in_timeline + old_val
        car_amounts[h.vehicle_id] = old_val

    # Rendezzük időrendbe a kimenetet
    ordered_timeline = {}
    for k in sorted([k for k in fleet_timeline.keys() if not k.startswith("Jelenlegi")]):
        ordered_timeline[k] = fleet_timeline[k]
    if current_key in fleet_timeline:
        ordered_timeline[current_key] = fleet_timeline[current_key]

    return {"vehicles": vehicle_histories, "fleet_timeline": ordered_timeline}

@app.get("/api/dashboard/mileage-history-stats")
def get_mileage_history_stats(db: Session = Depends(get_db)):
    vehicles = db.query(DBVehicle).filter(DBVehicle.is_archived == False).all()
    result_vehicles = []
    
    total_current_km = 0
    total_max_km = 0
    has_max_km = False
    fleet_breakdown = []

    for v in vehicles:
        history_records = db.query(DBMileageHistory).filter(DBMileageHistory.vehicle_id == v.id).order_by(DBMileageHistory.id.desc()).all()
        max_mil = calculate_max_mileage(v.contract_duration, v.contract_mileage)
        
        curr_km_num = 0
        if v.mileage:
            cleaned = re.sub(r'[^\d]', '', str(v.mileage))
            if cleaned:
                curr_km_num = int(cleaned)
        
        total_current_km += curr_km_num
        if max_mil is not None:
            total_max_km += max_mil
            has_max_km = True

        rows = []
        rows.append({
            "mileage": f"{curr_km_num:,}".replace(",", " ") + " km",
            "created_at": "Jelenlegi"
        })
        for h in history_records:
            h_cleaned = re.sub(r'[^\d]', '', str(h.mileage or '0'))
            h_val = int(h_cleaned) if h_cleaned else 0
            rows.append({
                "id": h.id,
                "mileage": f"{h_val:,}".replace(",", " ") + " km",
                "created_at": h.created_at
            })

        max_str = f"{max_mil:,}".replace(",", " ") + " km" if max_mil is not None else "Nincs beállítva"

        result_vehicles.append({
            "vehicle_id": v.id,
            "license_plate": v.license_plate,
            "vehicle_name": f"{v.brand} {v.model} ({v.license_plate})",
            "current_mileage": v.mileage,
            "contract_duration": v.contract_duration,
            "contract_annual_mileage": v.contract_mileage,
            "max_mileage": max_str,
            "history_rows": rows
        })

        fleet_breakdown.append({
            "vehicle_name": f"{v.brand} {v.model} ({v.license_plate})",
            "current_mileage": f"{curr_km_num:,}".replace(",", " ") + " km",
            "max_mileage": max_str
        })

    fleet_summary = {
        "total_current_mileage": f"{total_current_km:,}".replace(",", " ") + " km",
        "total_max_mileage": f"{total_max_km:,}".replace(",", " ") + " km" if has_max_km else "Nincs beállítva",
        "usage_percent": f"{round((total_current_km / total_max_km) * 100, 1)}%" if (has_max_km and total_max_km > 0) else "N/A",
        "breakdown": fleet_breakdown
    }
        
    return {
        "vehicles": result_vehicles,
        "fleet_summary": fleet_summary
    }

@app.get("/api/vehicle/list")
def get_vehicle_list(db: Session = Depends(get_db)):
    vehicles = db.query(DBVehicle).filter(DBVehicle.is_archived == False).all()
    return [{
        "id": c.id, "license_plate": c.license_plate, "brand": c.brand, "model": c.model,
        "trim": c.trim, "color": c.color, "mileage": c.mileage, "year": c.year,
        "fuel_type": c.fuel_type, "transmission": c.transmission, "engine": c.engine, 
        "lease_amount": c.lease_amount, "car_image": c.car_image or "Képek/carcover.png",
        "in_service": c.in_service or False,
        "maintenance_reason": c.maintenance_reason or "",
        "contract_start": c.contract_start, "contract_end": c.contract_end, 
        "contract_duration": c.contract_duration, "contract_mileage": c.contract_mileage,
        "tech_inspection": c.tech_inspection or "Add meg!",
        "vignette": c.vignette or "Add meg!",
        "fuel_card": c.fuel_card or "Add meg!",
        "parking_permit": c.parking_permit or "Add meg!",
        "company_name": c.company_name or "Írja be a lízing cég nevét!",
        "company_logo": c.company_logo or "",
        "sales_phone": c.sales_phone or "Add meg!",
        "sales_email": c.sales_email or "Add meg!",
        "assistance_phone": c.assistance_phone or "Add meg!",
        "assistance_email": c.assistance_email or "Add meg!",
        "driver_name": c.driver.name if c.driver else "Nincs sofőr"
    } for c in vehicles]

@app.get("/api/vehicle/{vehicle_id}/history")
def get_single_vehicle_history(vehicle_id: int, db: Session = Depends(get_db)):
    history = db.query(DBVehicleHistory).filter(DBVehicleHistory.vehicle_id == vehicle_id).order_by(DBVehicleHistory.id.desc()).all()
    return [{"id": h.id, "field_name": h.field_name, "old_value": h.old_value, "new_value": h.new_value, "updated_at": h.updated_at} for h in history]

@app.get("/api/vehicle/{vehicle_id}/lease-history")
def get_lease_history(vehicle_id: int, db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car: raise HTTPException(status_code=404)
    history = db.query(DBLeaseHistory).filter(DBLeaseHistory.vehicle_id == vehicle_id).order_by(DBLeaseHistory.id.desc()).all()
    return {"current_lease": car.lease_amount, "history": [{"id": h.id, "amount": h.amount, "created_at": h.created_at} for h in history]}

@app.post("/api/vehicle/{vehicle_id}/update-lease")
def update_lease_amount(vehicle_id: int, payload: LeaseUpdate, db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car: raise HTTPException(status_code=404)
    
    if car.lease_amount and car.lease_amount.strip():
        history_entry = DBLeaseHistory(vehicle_id=vehicle_id, amount=car.lease_amount, created_at=datetime.now().strftime("%Y.%m.%d %H:%M"))
        db.add(history_entry)
        
    car.lease_amount = payload.amount
    db.commit()
    return {"status": "success", "current_lease": car.lease_amount}

@app.delete("/api/vehicle/lease-history/{history_id}")
def delete_lease_history(history_id: int, db: Session = Depends(get_db)):
    record = db.query(DBLeaseHistory).filter(DBLeaseHistory.id == history_id).first()
    if not record: raise HTTPException(status_code=404, detail="A bérleti díj rekord nem található")
    db.delete(record)
    db.commit()
    return {"status": "success"}

@app.get("/api/vehicle/{vehicle_id}/mileage-history")
def get_mileage_history(vehicle_id: int, db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car: raise HTTPException(status_code=404, detail="Jármű nem található")
    history = db.query(DBMileageHistory).filter(DBMileageHistory.vehicle_id == vehicle_id).order_by(DBMileageHistory.id.desc()).all()
    
    max_mileage = calculate_max_mileage(car.contract_duration, car.contract_mileage)

    return {
        "current_mileage": car.mileage,
        "contract_duration": car.contract_duration,
        "contract_mileage": car.contract_mileage,
        "max_mileage": f"{max_mileage:,}".replace(",", " ") + " km" if max_mileage is not None else "Nincs beállítva",
        "history": [{"id": h.id, "mileage": h.mileage, "created_at": h.created_at} for h in history]
    }

@app.post("/api/vehicle/{vehicle_id}/update-mileage")
def update_mileage_amount(vehicle_id: int, payload: MileageUpdate, db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car: raise HTTPException(status_code=404, detail="Jármű nem található")
    
    if car.mileage and car.mileage.strip():
        history_entry = DBMileageHistory(
            vehicle_id=vehicle_id, 
            mileage=car.mileage, 
            created_at=datetime.now().strftime("%Y.%m.%d %H:%M")
        )
        db.add(history_entry)
        
    car.mileage = payload.mileage
    db.commit()
    return {"status": "success", "current_mileage": car.mileage}

@app.delete("/api/vehicle/mileage-history/{history_id}")
def delete_mileage_history(history_id: int, db: Session = Depends(get_db)):
    record = db.query(DBMileageHistory).filter(DBMileageHistory.id == history_id).first()
    if not record: raise HTTPException(status_code=404, detail="A kilométer rekord nem található")
    db.delete(record)
    db.commit()
    return {"status": "success"}

@app.post("/api/vehicle/send-to-maintenance/{vehicle_id}")
def send_to_maintenance(vehicle_id: int, payload: MaintenanceReasonRequest, db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car: raise HTTPException(status_code=404)
    car.in_service = True
    car.maintenance_reason = payload.reason
    db.commit()
    return {"status": "success", "in_service": True}

@app.post("/api/vehicle/return-from-maintenance/{vehicle_id}")
def return_from_maintenance(vehicle_id: int, db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car: raise HTTPException(status_code=404)
    car.in_service = False
    car.maintenance_reason = None
    db.commit()
    return {"status": "success", "in_service": False}

@app.put("/api/vehicle/update/{vehicle_id}")
def update_vehicle(vehicle_id: int, data: InlineUpdate, db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car or not hasattr(car, data.field): 
        raise HTTPException(status_code=404, detail="Jármű vagy mező nem található!")
    
    val = data.value.strip()

    if data.field == "license_plate":
        val = val.upper()
        if not re.match(r"^([A-Z]{3}-?\d{3}|[A-Z]{2}-?[A-Z]{2}-?\d{3})$", val):
            raise HTTPException(status_code=400, detail="Érvénytelen rendszám formátum! (Pl. ABC-123 vagy AA-AA-123)")
        data.value = val

    if data.field == "mileage":
        cleaned = re.sub(r'[^\d]', '', val)
        if not cleaned or int(cleaned) < 0:
            raise HTTPException(status_code=400, detail="A kilométeróra állása csak pozitív egész szám lehet!")
        data.value = cleaned

        if car.mileage and car.mileage.strip() and str(car.mileage) != str(data.value):
            mileage_entry = DBMileageHistory(
                vehicle_id=vehicle_id,
                mileage=car.mileage,
                created_at=datetime.now().strftime("%Y.%m.%d %H:%M")
            )
            db.add(mileage_entry)

    if data.field == "lease_amount":
        cleaned = re.sub(r'[^\d]', '', str(data.value))
        if not cleaned or not str(data.value).strip().isdigit() or int(cleaned) < 0:
            raise HTTPException(status_code=400, detail="A bérleti díj csak pozitív egész szám lehet!")
        data.value = str(int(cleaned))
        
        if car.lease_amount and car.lease_amount.strip() and str(car.lease_amount) != str(data.value):
            history_entry = DBLeaseHistory(
                vehicle_id=vehicle_id, 
                amount=car.lease_amount, 
                created_at=datetime.now().strftime("%Y.%m.%d %H:%M")
            )
            db.add(history_entry)

    date_fields = ["tech_inspection", "contract_start", "contract_end"]
    if data.field in date_fields and data.value not in ["Add meg!", "Nincs", "Nincs adat", ""]:
        clean_val = data.value.strip().rstrip('.').replace('.', '-')
        try:
            datetime.strptime(clean_val, "%Y-%m-%d")
            data.value = clean_val
        except ValueError:
            raise HTTPException(status_code=400, detail="Érvénytelen dátumformátum vagy nem létező naptári nap!")

    old_val = getattr(car, data.field)
    if str(old_val) == str(data.value): 
        return {"status": "success", "message": "Nincs változás"}
    
    setattr(car, data.field, data.value)
    history_entry = DBVehicleHistory(
        vehicle_id=vehicle_id, field_name=data.field,
        old_value=str(old_val) if old_val is not None else "",
        new_value=str(data.value), updated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    db.add(history_entry)
    db.commit()
    return {"status": "success"}

@app.post("/api/vehicle/upload-logo/{vehicle_id}")
async def upload_company_logo(vehicle_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car: raise HTTPException(status_code=404)
    file_path = os.path.join("Képek", "logos", f"car_{vehicle_id}_{file.filename}")
    with open(file_path, "wb") as buffer: shutil.copyfileobj(file.file, buffer)
    rel_path = f"/Képek/logos/car_{vehicle_id}_{file.filename}"
    car.company_logo = rel_path
    db.commit()
    return {"status": "success", "logo_path": rel_path}

@app.post("/api/vehicle/upload-image/{vehicle_id}")
async def upload_car_image(vehicle_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car: raise HTTPException(status_code=404)
    file_path = os.path.join("Képek", "cars", f"car_{vehicle_id}_{file.filename}")
    with open(file_path, "wb") as buffer: shutil.copyfileobj(file.file, buffer)
    rel_path = f"/Képek/cars/car_{vehicle_id}_{file.filename}"
    car.car_image = rel_path
    db.commit()
    return {"status": "success", "image_path": rel_path}

@app.post("/api/vehicle/add")
def add_new_vehicle(vehicle: VehicleCreate, db: Session = Depends(get_db)):
    try:
        val_plate = vehicle.license_plate.strip().upper()
        if not re.match(r"^([A-Z]{3}-?\d{3}|[A-Z]{2}-?[A-Z]{2}-?\d{3})$", val_plate):
            raise HTTPException(status_code=400, detail="Érvénytelen rendszám formátum! (Pl. ABC-123 vagy AA-AA-123)")
        vehicle.license_plate = val_plate

        cleaned_lease = re.sub(r'[^\d]', '', str(vehicle.lease_amount))
        if not cleaned_lease or not str(vehicle.lease_amount).strip().isdigit() or int(cleaned_lease) < 0:
            raise HTTPException(status_code=400, detail="A bérleti díj csak pozitív egész szám lehet!")
        vehicle.lease_amount = str(int(cleaned_lease))

        cleaned_mileage = re.sub(r'[^\d]', '', str(vehicle.mileage))
        if not cleaned_mileage or int(cleaned_mileage) < 0:
            raise HTTPException(status_code=400, detail="A kilométeróra állása csak pozitív egész szám lehet!")
        vehicle.mileage = cleaned_mileage

        new_car = DBVehicle(**vehicle.model_dump())
        db.add(new_car)
        db.commit()
        db.refresh(new_car)
        
        # Előzmény létrehozása: az új autó bejövetele megváltoztatta a flotta összértékét 0-ról a bérleti díjára
        if new_car.lease_amount:
            history_entry = DBLeaseHistory(
                vehicle_id=new_car.id,
                amount="0",
                created_at=datetime.now().strftime("%Y.%m.%d %H:%M")
            )
            db.add(history_entry)
            db.commit()
            
        return {"status": "success", "id": new_car.id}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/vehicle/delete/{vehicle_id}")
def delete_vehicle(vehicle_id: int, db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car: raise HTTPException(status_code=404)
    
    deleted_history = DBDeletedVehicleHistory(
        license_plate=car.license_plate, brand=car.brand, model=car.model,
        deleted_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    db.add(deleted_history)
    
    # Törlés logolása: az eddigi értékét kimentjük előzményként, mintha a jelenlegi (archív) állapota lenne a 0
    if car.lease_amount:
        history_entry = DBLeaseHistory(
            vehicle_id=car.id,
            amount=car.lease_amount,
            created_at=datetime.now().strftime("%Y.%m.%d %H:%M")
        )
        db.add(history_entry)
    
    car.is_archived = True
    car.archived_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    if car.driver_id:
        car.driver_id = None
        
    db.commit()
    return {"status": "success"}

@app.get("/api/vehicle/history/list")
def get_vehicle_history_list(db: Session = Depends(get_db)):
    history = db.query(DBDeletedVehicleHistory).order_by(DBDeletedVehicleHistory.id.desc()).all()
    return [{"id": h.id, "license_plate": h.license_plate, "brand": h.brand, "model": h.model, "deleted_at": h.deleted_at} for h in history]

@app.get("/api/vehicle/specs/{vehicle_id}")
def get_vehicle_specs(vehicle_id: int, db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car: raise HTTPException(status_code=404)
    return {
        "color": car.color, "interior": car.interior or "Add meg!", 
        "wheels": car.wheels or "Add meg!", "headlights": car.headlights or "Add meg!",
        "extras": [e.strip() for e in car.extras.split(",")] if car.extras else ["Add meg!"]
    }

@app.get("/api/filters")
def get_filters(db: Session = Depends(get_db)):
    return {
        "brands": [r[0] for r in db.query(DBVehicle.brand).filter(DBVehicle.is_archived == False).distinct().all() if r[0]],
        "models": [r[0] for r in db.query(DBVehicle.model).filter(DBVehicle.is_archived == False).distinct().all() if r[0]],
        "trims": [r[0] for r in db.query(DBVehicle.trim).filter(DBVehicle.is_archived == False).distinct().all() if r[0]],
        "engines": [r[0] for r in db.query(DBVehicle.engine).filter(DBVehicle.is_archived == False).distinct().all() if r[0]],
        "fuel_types": [r[0] for r in db.query(DBVehicle.fuel_type).filter(DBVehicle.is_archived == False).distinct().all() if r[0]],
        "years": [r[0] for r in db.query(DBVehicle.year).filter(DBVehicle.is_archived == False).distinct().all() if r[0]]
    }

@app.get("/api/driver/list")
def get_driver_list(db: Session = Depends(get_db)):
    drivers = db.query(DBDriver).all()
    result = []
    for d in drivers:
        v_names = [f"{v.brand} {v.model}" for v in d.vehicles] if d.vehicles else []
        v_plates = [v.license_plate for v in d.vehicles] if d.vehicles else []
        
        v_name_str = ", ".join(v_names) if v_names else "Nincs autó hozzárendelve"
        v_plate_str = ", ".join(v_plates) if v_plates else "-"
        first_v = d.vehicles[0] if d.vehicles else None
        
        result.append({
            "id": d.id,
            "name": d.name,
            "position": d.position or "Add meg!",
            "handover_date": d.handover_date or "-",
            "private_use": d.private_use,
            "profile_image": d.profile_image or "Képek/driver_placeholder.png",
            "vehicle_names": v_name_str,
            "license_plates": v_plate_str,
            "vehicle_ids": [v.id for v in d.vehicles] if d.vehicles else [],
            "vehicle_name": v_name_str,
            "license_plate": v_plate_str,
            "vehicle_id": first_v.id if first_v else None,
            "brand": first_v.brand if first_v else "",
            "model": first_v.model if first_v else ""
        })
    return result

@app.get("/api/vehicle/unassigned")
def get_unassigned_vehicles(db: Session = Depends(get_db)):
    vehicles = db.query(DBVehicle).filter(DBVehicle.driver_id.is_(None), DBVehicle.is_archived == False).all()
    return [{"id": v.id, "display_name": f"{v.brand} {v.model} ({v.license_plate})"} for v in vehicles]

@app.get("/api/vehicle/unassigned-for-driver/{driver_id}")
def get_unassigned_vehicles_for_driver(driver_id: int, db: Session = Depends(get_db)):
    vehicles = db.query(DBVehicle).filter((DBVehicle.driver_id.is_(None)) | (DBVehicle.driver_id == driver_id), DBVehicle.is_archived == False).all()
    return [{"id": v.id, "display_name": f"{v.brand} {v.model} ({v.license_plate})"} for v in vehicles]

@app.post("/api/driver/add")
def add_new_driver(driver: DriverCreate, db: Session = Depends(get_db)):
    new_driver = DBDriver(
        name=driver.name, 
        position=driver.position, 
        handover_date=datetime.now().strftime("%Y.%m.%d") if driver.vehicle_ids else None, 
        private_use=driver.private_use
    )
    db.add(new_driver)
    db.commit()
    db.refresh(new_driver)

    added_plates = []
    if driver.vehicle_ids:
        vehicles_to_assign = db.query(DBVehicle).filter(DBVehicle.id.in_(driver.vehicle_ids)).all()
        for v in vehicles_to_assign:
            v.driver_id = new_driver.id
            added_plates.append(v.license_plate)
        db.commit()

    details_text = f"Pozíció: {driver.position}"
    if added_plates:
        details_text += f" | Hozzáadott autó(k) rendszáma: {', '.join(added_plates)}"

    history = DBDriverHistory(
        driver_name=driver.name, 
        action="Sofőr rögzítve", 
        details=details_text, 
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    db.add(history)
    db.commit()
    return {"status": "success"}

@app.put("/api/driver/update/{driver_id}")
def update_driver_details(driver_id: int, data: DriverFullUpdate, db: Session = Depends(get_db)):
    driver = db.query(DBDriver).filter(DBDriver.id == driver_id).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Sofőr nem található!")

    old_vehicle_ids = {v.id for v in driver.vehicles}
    new_vehicle_ids = set(data.vehicle_ids or [])

    added_ids = new_vehicle_ids - old_vehicle_ids
    removed_ids = old_vehicle_ids - new_vehicle_ids

    added_plates = [v.license_plate for v in db.query(DBVehicle).filter(DBVehicle.id.in_(added_ids)).all()] if added_ids else []
    removed_plates = [v.license_plate for v in db.query(DBVehicle).filter(DBVehicle.id.in_(removed_ids)).all()] if removed_ids else []

    driver.name = data.name
    driver.position = data.position
    
    db.query(DBVehicle).filter(DBVehicle.driver_id == driver_id).update({DBVehicle.driver_id: None}, synchronize_session=False)

    if data.vehicle_ids:
        db.query(DBVehicle).filter(DBVehicle.id.in_(data.vehicle_ids)).update(
            {DBVehicle.driver_id: driver_id}, synchronize_session=False
        )
        driver.handover_date = datetime.now().strftime("%Y.%m.%d")
    else:
        driver.handover_date = None

    change_details = []
    if added_plates:
        change_details.append(f"Hozzáadott autó(k): {', '.join(added_plates)}")
    if removed_plates:
        change_details.append(f"Lekerült autó(k): {', '.join(removed_plates)}")
    
    details_str = f"Név: {data.name}, Pozíció: {data.position}"
    if change_details:
        details_str += " | " + " | ".join(change_details)

    history = DBDriverHistory(
        driver_name=driver.name,
        action="Sofőr módosítva",
        details=details_str,
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    db.add(history)
    db.commit()
    return {"status": "success"}

@app.delete("/api/driver/delete/{driver_id}")
def delete_driver(driver_id: int, db: Session = Depends(get_db)):
    driver = db.query(DBDriver).filter(DBDriver.id == driver_id).first()
    if not driver: raise HTTPException(status_code=404)
    driver_name = driver.name
    
    removed_plates = [v.license_plate for v in driver.vehicles] if driver.vehicles else []
    db.query(DBVehicle).filter(DBVehicle.driver_id == driver_id).update({DBVehicle.driver_id: None}, synchronize_session=False)
    db.delete(driver)
    
    details_str = "Törölve az adatbázisból"
    if removed_plates:
        details_str += f" | Elvett autók rendszáma: {', '.join(removed_plates)}"

    history = DBDriverHistory(
        driver_name=driver_name, 
        action="Sofőr törölve", 
        details=details_str, 
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    db.add(history)
    db.commit()
    return {"status": "success"}

@app.get("/api/driver/history/list")
def get_driver_history(db: Session = Depends(get_db)):
    history = db.query(DBDriverHistory).order_by(DBDriverHistory.id.desc()).all()
    return [{"id": h.id, "driver_name": h.driver_name, "action": h.action, "details": h.details, "created_at": h.created_at} for h in history]

@app.put("/api/driver/update-private/{driver_id}")
def update_driver_private(driver_id: int, data: DriverUpdate, db: Session = Depends(get_db)):
    driver = db.query(DBDriver).filter(DBDriver.id == driver_id).first()
    if not driver: raise HTTPException(status_code=404)
    driver.private_use = data.private_use
    db.commit()
    return {"status": "success"}

@app.post("/api/driver/upload-photo/{driver_id}")
async def upload_driver_photo(driver_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    driver = db.query(DBDriver).filter(DBDriver.id == driver_id).first()
    if not driver: raise HTTPException(status_code=404)
    file_path = os.path.join("Képek", "drivers", f"driver_{driver_id}_{file.filename}")
    with open(file_path, "wb") as buffer: shutil.copyfileobj(file.file, buffer)
    rel_path = f"/Képek/drivers/driver_{driver_id}_{file.filename}"
    driver.profile_image = rel_path
    db.commit()
    return {"status": "success", "photo_path": rel_path}

@app.get("/api/driver/{driver_id}/documents")
def get_driver_documents(driver_id: int, db: Session = Depends(get_db)):
    docs = db.query(DBDriverDocument).filter(DBDriverDocument.driver_id == driver_id).all()
    return [{"id": d.id, "custom_name": d.custom_name, "filename": d.filename, "file_path": d.file_path, "uploaded_at": d.uploaded_at} for d in docs]

@app.post("/api/driver/{driver_id}/documents")
async def upload_driver_document(driver_id: int, custom_name: str = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    driver = db.query(DBDriver).filter(DBDriver.id == driver_id).first()
    if not driver: raise HTTPException(status_code=404)
    folder = os.path.join("Dokumentumok", "drivers", str(driver_id))
    os.makedirs(folder, exist_ok=True)
    file_path = os.path.join(folder, file.filename)
    with open(file_path, "wb") as buffer: shutil.copyfileobj(file.file, buffer)
    rel_path = f"/Dokumentumok/drivers/{driver_id}/{file.filename}"
    new_doc = DBDriverDocument(driver_id=driver_id, custom_name=custom_name, filename=file.filename, file_path=rel_path, uploaded_at=datetime.now().strftime("%Y-%m-%d %H:%M"))
    db.add(new_doc)
    db.commit()
    return {"status": "success"}

@app.delete("/api/driver/document/{doc_id}")
def delete_driver_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(DBDriverDocument).filter(DBDriverDocument.id == doc_id).first()
    if not doc: raise HTTPException(status_code=404)
    if os.path.exists('.' + doc.file_path): os.remove('.' + doc.file_path)
    db.delete(doc)
    db.commit()
    return {"status": "success"}

@app.get("/api/vehicle/{vehicle_id}/maintenance")
def get_maintenance_records(vehicle_id: int, db: Session = Depends(get_db)):
    records = db.query(DBMaintenanceRecord).filter(DBMaintenanceRecord.vehicle_id == vehicle_id).all()
    return [{"id": r.id, "custom_name": r.custom_name, "filename": r.filename, "file_path": r.file_path, "uploaded_at": r.uploaded_at} for r in records]

@app.post("/api/vehicle/{vehicle_id}/maintenance")
async def upload_maintenance_record(vehicle_id: int, custom_name: str = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car: raise HTTPException(status_code=404)
    folder = os.path.join("Dokumentumok", "maintenance", str(vehicle_id))
    os.makedirs(folder, exist_ok=True)
    file_path = os.path.join(folder, file.filename)
    with open(file_path, "wb") as buffer: shutil.copyfileobj(file.file, buffer)
    rel_path = f"/Dokumentumok/maintenance/{vehicle_id}/{file.filename}"
    new_record = DBMaintenanceRecord(vehicle_id=vehicle_id, custom_name=custom_name, filename=file.filename, file_path=rel_path, uploaded_at=datetime.now().strftime("%Y-%m-%d %H:%M"))
    db.add(new_record)
    db.commit()
    return {"status": "success"}

@app.delete("/api/maintenance/{record_id}")
def delete_maintenance_record(record_id: int, db: Session = Depends(get_db)):
    record = db.query(DBMaintenanceRecord).filter(DBMaintenanceRecord.id == record_id).first()
    if not record: raise HTTPException(status_code=404)
    if os.path.exists('.' + record.file_path): os.remove('.' + record.file_path)
    db.delete(record)
    db.commit()
    return {"status": "success"}

@app.get("/api/vehicle/{vehicle_id}/comments")
def get_vehicle_comments(vehicle_id: int, db: Session = Depends(get_db)):
    comments = db.query(DBVehicleComment).filter(DBVehicleComment.vehicle_id == vehicle_id).order_by(DBVehicleComment.id.desc()).all()
    return [{"id": c.id, "text": c.comment_text, "created_at": c.created_at} for c in comments]

@app.post("/api/vehicle/{vehicle_id}/comments")
def add_vehicle_comment(vehicle_id: int, data: CommentCreate, db: Session = Depends(get_db)):
    car = db.query(DBVehicle).filter(DBVehicle.id == vehicle_id).first()
    if not car: raise HTTPException(status_code=404)
    if not data.text.strip(): raise HTTPException(status_code=400)
    new_comment = DBVehicleComment(vehicle_id=vehicle_id, comment_text=data.text.strip(), created_at=datetime.now().strftime("%Y-%m-%d %H:%M"))
    db.add(new_comment)
    db.commit()
    return {"status": "success"}

@app.delete("/api/comment/{comment_id}")
def delete_vehicle_comment(comment_id: int, db: Session = Depends(get_db)):
    comment = db.query(DBVehicleComment).filter(DBVehicleComment.id == comment_id).first()
    if not comment: raise HTTPException(status_code=404)
    db.delete(comment)
    db.commit()
    return {"status": "success"}
import os
from typing import List

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File,
    Form
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from .database import engine, get_db
from . import models, schemas, auth

# =========================
# APP SETUP
# =========================

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# DATABASE
# =========================

models.Base.metadata.create_all(bind=engine)

# =========================
# STATIC FILES
# =========================

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOAD_DIR = os.path.join(STATIC_DIR, "uploads")

os.makedirs(UPLOAD_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")

# =========================
# AUTH ROUTES
# =========================

@app.post("/register", response_model=schemas.UserOut)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.email == user.email).first():
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    hashed_password = auth.get_password_hash(user.password)

    new_user = models.User(
        name=user.name,
        email=user.email,
        hashed_password=hashed_password,
        role=user.role
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.post("/login", response_model=schemas.Token)
def login(data: schemas.UserLogin, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(
        models.User.email == data.email
    ).first()

    if not user or not auth.verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    token = auth.create_access_token(
        data={"user_id": user.id, "role": user.role}
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user.role
    }

# =========================
# PROPERTY ROUTES
# =========================

@app.post("/properties", response_model=schemas.PropertyOut)
def add_property(
    title: str = Form(...),
    location: str = Form(...),
    price: int = Form(...),
    property_type: str = Form(...),
    description: str = Form(""),
    image: UploadFile = File(None),
    db: Session = Depends(get_db),
    user=Depends(auth.get_current_user)
):
    if user.role != "seller":
        raise HTTPException(status_code=403, detail="Only sellers can add property")

    image_path = None
    if image:
        filename = f"{user.id}_{image.filename}"
        filepath = os.path.join(UPLOAD_DIR, filename)
        with open(filepath, "wb") as f:
            f.write(image.file.read())
        image_path = f"uploads/{filename}"

    prop = models.Property(
        title=title,
        location=location,
        price=price,
        property_type=property_type,
        description=description,
        image=image_path,
        owner_id=user.id
    )

    db.add(prop)
    db.commit()
    db.refresh(prop)
    return prop


@app.get("/properties", response_model=List[schemas.PropertyOut])
def all_properties(db: Session = Depends(get_db)):
    return db.query(models.Property).all()


@app.get("/properties/{property_id}", response_model=schemas.PropertyOut)
def get_property(property_id: int, db: Session = Depends(get_db)):
    prop = db.query(models.Property).filter(
        models.Property.id == property_id
    ).first()

    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    return prop


@app.put("/properties/{property_id}", response_model=schemas.PropertyOut)
def edit_property(
    property_id: int,
    data: schemas.PropertyUpdate,
    db: Session = Depends(get_db),
    user=Depends(auth.get_current_user)
):
    prop = db.query(models.Property).filter(
        models.Property.id == property_id
    ).first()

    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")

    if prop.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    for key, value in data.dict(exclude_unset=True).items():
        setattr(prop, key, value)

    db.commit()
    db.refresh(prop)
    return prop


@app.delete("/properties/{property_id}")
def delete_property(
    property_id: int,
    db: Session = Depends(get_db),
    user=Depends(auth.get_current_user)
):
    prop = db.query(models.Property).filter(
        models.Property.id == property_id
    ).first()

    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")

    if prop.owner_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Not allowed")

    db.delete(prop)
    db.commit()
    return {"detail": "Property deleted"}

@app.get("/my_properties", response_model=List[schemas.PropertyOut])
def my_properties(
    db: Session = Depends(get_db),
    user=Depends(auth.get_current_user)
):
    if user.role != "seller":
        raise HTTPException(status_code=403)

    return db.query(models.Property).filter(
        models.Property.owner_id == user.id
    ).all()

# =========================
# ADMIN ROUTES
# =========================

@app.get("/admin/users", response_model=List[schemas.UserOut])
def admin_users(
    db: Session = Depends(get_db),
    user=Depends(auth.get_current_user)
):
    if user.role != "admin":
        raise HTTPException(status_code=403)

    return db.query(models.User).all()


@app.delete("/admin/users/{user_id}")
def admin_delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    user=Depends(auth.get_current_user)
):
    if user.role != "admin":
        raise HTTPException(status_code=403)

    target = db.query(models.User).filter(
        models.User.id == user_id
    ).first()

    if not target:
        raise HTTPException(status_code=404)

    db.delete(target)
    db.commit()
    return {"detail": "User deleted"}

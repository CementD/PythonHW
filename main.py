from fastapi import FastAPI
import uvicorn

from routers import auth, resources, bookings

app = FastAPI(
    title="Smart Booking Platform API",
    version="1.0.0",
)

app.include_router(auth.router)
app.include_router(resources.router)
app.include_router(bookings.router)

@app.get("/")
def root():
    return {
        "message": "Welcome to Smart Booking Platform API!"
    }
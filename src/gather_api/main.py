from fastapi import FastAPI

app = FastAPI(title="Gather API", description="REST API for managing church ministries and events", version="1.0.0")

@app.get("/health")
def health_check():
    return {"status": "healthy"}
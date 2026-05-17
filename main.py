from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from typing import List

import models, schemas, database, scraper
from database import engine, SessionLocal

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Toph Balloon Tracker")
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def read_root():
    return RedirectResponse(url="/static/index.html")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Problems cache per segment
problems_cache = {}

@app.get("/config")
def get_config():
    return {"segments": scraper.SEGMENTS}

@app.post("/poll")
def force_poll(segment: str = None, db: Session = Depends(get_db)):
    segs = [s for s in scraper.SEGMENTS if s["key"] == segment] if segment else scraper.SEGMENTS
    total = 0

    for seg in segs:
        data = scraper.fetch_standings(seg["key"])
        problems_cache[seg["key"]] = data["problems"]

        for p in data["participants"]:
            handle = p["handle"]
            for label, prob_id in p["solved"].items():
                existing = db.query(models.BalloonTask).filter(
                    models.BalloonTask.handle == handle,
                    models.BalloonTask.problem_name == label,
                    models.BalloonTask.segment == seg["key"]
                ).first()

                if not existing:
                    new_task = models.BalloonTask(
                        submission_id=f"{seg['key']}_{handle}_{prob_id}",
                        handle=handle,
                        problem_name=label,
                        segment=seg["key"]
                    )
                    db.add(new_task)
                    db.commit()

        total += len(data["participants"])

    return {"message": "Poll complete", "total_participants": total}

@app.get("/standings")
def get_standings(segment: str, db: Session = Depends(get_db)):
    problems = problems_cache.get(segment, [])
    tasks = db.query(models.BalloonTask).filter(
        models.BalloonTask.segment == segment
    ).all()

    participants = {}
    for task in tasks:
        if task.handle not in participants:
            participants[task.handle] = {}
        participants[task.handle][task.problem_name] = {
            "id": task.id,
            "status": task.status,
        }

    return {"problems": problems, "participants": participants}

@app.post("/tasks/{task_id}/done")
def complete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(models.BalloonTask).filter(models.BalloonTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = "done"
    db.commit()
    return {"message": "Task completed", "task_id": task.id}

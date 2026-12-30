import os
import time
from contextlib import asynccontextmanager

import psycopg2
from fastapi import Depends, FastAPI
from pydantic import BaseModel

VERSION = "1.0"


class NoteIn(BaseModel):
    text: str


class PgStore:
    """Работи с PostgreSQL. Настройките идват от променливи на средата."""

    def _connect(self):
        return psycopg2.connect(
            host=os.environ["DB_HOST"],
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
        )

    def init(self):
        for _ in range(30):
            try:
                conn = self._connect()
                break
            except psycopg2.OperationalError:
                time.sleep(2)
        else:
            raise RuntimeError("Базата данни не е достъпна")
        try:
            with conn, conn.cursor() as cur:
                cur.execute(
                    "CREATE TABLE IF NOT EXISTS notes "
                    "(id SERIAL PRIMARY KEY, text TEXT NOT NULL)"
                )
        finally:
            conn.close()

    def add(self, text):
        conn = self._connect()
        try:
            with conn, conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO notes (text) VALUES (%s) RETURNING id", (text,)
                )
                return {"id": cur.fetchone()[0], "text": text}
        finally:
            conn.close()

    def list(self):
        conn = self._connect()
        try:
            with conn, conn.cursor() as cur:
                cur.execute("SELECT id, text FROM notes ORDER BY id")
                return [{"id": r[0], "text": r[1]} for r in cur.fetchall()]
        finally:
            conn.close()


def get_store():
    return PgStore()


@asynccontextmanager
async def lifespan(app):
    PgStore().init()
    yield


app = FastAPI(title="Notes API", lifespan=lifespan)


@app.get("/")
def root():
    return {"message": "Hello from Notes API", "version": VERSION}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/notes")
def list_notes(store=Depends(get_store)):
    return store.list()


@app.post("/notes", status_code=201)
def add_note(note: NoteIn, store=Depends(get_store)):
    return store.add(note.text)

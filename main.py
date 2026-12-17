import os
import secrets
from typing import Optional


from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel

from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

DATABASE_URL = "sqlite:///./livros.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

app = FastAPI(
    title="API de Livros",
    description="API para gerencias catálogo de livros",
    version="1.0.0",
    contact={"name":"Antony Mendes", "email":"antonymcypriano@gmail.com"}
)

security = HTTPBasic()


MEU_USUARIO = "admin"
MINHA_SENHA = "admin"


meus_livros = {}

class LivroDB(Base):
    __tablename__ = "livros"

    id_livro = Column(Integer, primary_key=True, index=True)
    nome_livro = Column(String, index=True, nullable=False)
    autor_livro = Column(String, index=True, nullable=False)
    ano_livro = Column(Integer, nullable=False)

class Livro(BaseModel):
    nome_livro: str
    autor_livro: str
    ano_livro: int

    def model_dump(self):
        return {
            "nome_livro": self.nome_livro,
            "autor_livro": self.autor_livro,
            "ano_livro": self.ano_livro
        }

Base.metadata.create_all(bind=engine)

def sessao_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def autenticar_meu_usuario(
    credentials: HTTPBasicCredentials = Depends(security),
) -> str:
    
    is_username_correct = secrets.compare_digest(
        credentials.username.encode("utf-8"), MEU_USUARIO.encode("utf-8")
    )
    is_password_correct = secrets.compare_digest(
        credentials.password.encode("utf-8"), MINHA_SENHA.encode("utf-8")
    )

    
    if not (is_username_correct and is_password_correct):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,  
            detail="Usuário ou senha incorretos",
            headers={"WWW-Authenticate": "Basic"},
        )

    return credentials.username




@app.get("/Livros")
def get_livros(page: int = 1, limit: int = 10, db: Session = Depends(sessao_db),
               usuario: str = Depends(autenticar_meu_usuario)):
    if page < 1 or limit < 1:
        raise HTTPException(status_code=400, detail="Page ou limit estão com valores inválidos!!!")

    livros = db.query(LivroDB).offset((page - 1) * limit).limit(limit).all()

    if not livros:
        return {"message": "Não existe nenhum livro!!"}

    total_livros = db.query(LivroDB).count()

    return {
        "page": page,
        "limit": limit,
        "total": total_livros,
        "livros": [{"id": livro.id_livro, "nome_livro": livro.nome_livro,
                    "autor_livro": livro.autor_livro, "ano_livro": livro.ano_livro} for livro in livros],
    }


@app.post("/adiciona")
def post_livros(livro: Livro, db: Session = Depends(sessao_db), usuario: str = Depends(autenticar_meu_usuario)):
    db_livro = db.query(LivroDB).filter(LivroDB.nome_livro == livro.nome_livro, LivroDB.autor_livro == livro.autor_livro).first()
    if db_livro:
        raise HTTPException(status_code=400, detail="Esse livro já existe")
    
    novo_livro = LivroDB(nome_livro=livro.nome_livro, autor_livro=livro.autor_livro, ano_livro=livro.ano_livro)
    db.add(novo_livro)
    db.commit()
    db.refresh(novo_livro)
    
    return {"message": "O livro foi adicionado", "id_livro": novo_livro.id_livro}


@app.put("/atualiza/{id_livro}")
def put_livros(id_livro: int, livro: Livro, db: Session = Depends(sessao_db), usuario: str = Depends(autenticar_meu_usuario)):
    db_livro = db.query(LivroDB).filter(LivroDB.id_livro == id_livro).first()
    if not db_livro:
        raise HTTPException(status_code=404, detail="Esse livro não foi encontrado")
    
    db_livro.nome_livro = livro.nome_livro
    db_livro.autor_livro = livro.autor_livro
    db_livro.ano_livro = livro.ano_livro
    
    db.commit()
    db.refresh(db_livro)
    
    return {"message": "O livro foi atualizado", "id_livro": db_livro.id_livro}

@app.delete("/deletar/{id_livro}")
def delete_livro(id_livro: int, db: Session = Depends(sessao_db), usuario: str = Depends(autenticar_meu_usuario)):
    db_livro = db.query(LivroDB).filter(LivroDB.id_livro == id_livro).first()
    if not db_livro:
        raise HTTPException(status_code=404, detail="Esse livro não foi encontrado")
    
    db.delete(db_livro)
    db.commit()
    
    return {"message": "O livro foi deletado", "id_livro": id_livro}

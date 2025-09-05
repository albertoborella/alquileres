from sqlmodel import SQLModel, create_engine, Session

sqlite_file_name = "database.db"
url_sqlite = f"sqlite:///{sqlite_file_name}"

connect_args = {"check_same_thread": False}
engine = create_engine(url_sqlite, connect_args=connect_args)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session


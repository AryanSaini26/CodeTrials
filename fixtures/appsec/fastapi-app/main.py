from fastapi import Depends, FastAPI

app = FastAPI()


def current_user():
    ...


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/users/{user_id}/documents/{doc_id}")
def get_document(user_id: int, doc_id: int, user=Depends(current_user)):
    # IDOR: missing authz check on doc_id
    return load_document(doc_id)


@app.post("/admin/users")
def create_user(user=Depends(current_user)):
    return {"created": True}

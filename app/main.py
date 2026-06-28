from fastapi import FastAPI


app = FastAPI(title="Dev Profile Unifier")


@app.get("/")
def root() -> dict[str, str]:
	return {"message": "Running"}


@app.get("/health")
def health() -> dict[str, str]:
	return {"status": "healthy"}

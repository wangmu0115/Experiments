from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()




@app.get("/items")
async def get_items(
    q: Annotated[
        str | None, Query(min_length=3, max_length=50, pattern=r"fixedquery$")
    ] = None,
):
    pass

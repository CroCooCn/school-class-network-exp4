from enum import Enum

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates


class Unit(str, Enum):
    celsius = "C"
    fahrenheit = "F"
    kelvin = "K"


UNIT_NAMES = {
    Unit.celsius: "摄氏度",
    Unit.fahrenheit: "华氏度",
    Unit.kelvin: "开尔文",
}

DEFAULT_FORM = {"value": "", "from_unit": Unit.celsius, "to_unit": Unit.fahrenheit}

app = FastAPI(title="温度单位转换工具")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

history: list[dict] = []


def convert_temperature(value: float, from_unit: Unit, to_unit: Unit) -> float:
    if from_unit == Unit.fahrenheit:
        celsius = (value - 32) * 5 / 9
    elif from_unit == Unit.kelvin:
        celsius = value - 273.15
    else:
        celsius = value

    if to_unit == Unit.fahrenheit:
        return celsius * 9 / 5 + 32
    if to_unit == Unit.kelvin:
        return celsius + 273.15
    return celsius


def validate_temperature(value: float, from_unit: Unit) -> str | None:
    limits = {
        Unit.celsius: (-273.15, "-273.15 °C"),
        Unit.fahrenheit: (-459.67, "-459.67 °F"),
        Unit.kelvin: (0, "0 K"),
    }
    minimum, label = limits[from_unit]
    if value < minimum:
        return f"{UNIT_NAMES[from_unit]}温度不能低于 {label}。"
    return None


def add_history(record: dict) -> None:
    history.insert(0, record)
    del history[5:]


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "units": Unit,
            "unit_names": UNIT_NAMES,
            "history": history,
            "form": DEFAULT_FORM,
        },
    )


@app.post("/convert", response_class=HTMLResponse)
async def convert(
    request: Request,
    value: float = Form(...),
    from_unit: Unit = Form(...),
    to_unit: Unit = Form(...),
) -> HTMLResponse:
    form = {"value": value, "from_unit": from_unit, "to_unit": to_unit}
    error = validate_temperature(value, from_unit)
    result = None

    if error is None:
        result = {
            "input": value,
            "from_unit": from_unit,
            "from_name": UNIT_NAMES[from_unit],
            "output": round(convert_temperature(value, from_unit, to_unit), 2),
            "to_unit": to_unit,
            "to_name": UNIT_NAMES[to_unit],
        }
        add_history(result)

    return templates.TemplateResponse(
        "convert.html",
        {
            "request": request,
            "units": Unit,
            "unit_names": UNIT_NAMES,
            "history": history,
            "result": result,
            "error": error,
            "form": form,
        },
    )

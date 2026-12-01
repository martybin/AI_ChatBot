from .calculator import *
from .datetime_tool import get_current_time
from .weather import get_weather

TOOLS = [
    add, subtract, multiply, divide,
    power, square_root, factorial, logarithm,
    sine, cosine, tangent, arcsine,
    arccosine, arctangent, hyperbolic_sine, hyperbolic_cosine,
    hyperbolic_tangent, hyperbolic_arcsine, hyperbolic_arccosine,
    hyperbolic_arctangent, integrate, differentiate, evaluate_expression,
    solve_equation, get_current_time, get_weather
]

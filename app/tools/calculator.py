import math
import sympy as sp
from langchain.tools import tool
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)


TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

LOCALS = {
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "cot": sp.cot,
    "sec": sp.sec,
    "csc": sp.csc,
    "asin": sp.asin,
    "acos": sp.acos,
    "atan": sp.atan,
    "sinh": sp.sinh,
    "cosh": sp.cosh,
    "tanh": sp.tanh,
    "sqrt": sp.sqrt,
    "log": sp.log,
    "ln": sp.log,
    "exp": sp.exp,
    "Abs": sp.Abs,
    "abs": sp.Abs,
    "factorial": sp.factorial,
    "pi": sp.pi,
    "e": sp.E,
    "E": sp.E,
    "oo": sp.oo,
    "inf": sp.oo,
    "I": sp.I,
}


def parse_math(expression: str):
    cleaned = (expression or "").strip()
    if not cleaned:
        raise ValueError("Expression is empty.")

    try:
        return parse_expr(
            cleaned,
            local_dict=LOCALS,
            transformations=TRANSFORMATIONS,
            evaluate=True,
        )
    except Exception as exc:
        raise ValueError(
            f"Could not parse expression: {expression}"
        ) from exc


def parse_equation(equation: str):
    cleaned = (equation or "").strip()
    if not cleaned:
        raise ValueError("Equation is empty.")

    if cleaned.count("=") == 1:
        left, right = cleaned.split("=", 1)
        return sp.Eq(parse_math(left), parse_math(right))

    if "=" in cleaned:
        raise ValueError("Equation must contain at most one '='.")

    return parse_math(cleaned)


def format_result(value) -> str:
    return str(value)


@tool
def add(a: float, b: float) -> float:
    """Add two numbers and return the result."""
    return a + b


@tool
def subtract(a: float, b: float) -> float:
    """Subtract two numbers and return the result."""
    return a - b


@tool
def divide(a: float, b: float) -> float:
    """Divide two numbers and return the result."""
    if b == 0:
        raise ValueError("Cannot divide by zero.")
    return a / b


@tool
def multiply(a: float, b: float) -> float:
    """Multiply two numbers and return the result."""
    return a * b


@tool
def power(a: float, b: float) -> float:
    """Raise a to the power of b and return the result."""
    return a ** b


@tool
def square_root(a: float) -> float:
    """Return the square root of a number."""
    if a < 0:
        raise ValueError("Cannot take the square root of a negative number.")
    return a ** 0.5


@tool
def factorial(n: int) -> int:
    """Return the factorial of a number."""
    if n < 0:
        raise ValueError("Cannot take the factorial of a negative number.")
    return int(math.factorial(n))


@tool
def evaluate_expression(expression: str) -> str:
    """Evaluate or simplify a mathematical expression and return an exact result."""
    result = sp.simplify(parse_math(expression))
    return format_result(result)


@tool
def simplify_expression(expression: str) -> str:
    """Simplify a mathematical expression."""
    return format_result(sp.simplify(parse_math(expression)))


@tool
def expand_expression(expression: str) -> str:
    """Expand a mathematical expression."""
    return format_result(sp.expand(parse_math(expression)))


@tool
def factor_expression(expression: str) -> str:
    """Factor a mathematical expression."""
    return format_result(sp.factor(parse_math(expression)))


@tool
def differentiate(function: str, variable: str) -> str:
    """Return the derivative of a function with respect to a variable."""
    symbol = sp.symbols(variable)
    derivative = sp.diff(parse_math(function), symbol)
    return format_result(derivative)


@tool
def integrate(function: str, variable: str) -> str:
    """Return the indefinite integral of a function with respect to a variable."""
    symbol = sp.symbols(variable)
    integral = sp.integrate(parse_math(function), symbol)
    return format_result(integral)


@tool
def definite_integrate(
    function: str,
    variable: str,
    lower: str,
    upper: str
) -> str:
    """Return the definite integral of a function over the given bounds."""
    symbol = sp.symbols(variable)
    integral = sp.integrate(
        parse_math(function),
        (symbol, parse_math(lower), parse_math(upper))
    )
    return format_result(integral)


@tool
def limit_expression(
    function: str,
    variable: str,
    point: str
) -> str:
    """Return the limit of a function as the variable approaches a point."""
    symbol = sp.symbols(variable)
    result = sp.limit(
        parse_math(function),
        symbol,
        parse_math(point)
    )
    return format_result(result)


@tool
def solve_equation(equation: str, variable: str) -> str:
    """Solve an equation for a given variable and return the solution."""
    symbol = sp.symbols(variable)
    solutions = sp.solve(parse_equation(equation), symbol)
    return format_result(solutions)


@tool
def solve_system(equations: str, variables: str) -> str:
    """Solve a system of equations. Separate equations with ';' and variables with ','."""
    equation_list = [
        parse_equation(part)
        for part in equations.split(";")
        if part.strip()
    ]
    variable_list = [
        sp.symbols(part.strip())
        for part in variables.split(",")
        if part.strip()
    ]

    if not equation_list or not variable_list:
        raise ValueError("Equations and variables are required.")

    solutions = sp.solve(
        equation_list,
        variable_list,
        dict=True
    )
    return format_result(solutions)

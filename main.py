import ast
import math
import operator
import re

from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.widget import Widget


OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def safe_calculate(expression):
    """Evaluate only numeric constants and basic arithmetic operators."""
    tree = ast.parse(expression, mode="eval")

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            left, right = visit(node.left), visit(node.right)
            return OPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
            return OPS[type(node.op)](visit(node.operand))
        raise ValueError("Invalid expression")

    result = visit(tree)
    if not math.isfinite(float(result)):
        raise ValueError("Result out of range")
    return result


def pretty_number(value):
    if isinstance(value, float):
        if not math.isfinite(value):
            return "Error"
        if value.is_integer():
            value = int(value)
        else:
            return f"{value:,.10g}"
    return f"{value:,}"


class CalculatorApp(App):
    def build(self):
        self.title = "My Calculator"
        self.expression = ""
        self.just_calculated = False

        Window.clearcolor = (0.055, 0.067, 0.09, 1)

        root = BoxLayout(
            orientation="vertical",
            padding=[dp(16), dp(18), dp(16), dp(16)],
            spacing=dp(14),
        )

        header = BoxLayout(size_hint_y=None, height=dp(42))
        brand = Label(
            text="[b]CALCULATOR[/b]",
            markup=True,
            font_size=sp(18),
            color=(0.72, 0.79, 0.9, 1),
            halign="left",
            valign="middle",
        )
        brand.bind(size=lambda obj, size: setattr(obj, "text_size", size))
        header.add_widget(brand)
        root.add_widget(header)

        display = BoxLayout(
            orientation="vertical",
            size_hint_y=0.30,
            padding=[dp(8), dp(12)],
            spacing=dp(8),
        )

        self.expression_label = Label(
            text="",
            font_size=sp(23),
            color=(0.57, 0.64, 0.75, 1),
            halign="right",
            valign="bottom",
            shorten=True,
            shorten_from="left",
        )
        self.expression_label.bind(
            size=lambda obj, size: setattr(obj, "text_size", size)
        )

        self.result_label = Label(
            text="0",
            font_size=sp(42),
            bold=True,
            color=(0.96, 0.97, 1, 1),
            halign="right",
            valign="top",
            shorten=True,
            shorten_from="left",
        )
        self.result_label.bind(
            size=lambda obj, size: setattr(obj, "text_size", size)
        )

        display.add_widget(self.expression_label)
        display.add_widget(self.result_label)
        root.add_widget(display)

        keys = [
            ("AC", "DEL", "%", "÷"),
            ("7", "8", "9", "×"),
            ("4", "5", "6", "−"),
            ("1", "2", "3", "+"),
            ("±", "0", ".", "="),
        ]

        grid = GridLayout(
            cols=4,
            spacing=dp(10),
            size_hint_y=0.70,
        )

        for row in keys:
            for key in row:
                btn = Button(
                    text=key,
                    font_size=sp(23),
                    bold=True,
                    color=(0.96, 0.97, 1, 1),
                    background_normal="",
                    background_down="",
                    background_color=self.button_color(key),
                )
                btn.bind(on_release=lambda instance, value=key: self.press(value))
                grid.add_widget(btn)

        root.add_widget(grid)
        return root

    def button_color(self, key):
        if key == "=":
            return (0.05, 0.61, 0.46, 1)
        if key == "AC":
            return (0.72, 0.20, 0.24, 1)
        if key in ("DEL", "%", "÷", "×", "−", "+", "±"):
            return (0.17, 0.23, 0.32, 1)
        return (0.105, 0.135, 0.19, 1)

    def display_expression(self):
        shown = self.expression.replace("*", "×").replace("/", "÷").replace("-", "−")
        self.expression_label.text = shown

        if not self.expression:
            self.result_label.text = "0"
            return

        try:
            result = safe_calculate(self.expression)
            self.result_label.text = pretty_number(result)
        except ZeroDivisionError:
            self.result_label.text = "Cannot divide by zero"
        except Exception:
            self.result_label.text = ""

    def append_value(self, value):
        if self.just_calculated and (value.isdigit() or value == "."):
            self.expression = ""
        self.just_calculated = False

        if value in "+-*/":
            if not self.expression:
                if value == "-":
                    self.expression = "-"
                return
            if self.expression[-1] in "+-*/":
                self.expression = self.expression[:-1] + value
            else:
                self.expression += value
            return

        if value == ".":
            last = re.split(r"[+\-*/]", self.expression)[-1]
            if "." in last:
                return
            if not last:
                self.expression += "0"
        self.expression += value

    def apply_percent(self):
        # Convert the last numeric operand to a percentage.
        match = re.search(r"(\d+(?:\.\d*)?|\.\d+)$", self.expression)
        if not match:
            return
        start, end = match.span()
        number = float(match.group(1)) / 100
        self.expression = self.expression[:start] + str(number) + self.expression[end:]
        self.just_calculated = False

    def toggle_sign(self):
        match = re.search(r"(\d+(?:\.\d*)?|\.\d+)$", self.expression)
        if not match:
            if not self.expression:
                self.expression = "-"
            return
        start, end = match.span()
        if start > 0 and self.expression[start - 1] == "-":
            self.expression = self.expression[:start - 1] + match.group(1)
        else:
            self.expression = self.expression[:start] + "-" + match.group(1)
        self.just_calculated = False

    def press(self, key):
        if key == "AC":
            self.expression = ""
            self.just_calculated = False
        elif key == "DEL":
            self.expression = self.expression[:-1]
            self.just_calculated = False
        elif key == "%":
            self.apply_percent()
        elif key == "±":
            self.toggle_sign()
        elif key == "=":
            try:
                result = safe_calculate(self.expression)
                self.expression = str(result)
                self.just_calculated = True
            except ZeroDivisionError:
                self.result_label.text = "Cannot divide by zero"
                return
            except Exception:
                self.result_label.text = "Invalid expression"
                return
        else:
            symbols = {"×": "*", "÷": "/", "−": "-"}
            self.append_value(symbols.get(key, key))

        self.display_expression()


if __name__ == "__main__":
    CalculatorApp().run()

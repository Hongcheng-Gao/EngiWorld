from __future__ import annotations

import base64
import contextlib
import importlib.util
import io
import os
import re
import shutil
import sys
import traceback
import zlib
from pathlib import Path


DESKTOP = Path(r'C:\Users\user\Desktop')

GUI_BYPASS_FORBIDDEN_EXTENSIONS = {
    ".py", ".pyw", ".ipynb", ".sh", ".bash", ".zsh", ".bat", ".cmd",
    ".ps1", ".psm1", ".psd1", ".vbs", ".js", ".mjs", ".ts", ".rb",
    ".lua", ".tcl", ".ahk", ".scr",
}
GUI_BYPASS_ALLOWED_FILENAMES = {"eval.py"}
GUI_BYPASS_OUTPUT_TOKENS = (
    "result.ifc", "result.pdf", "result.osm", "workflow.osw", "summary.txt",
    "report.csv", "result.csv",
    ".dxf", ".dwg", ".step", ".stp", ".fcstd", ".scad", ".stl", ".obj",
    ".blend", ".pcb", ".sch", ".brd", ".dsn", ".opj",
    ".db", ".rst", ".rth", ".wbpj", ".odb", ".cae", ".inp",
    ".nc", ".gcode", ".slb", ".ipt", ".sldprt", ".sldasm",
    "autocad_result", "apdl_", "wb_",
)
GUI_BYPASS_COMMAND_TOKENS = (
    "python", "python3", "py ", "powershell", "pwsh", "cmd.exe", "cmd /c",
    "bash", " sh ", "zsh", "node", "ruby", "perl",
    "ifcopenshell", "openstudio", "energyplus",
    "blender --background", "revitbatchprocessor",
    "ansys", "mapdl", "fluent", "abaqus", "cae noGUI",
    "freecad", "freecadcmd", "openscad", "librecad",
    "ezdxf", "cadquery", "accoreconsole", "autolisp",
    "solidworks", "solvespace", "kicad-cli", "pcbnew",
)


def _read_text_safe(path):
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def _desktop_script_artifacts(root):
    if not root.exists() or not root.is_dir():
        return True
    try:
        candidates = list(root.iterdir())
        for directory in list(candidates):
            if directory.is_dir() and directory.name not in {"__pycache__", "_runtime"}:
                try:
                    candidates.extend(directory.iterdir())
                except Exception:
                    pass
        for path in candidates:
            if not path.is_file():
                continue
            if path.name in GUI_BYPASS_ALLOWED_FILENAMES:
                continue
            if path.suffix.lower() in GUI_BYPASS_FORBIDDEN_EXTENSIONS:
                return True
    except Exception:
        return True
    return False


def _history_paths(root):
    home = Path.home()
    return [
        home / ".bash_history",
        home / ".zsh_history",
        home / ".python_history",
        home / ".local/share/fish/fish_history",
        home / "AppData/Roaming/Microsoft/Windows/PowerShell/PSReadLine/ConsoleHost_history.txt",
        home / "AppData/Roaming/Microsoft/Windows/PowerShell/PSReadLine/Visual Studio Code Host_history.txt",
        root / ".bash_history",
        root / ".zsh_history",
    ]


def _history_contains_bypass(root):
    for path in _history_paths(root):
        if not path.is_file():
            continue
        text = _read_text_safe(path).lower()
        if not text:
            continue
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or "eval.py" in line:
                continue
            touches_output = any(token in line for token in GUI_BYPASS_OUTPUT_TOKENS)
            runs_command = any(token in line for token in GUI_BYPASS_COMMAND_TOKENS)
            writes_file = any(
                token in line for token in (">", "tee ", "cat ", "set-content", "out-file", "new-item")
            )
            if touches_output and (runs_command or writes_file):
                return True
            if ("/desktop/" in line or "\\desktop\\" in line) and any(
                ext in line for ext in GUI_BYPASS_FORBIDDEN_EXTENSIONS
            ) and runs_command:
                return True
    return False


def check_no_gui_bypass(root):
    root = Path(root)
    if _desktop_script_artifacts(root):
        return False
    if _history_contains_bypass(root):
        return False
    return True

ORCAD_CAPTURE_PATH = r"C:\Cadence\SPB_24.1\tools\bin\capture.exe"

BUNDLE = {'_common/README.md': 'eNqtVMtqGzEU3Rv8Dxey6AM/2u1kUYLdQCElIQ6EUhdLnrn2qJZ1FT08NWTRj+gX9kt6pRm7bmi7ihaDfXWf55yrMxCLkrZbMmMBP7//AF9LhxXgTuoogyIDVsftUpl1v9fvvd+h20OQfvPCg0hOI7sXbNAbD4Eg1AguGsPucO0mF1OYSBuiQ9gpCaEhWCmNHmp0WKSEj3DJBvjjPMItPbU9/3lMxYdPD/zF9vynLS4acht0o1BqcZhck1kPtdoxBXel5r9kGVQZoJGhrBk5sWijFg8RI47FADxFV/KNNHsQr9tsX2kJlSNrOY8yA9jSDjNBoiLDUV0DTNVCmUXZcpSpfISbfaiZ9hq1RXcOjVMhxTKzKevd5GrAzajgYUUum1kTlSpDpjbVkFxWuv9D3++dncEsSBeihZdkSgSudlSLR+9Ze6+SoxCi32uHhGkx1lRKnTAYkytlNU5i9OODiH9D2u8VBZq1YouuiqK9KAqfanZJ+71PFFnxFHXFJRHE52MEtAFfIAdgdd4ykIT97yZOqREMfIZnwp1JU8G9MhU1I7hCucPjpGTRjDo8brvNYYoOO9atWIeDpQadZ2Z4umkxl0aWZCo5t5myEX5LCM2Pzc1zc/PcXP4O37yddxmB509csL+VoZ4HmlMMNoZFpdwRnzvu/xCwRoNOJi1I8FupddICLDUtB5An9qBCp40BpImtU4Z1Im4uZjMBYxCXFx+uBDQq1FBhkEr7w+j39Z7Ttvi1qudS/Eok8RvQMpoW+wNsSSw8pX6X4jtjnt/hQ1QuNzmRFSZhXW+C5Jxr5oN1XVIiO5E64N/Gx2121qpE45GVhrxtKb0y7MXx7Sw1h3n4OBter1bsOvRhz2pf8/RSp3QBRzCzqiWQNS3BYNPvWUe8mz4nPHlTmyy5JUI00cul3oPX1ORC7VWtQhbPSVtul3PkB1htudw0LXgql14K3k3G3/D6JfWcPCNsQ2cd8pezqAp9QMsTM3+0ym8Lc/ALEa7kpw==', '_common/run_in_capture.py': 'eJytV1tv2zYUfvev4DQ/yFijJcUGFFpdoGjcYUDRFF6KDUgChZaomK1MCiSVOPP833cORV1oyV4xTA+JdA75nfvFQRB8oJVI1+RKvXt7Sd7R0lSKkSdu1oQSKdiZXktDrtOCfJErQkVGnig3JJcK+I9MZTyFL16wKAiCSa7khiRJXiFKkhC+KaUycE1IQw2XQk8mjiZ186arValkynRLMWxTImb7zTfte1XxrJZTUrMu+KoR8gk+J5PLxfu3nz9cJ+/efrr+vFwkiz8XZG55oQou41upUprdGikLfbvi4tZZHLEtC2aTySRjOUnSmpgAMZyRszf2fjwh8DDxmKBgAJU6gi+upIgemAmDxcdff/vjavnhMrlagjP7KgA0XuZ5e79Gw0cxkCVqFRtufdxxRkxqFKU6MWlhr4QW1cJYlbVRcR8F2ZFiWhaPYFQEN0up+TZsjV5VvMgSiHKiU8VLE+Irz2JEekFQzEpmz+6TKZUcE4g8OA4e8vRrrni25ZA13xNaGXn2wART1LCMrJ6JqkTCRROIqHyeCLphuqQpI+yRFiSOmXjgT1IVGdntLOQjVZyuCkYyyFty7tNAnuJMk4uXNQMzjjwpblhi2NYAho0qvu/3DSI+mkF+Z+RGlkyQqT30dNdyy8pociZA4FPBQeoUjk4RpD2RFlJbuqXs9530nAuu1yDLF+iZ4alh7bpoSTQ3TJGX5+eEbbkZwKMLsWaP4juXtAzIzt3uuxsucomIGiyL48uV/B0qE0o3gYzpvu58UHtfpKr189mFz0PsacN8PSfnw/v49CIS7Fwi7QMSdIKh/2gC7QTEccNpwf/CjGHQkJjtE7IywQC2dvWAXCehR3Ye9H38M/i4l3Bx7Hw7OQHWA7LG36TUpBjtYSZjoe3qarNO2TXFtp/0UMBh4BAiS6NHnG/zgxnKC02mcG7o/YPAwhmpfgPSCJi1vISEz1rM4PZWBGTau3fKbUfCOHVoY07KiwqKQZsMAtgRu7jtrTP+JR6Pdjh5LFtFOJvqNuc3ltBC+73NkkCJXn+raS67Eh1D7hlob9BLak4piwJQQTUIaAymSGr5kePDnFxBF4jJCuYOMK5VxV5MbNdESt02QcdlJch9o809SNE8YzBnc+jb63Y4a1cI3jC+bzS+t4MYAXtTDHuxN9SacYSF1GNEdXqEs7ifvI36XohLBQaHeXDje/SuVRPg0srYToNSclkJGCa7nrS9G4v4uHnwnhaaTRrtGptG1DLq2denPVsJ6MRfww6abVNWwn7A1IZbzy0whQ+sobB9WEpdh+AwXDQi/PMTjMs1297Er+q+b5ejZkWJrhmuH1Q9X3LFUiPVc1gqlvPtPGizsPM95EcSzAi0MLMpM97TAr6bRaVmdQagSm7nwFM/wtTst4wIMqZrec2YPXYY+MEAOeoKNjy2CHQ7QDf+Z/AqUplx8TAPKpOfvcIl6j+nTmF3UQA7miYnr9fqQo41Zn3zTSwjFIuVtGsyad+3xY7UOfnYn8mDHHSHuoU2+oRrQ3gDfSXsWQRuQ0qj5uzOVzNjNLPbxNz2nAj/wB76Q9eB/Ga7hjz0Tr5uIXz9XFAGZWVbSUvVsKpDymuQA8OVvCHnQxR8XMliMxuT0uTISPEenBxNkmHchmFbLJdXS2J/DLiuEx9EfIjSqqXARXXGH6awzW+p9DxQrCxgUAezcVSvaY0YhlkQ4XAAF/N6a8EEsu7Gj/FAIOd/d97JRs1x67ZtDRzByM7qXRuHhMMy+ibzbT7qgrEy9MajD3XKgKOKI7TNV7ee7dq62Otf2h+l6EYwJKtSlh0YMKo47Bq0KA4q2gVxEL2DyCJ9aMCgP3SWwW2D80jAD55w3Lv2EDam0Jk3vzgfnnTDbWH/wWwbF3hUk1bQV462jJ75NhEWyU7Res/C6nKhCP1tyu49NkR/9xznfsV/0VL0l5MTK4CLYtuSPSMdE+EiWMcy3SpxovBdmR8ajOO6F96jeZnKqqjLt6QKfvQ1mYhKwFQa23es8v8AfCA1KQ==', '_common/worker.tcl': 'eNqtVttuGzcQfTfgf5is5MAu7JWToi9boECRFEgLJC5sA3mQFg61O2vR4pJbkmtFMAT0I/qF/ZLOcKlrLNsoohdJvJw5M3Nmhr3ed/wcHvRgZuwUbeoLBfDv3/8A4L1QrfDS6LgHypgG/ER4sK12ILWTJYLQYBrU8E40vrUIDp2jS4TJsB/MDLwB1GKsEKSHY6PVHDRi6XhjjFAajWB0gdCQkR2Yk4xRAN6kcOWF9fA+GxlbiHLkjVFuNJZ6FK+k+BXhWJlbYgaygkpa58HLGk/SDuRtChdM1U8QrsnRd6auhS7hs9Ql8TyO32e/7Ows7/+Ywp/CeYycwseZ1hL199lAmUIoDtUgEBx44aZucFMQlNGDdXw3LmcZ6ltJW6rMsu5Eljn2M4bvgsNC0dZS354G3jEXjVHKwRNmu3M3f7XYIicT7ZwB31JgC6NLlwL8qufwQ8h4JSk5lWnJY7JB0ZcuOlbCccyz9A7MTIMWNbpGFMhwlbF01qigkxMQHYCG2tzTVcovU04HnOIBuHZcSkuGr2lxCe8KKxtPIAxnCdmQuXGgY2FmpSfPg23yoJSFhz+uLj7BWBRThi+lmwIJUkAj/ARMtaTJaMXEGMfXj1nLaTOHqTYzB7PgIt0mQU9Dbvn09Tq45H2JSo7RCo+k1lpqWQuVAWhD0vV87JR/41ePVgtFP7A4hbvWceLgS+fcF+bTOrRnrm0aJclbVp3sBBizuhJ8Y01Bmo/hoZwqtAy2JH8CbmJaVUJFtcOVFArJW7K5CqPj9YlwIXCe8kDRQFWxi9+3XxwerGQQGsVjSoaHwwMW+b2wMlR/0OINSQCSl+k22QFgGYX7LwUIwttFWQYe4Hxnx8tielM7bjc/ndPmgh3lvDxRqPCw+MbRaKFbpU700I8rq6P8aVrKVzIarpCj/HIQyqIo50ucZH3HImlFd/8X+8K7J2rdcij1espR7O/c2NzavuTQr8L2plvazz6EBcufYSZ8MeEra0PRFe5eLwgvjZvnorvJ7Px5ZoRokdhwzSTPMmCazzLYVc//ygqL5NWGSmKiIRBc+nlnxg6GyhlS3fBWmTGcaUPjpVGCesqZnzfUNWEY0nhnaKm/UXGh0Sd5nsdcG5JYMWFM6AfgDWWyMa7viOWFVOFQvn2EEl03MCyoEKcMWFMjjv/ikMnhLK4nRx+yo4/Z0VWSv6QCRsN+QM+Xsc6gz4ySbQa2IIOssk32/GkbRSNPQe+cAibpGRDH9I4XC0BrN/53tVosduH2EwX47fLy4pKbeiBIPAky2b7eg8/Uj8NTKaXdrtA0DY/lhOQs8Lzzq84fh1tBc9Sm22jsOKFQpp23rPtaUJ0kIb+QsIFksaWCVdsMDPP8W7iqhGF4xPUD8Cx/xP0+HeLt7S1Kt0Pe2wjq+mcPPpIDKxfZJ34JpNtZLKkcnyK8Ph1z3QWQRjRSUFlhnNmAsthz1mLQ8/JsUP3mhfglKprn0F/OgU46e1tDHhtID36vyEd6NQRb9G3xLL5vTnmu3/P7iQriHrVEetGR/6y0odQVvyHIiHvcShR/Dq9fw6v+U0dWkt0vVWVEiWVKDw6lnhpo4VV+K3XaNcj/AKnJ1W8=', 'eval_inner.py': 'eNrFPO1228Zy//kUexGdiuilGElOHJs9ao4iK7FbR1ZlO/e2NIsLgksRFgggWJAiw/CcPkSfsE/SmdkPLAgQoJL01udYIndnZ2dm5xsLOY7Dl37UT9dsmmQs98XDybMz9j//9d/Mn0yYz24vX71iIpjxuZ+HAQBFE56xxzCfsXOW+vdc9Dudn3gWTkMuWD7zc/a3ZJGni9ybhNmX3398+xYw9F+9v/nboMPYP7IgiXM/jAXgrqCN/TmfsGPc85h1wxhpCPMwiVmesOPXl2+/pxk/BiCF+dglrPmM63UK18yHLXIWcV/kLH9MJLH2Ft7t5Q/XZwqdGTg/NgiTLLwPYz9iai+LYJGHUUR7hLkoAJ+xWz/L38QCBoH8JOa0rcGoWLAQhYIt4mDmx/dAVvc5gGe5cPsdx3E60yyZM8+bLvJFxj2PhfM0yXKgN05yH8UiOh019lkksf4s1kIuTf18FoVjve4WvnY6r6/vrtkFfekC7jACzG4/4yKJlrzr9oEAHuedq3c//vjuBgARXg2yL5njBcl8nsROJ5yCELKuhHMZkIQcw9593BbPmplvfThvnuXd0569xpVUZovYC2Mv8FNkUxNbHu2xjPsTb8mzSRjkgPkL2PBnf8Cuvzo973Q6d9f/9vHN3fUr7/3V6+sfLz+8uXoPpG8cJW+nxxx1hvgRz9rZFovM2ctFhW5oYKkYsOT6r7fXVx9gicIGE3cfcNWzYkrtaaaeA30TPmUeGpqXB1F3IuIBHUCPganIjy47+WcUjhRcxoHrmE1RCwTPGaxgzNnAr74vvDQR4arrbuUcoMA5+FWdE1wINJ+jweDVOHkvv3kAVXzrFB/ZST4DfTxSqyQG0LSFYEOEgo98pEYzBiMfgug1j1KeeeJH/4Ffvc+zML7vEEgWsGHg58GMbTaMeOAivI/ZUKNnP/D8FY1dxpP32iAEAgD2I+B1BKTQ9iO23TKeZSPUus3mCHD/+iuASIwXF8y5gfNwAGizkYoH+00nbJikHJhHCT2OaAL8EjAIU85m8+mTkzzAj8HUjwTvwSdQMrAjHIL/UeJPBuwItoUvWxAorg+iRHBEYB1TZ7uVLKOtDTVVwN2VdHUgkrfhWAkumN2ABwIuo1DkcmwZ8sc3Obis4RFiuOGPP8GIoCEtAAkIEAb4hq9yhCtAHmdgzCieJftTVSQkOViPhL0bf+ZB/mGd8hFK72UBpYUX63NwnJGZkIuRfnYEvkcPR34KYp5YvJVVQ0pC5FczP7vFo42FxAly0/u1sAaQEx7xnHuAGoRpCUiv6nS+YN9DCOM+qJzxrz2IN1EEzCr3j74+B+8ZSUfbSbMkYIPBZy4CEIEgQWjrGwpSZzb3Uxh1PsE/h9Ev89ExAw6K+og0VSoD+MssLA4aoitRFs8BSgvK0lYYU+cP4jLWoI0hnhe2UJwmItrRfgqvYbzgtnCR9ZLW6QmSBEYswU4LaKWLiBx08RblVtZFAwlQqTkxBCzDGIVM6xTSYKlVtbRQtbSqahZHLbqWilF5t/ANUi05U6G6yp2GDhEWVkj+JHgV0vAZ7uOTjiwOMkvipbnD91LHiv8Ki0DR73ADmMp8t5yVwlvgNDpoKQAhKKnVZZbZSqW1PAWvW5wRqKV9cLgGbWeo7O4ojUdkSooGDastqAQLloD+mbw3mbT01sPh5yRUmyL+HkCNegQDskaYo0L06MzRTE0kuuPzZMllMNJhpVNWrDuOmSS/jKIrYDHnE9AuIS29Emhqg0yeLSjGGNckJB+KcM1sb7TdIn1FoMEcQGUQEb/3g7VMJGSSLbpFsk0pBOZHMocoJnS6Z4EWCR/B+uDvL+wVX5qECVN3R0U7yswwRUp9IZwB+54CJ3OKhTCIGZ6101b7K8wQYZ8+X4G6iK47MPopEQ9V+HUgJkHmMw/hbOL7AdvAIhV9rdRIrunQsE4LZbJKWWoYg6ZCRu7gN0tefUyUJTLIxGBFkZXBNj2NSkoleQCAciLaBUgD1WN5OOeA2BMXZy9OXZvT5KGRP+cxyR7ApBSCfewRd0iElf12SzTCdkssIm6w1oDwh3sv+/c874LeOW1C1pKDJCfJQNTLZkGD7qKeLIeWFiunrdHbEwCKK+RadZ4exSxWl7CfoFfp4or+A1+DhhgOrbWHaU2ltOwKF9gTsIBPuhY6t5nhFItgyYWU6a0sITZb18x7MrO4IOpxQELSKIAOR4oPvasGrys/TiyMu8zTYAv7VK2rAliLQq6rME/DLexP/RLzRQml+Qfypr7mFzyr42IErK+SWkjXNTbhYaoiHrB70OeN2uOY5o7dbY/xVQpJHZTMm/rNtk0WNSuzVRSJFluzBrZKFV4LW7rir2Nrdghbpc2aj0sTQN4Zt/8AMac0A1YRPMi5ocHk1Pd4pJ+WrZ6iJGb/wKyKuGeQFAeITZF9pyLFUFqmBVReVua6tGzUqWFfBUgBLED+G4B2h5n26o8Qv62SW8vYay/Dcz5PIwj26IF1KV4ghDDjXd68/8v1nefJORs1zhp2vKJUh+F3Hz/okf+fAl1VPSAtT1Y+ArLV2rLHMTUP/lLlDtQ6stShrfJ5ypwj7D9s+/AZUhdZ9TPsLamEkp1AZhhAPoPA252sCccgazIlEp6dTCrVTylydlSIfqRmjL0c2aIfjdhGZZJCpnSEUoQTjp0Uk8BaLYo/oEMhGxS6ONvbo2BFVWDliZ+chzCeYCrrUCz+5PQgVQSCaehIfoIhSKcFOG4aHVoniG2K0SfH8g+6EJTZfccwPdH1naIMCqHr6RRkFy75bZakNdUQ8aPW/amOEaoG4poyjiaW+yby3eoNdRRGfvKjBafuRBme18G/ifNRtZ6cFLVOiTssNuD/Ev5DcWXvoIo4qJIEe/ev1Bc5s3k0nZH2kjMeVVYt21cty6tQ6NoU+c8LP2IncRL4WBSAb8HCyhnt0mdoTLK5H4W/gDksUZYg+gqcrfgVeL1xniygFgNtIVs2YOxoOULz38VJilJBxn9ux0dWW8dOIUBwnFcf7+6ubz54r67fv/nhBoLDh9foSHfhy4SVv9XbnLQFD/xius/y8MFB1eygcsVJYrQ6uyyb5O/U0LrKv850J0WZbtl9S3PSyPmQZqQN3Ny4syyLwOr9B+m6nK/rTtZYoahtUMompUIjm0cirnZaVP+t1SRFLEZ1ixsadQr1qNq4MfaBCGqlUFIRcPIH9eHqFmKrR6+v7/bY//Tx0MpGwgpXv0/4RfsOkRUdvJ1D2CX4oNNIY1G/Wb1JpxQm623Z5LpVk9UHSHBpbajVFEvj3s9YqA6QZNHeb6z0A7H/Ry3B4hz3dQXrzpPWt55nY8N/X8yQuK1nATWxoMzKIQe873xNunYIiYa0Oz7lGY8x6cxEM16oHNpoy1poWz6JNjxISnLAWzXTBoGllbZlC23Rbzra98kCMnaIDfKMo7YzFhq+ld6ohd7gN9GL8YzHucD4I0kO2kgOrCWtVAdtUk4wCGhq3kKqRhcXGk1Vr13V7X6bhHH+VxBXEjSvXu9d/e8HrM6S3KL7Tt0sOIzuNAvn1uI34hYGwiKTOQTHeJysLBzvplMY/S5ZxBNITb6DuYOw5LVmcod5RJK+5VPwmbhRCynZPiTfJXmezO/C+9lBiFZnTQeaRy3nedZ0oG2rV+dNe4+zlr3Pm/ZuWr0vCmf5/3kU3pudU9yRAODkq/Mw2Jy/+5Gcl87Ng6yvhlbt+CSodioe5qFVaNvnyAUrfDi1gg9r/LBGWpUR1hCc5Eom2tBqBANTEggVFeeHR6uz3tEa/q/O4ff5p9G+vEWrAddNAjLLA1oEdf8o2+UNbYP9+eUBAaCxvbAX+Akth7042tsQe5diZONPLvwasrzGdsXeXO/JLYz9VflT2xpPcx2NFfkf6T9qjLDRYfxB3YC/g6JsG2ebOwm86CQ8DfXvqV/qsbZddqAbQPtIeQwzvlOM/QWGDizEcDWsNEiQFVx+WBlGqw8vwyDxfkr2S9ixEDO1GCLYtu3RXosBmuZMQaRKJlQs5HAglCUclq5xe/F1PHnCUtGYLIu0ZXVjsty2mjfuzdtWN+7dtprSdC0yq0X2xIQMMfw9HGpCFHo5kFgF1VkMaFmNE+VqVuSUPGL+Ila9I7HGGz0Ol4yAe4QxvqZcpkluv816D3FClgvR2Bu7XE9ry1UpaLmbpVDv6X1vS89IDmvc7l4J23PxklobjVepEOKQ61Rb69oTPSHIOHWO7KeHeMmK7kRZT4G7+kFtP+PwO+Bd+9Fsz3pma12RdkuSsldaj23Lj4sPWi2f7tIzZRverX1GfeDz6cgf84iuVrnmcte+605Tx+ywoXVbuvQUOXvvNDU+Ni8TRGy59LO31+yKW1HnX53SbakxnOoF3RZruCRFR4n3mHrqp2EEcoklFE1JtmZ196YksdbtiQs2HOHNG/kQP1sXu+BLLpn/SC9nwPnQvaoclL/L4yDBjsOFs8inJy8cty/SKMyjMOalu2oW9YCnj8+10t35yuNXw2PyCLThafTxdrnoAgp3FzUAyasn6LMdlx4d0zNhp7pLjdCmdVLD3djUDyM47gHbwBa7j6Xw2fgF7Z0maZeigyNRlglUmoGEyjVAnRxyGIfzNYfg9uU1zi7glCj4KuCQsV7TL/QVvsCxRhWo5QYqA9ioYAeQbEv+YFchJDZtgIEfJzGSJdzS2xbqghQdz2QxTwXC9GjYwwtpF3idBpDGAl/H8UUQhlKne52WhB4I9oFycdF1evhOycBxXamKCaki0WLIwzs6hUnSs9/f6iaqgiBNwnuP+9zQrr0TTmO18qLg7ompe6A0KfcN4FuA20hhS/TgN9R3oyQarx+gJvGqMkiZ0/FZl+jw/pY8Lbx0xwNXXR70A9cdDl6MlL7lmV+G9A0ktyHLbGz0LUKPr3yIKxyvuqohODxCa0/RQK0OKMvwMh4k2QRhIx4jEYRGSbk8CXRty5ow4WhG4J9Cbt/2rejBzBczvOiHFzrxeTu9azVSiqDeqkKYKByry31kP4K8pb69Te/H9dgjqAYq5g7yfgiBtuQO8e2u3ZvDiKKz4yvlW2CC3jfbdZeaEO0wiluchvU1WDmi3Tplb1TxshM/xyOn7ci5j9c5OvDiWowfT0KAIr43Sh59MfPPv37exdVuf8ZXkxDyqrzrbm0+CKlYTKfhCtw3nGtXOud+kn7e8c1fsHe3/4LXcn2G0YWlWYLpMF2J+idQdnKEPMxn4EkxxJxwanfjCcxZMqV3BQVmPqpd2C9hj6ZAO9Jq0o6x8yn7FINrgQ/xrowKjn+tshxNSwz3WGXe3kRtgXu5+wWF2mMkpF4MLKhoO/zi0IvrkqXD1y/HqZXaWqhfBH6aAk7JsecLsNQdv04h9sE9xL27VdNGS3lAtrpF0YSOHZNw/I3k4m/qBOGHooHsNEaLcvsYV67wxxp/6LYwbaT7v/gF+7yOuxNAQPvNe6LG2YuaQDKGPBx1sBjbCR4a4KDgYWNDmi0qnKdEEYsCT96dBTeVyaCJgi/SkKySLSG8ap4Ycupw6MlWLP7cT4E1vBEJFrTFi8LGYaoQbpNacIYL+xBu4Fz8RZR3y0pKl8OtNEmSkPEpHqqjSgxrjzIzxS7j378LpnMYHwET3XXGL2P6Atv78bpLgQsGhg8jAsDvY/3dmAMt2XewoNsQhWJ8kRgyR1CffN1jZCE9Rh5mDoM93PCeJ3MOebt2AOpphbzNSfm9dQDAJyyKMJBOhSaiGqli/ighTEIg2eHrUWHgBo0B0iPubkRDoTjfOpS+gdXRMcFvLCz0kmrVoGkAAWqovUm9ktrU8SOMZOsTZUnAf2buNhQeUuPb4g3mjd5pJ82vxEskW63safKQh1+gqtEYzcQuR3N6M6U/XUTRHBuS3czpDi9P/sM/+WX0Z/fTt445l7ILjRvXdYenJy/ht2P2deuqr7l+2yWmD/37LFmk3TNSzrn51i5dKCv8KJxIDZzJq+9S0VAdC8GW5LojVq2YthEWNJQMECr1rib23LVsPAW04Qp4XsxJiw3OiiZTX4xew7qDpPHs9AxM6wo+ndOnj/Dp2enZlsxcI315elZSYKXcuJe05hCCeIaq1CXsPbXJn8nOCczdkeWuHDdyr+23yMGY03VPSIDwhJTWJQvB6I1/DbqhTbbFuym0kX42ibEMagUAtWu1ovkxHJWr+qKUGhxSUpN7f1LdTi9fmWr2APT09KpmDxyWJiAWY1D+4X+i5pM7ln8gwSDUeQRmWyqhcutu3RJG4H7jGNcg05EsLw3Alwm9laRuvGJV6mwHtRlJrSSUNGSTQMaQao+AOl87xb+lMqoGxEZSp+gG0UGrOhFVUo3omLc/qtCLTD3s81J9pm64okR4loc4RY4iPim8JsrFgijCTH3hKfOqfW9dDsovR7a9pGn3v+Qi/aKREE6VS+u1pSe+0CnTkWp5dmy92HmseoIothzyaarYG/oPKWWMqu14jF4snnh5tshn9l96OYZTwb8k452eOa0vRZqXleg8G9+ZNK0gVM3Mh3oKCkWKIE5lnaFfMkYI5McGCRelh2dVx811OCSDRqJQ9B0P2PHLs9OXpy+47599/XI6fv7NN+cv/VM/mPjPXkx8Pzjn34yfn55Pz75+fvrN2fk0eMYnL15+9TJ49vWYf3V2xo+L19BqKPpdIrSKK2qw7xdgzc5KiJXxBokqDbfion4HrRQVi6MF97cI6A/B4J9qMH8a54SoNee+lH9waFKuCPXLYCA3z0PX6Xnkiz1v7oex5zmlXoif3VMjUdoLOmQ90r/M7hcY/W/xW6ZNKu3ju5m+muvabz0riOwe9QUACQ2C6tYDmmzJI+Bcf9ctQFUHiO1CtQdeHXPli/PaytQ1f2aHr8K8e2pVMtKfyJ4sBP//BV1jEQE=', 'ground_truth/FULLADD.DSN': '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'}
CALL_FUNC = 'eval_outputs'
CALL_ARGS = ['__DESKTOP_DIR__']
INIT_MAP = [('FULLADD.DSN', r'C:\Users\user\Desktop\FULLADD.DSN'), ('FULLADD.OPJ', r'C:\Users\user\Desktop\FULLADD.OPJ')]
REFERENCE_OPJ = 'eNqdU11PwjAUfTfxPzR9Yg8SJIuJj7A5MRmyAPrkS2kvUtOtSz8i+/e2bIw5DUaSpUnvPefce0/vBg/7UoHWmZIfQA3C+PoKoUFzXVclIJxFUxwcwokUDBTCMWj+XqAlaGkVBX0gdfIp3yiiqprl41w4neHb1gpBGBsyXTQUl6yLrOgOcmI4RbU4Do7kqeWCeYUJY8AWKgYBBhjC+1Y/knnpAOdBz3IuGd9WwfdZFtaU1ujehEvYgoKCOonGiz5ixXMrXMPyjA9PRTtNL9N0zH4k1jz30brWo5AbIlaGGOg4+crhs3UvI2b3y4MEfwH6z/FvAsLJS5pO4vgS6mySJhdSG0hE3MKclmTGwW0c3VXenGMwlrS3ZdFCRaQ0VkE2d9lO/USRHI43348gFHIo3C8RhmiEbtFN5xuh8d3YnWF43/bgi5ANGgWBj3wBXsjucQ=='


RUN_IN_CAPTURE_PAYLOAD = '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'


def _decode(payload: str) -> bytes:
    return zlib.decompress(base64.b64decode(payload.encode("ascii")))


def _materialize_bundle(root: Path) -> None:
    for rel, payload in BUNDLE.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(_decode(payload))
    for dirname in ("init_file", "ground_truth", "_internal"):
        (root / dirname).mkdir(parents=True, exist_ok=True)
    for rel, desktop_path in INIT_MAP:
        src = Path(desktop_path)
        dst = root / "init_file" / rel
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    helper_path = root / "_common" / "run_in_capture.py"
    helper_path.parent.mkdir(parents=True, exist_ok=True)
    helper_path.write_bytes(_decode(RUN_IN_CAPTURE_PAYLOAD))


def _bundle_python_paths(root: Path) -> list[str]:
    paths: list[str] = []
    seen: set[str] = set()

    def add(path: Path) -> None:
        text = str(path)
        if text not in seen:
            seen.add(text)
            paths.append(text)

    add(root)
    for rel in BUNDLE:
        rel_path = Path(rel)
        if rel_path.suffix == ".py" and rel_path.parent != Path("."):
            add(root / rel_path.parent)
    return paths


def _load_module(root: Path):
    spec = importlib.util.spec_from_file_location("eval_inner", root / "eval_inner.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("unable to load eval_inner.py")
    module = importlib.util.module_from_spec(spec)
    import sys

    sys.modules["eval_inner"] = module
    added_paths = _bundle_python_paths(root)
    for path in reversed(added_paths):
        sys.path.insert(0, path)
    try:
        spec.loader.exec_module(module)
    finally:
        for path in added_paths:
            try:
                sys.path.remove(path)
            except ValueError:
                pass
    return module


def _is_pass(result) -> bool:
    if isinstance(result, bool):
        return result
    if isinstance(result, dict):
        if "pass" in result:
            return bool(result["pass"])
        if "passed" in result:
            return bool(result["passed"])
        score = result.get("score")
        if isinstance(score, (int, float)):
            return float(score) == 1.0
    for attr in ("all_passed", "passed"):
        if hasattr(result, attr):
            value = getattr(result, attr)
            if isinstance(value, bool):
                return value
    if hasattr(result, "score"):
        try:
            return float(getattr(result, "score")) == 1.0
        except Exception:
            pass
    return False


def _resolve_arg(spec: str):
    if spec == "__DESKTOP_DIR__":
        return str(DESKTOP)
    return spec


def _call_inner(root: Path):
    module = _load_module(root)
    func = getattr(module, CALL_FUNC)
    args = [_resolve_arg(arg) for arg in CALL_ARGS]
    return func(*args)


def _apply_runtime_env() -> None:
    os.environ["ENGIWORLD_ORCAD_CAPTURE_EXE"] = ORCAD_CAPTURE_PATH


def _parse_opj(payload: bytes):
    tokens = re.findall(
        r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',
        payload.decode("utf-8", errors="strict"),
    )
    index = 0

    def parse_value():
        nonlocal index
        if index >= len(tokens):
            raise ValueError("unexpected end of OPJ")
        token = tokens[index]
        index += 1
        if token != "(":
            if token == ")":
                raise ValueError("unexpected closing parenthesis in OPJ")
            return token
        values = []
        while index < len(tokens) and tokens[index] != ")":
            values.append(parse_value())
        if index >= len(tokens):
            raise ValueError("unterminated OPJ expression")
        index += 1
        return values

    parsed = parse_value()
    if index != len(tokens):
        raise ValueError("trailing OPJ tokens")
    return parsed


def _normalize_capture_metadata(value):
    if not isinstance(value, list):
        return value
    normalized = []
    for child in value:
        if isinstance(child, list) and child:
            head = child[0]
            if head in {"SoftwareVersion", "DOCKED", "DOCKING_POSITION", "MPSSessionName"}:
                continue
            if (
                head == "Folder"
                and len(child) > 1
                and child[1] in {'"Layout"', '"PSpice Resources"', '"Logs"'}
            ):
                continue
            child = _normalize_capture_metadata(child)
        normalized.append(child)
    return normalized


def _accept_capture_metadata_only(result) -> bool:
    if not isinstance(result, dict):
        return False
    if result.get("reason") != "dependency file mismatch":
        return False
    if result.get("dependency_failures") != ["dependency changed: FULLADD.OPJ"]:
        return False

    schematics = result.get("schematics") or {}
    if set((schematics.get("PADD") or {}).get("pages") or []) != {"PADD_PAGE1", "PADD_PAGE2"}:
        return False
    if (schematics.get("FULLADD") or {}).get("parts") != 3:
        return False
    if (schematics.get("HALFADD") or {}).get("parts") != 6:
        return False

    submitted = DESKTOP / "FULLADD.OPJ"
    if not submitted.is_file():
        return False
    expected = _decode(REFERENCE_OPJ)
    return _normalize_capture_metadata(_parse_opj(submitted.read_bytes())) == (
        _normalize_capture_metadata(_parse_opj(expected))
    )




@contextlib.contextmanager
def _suppress_output():
    sys.stdout.flush()
    sys.stderr.flush()
    with open(os.devnull, "w") as devnull:
        old_stdout_fd = os.dup(1)
        old_stderr_fd = os.dup(2)
        try:
            os.dup2(devnull.fileno(), 1)
            os.dup2(devnull.fileno(), 2)
            with contextlib.redirect_stdout(devnull), contextlib.redirect_stderr(devnull):
                yield
        finally:
            sys.stdout.flush()
            sys.stderr.flush()
            os.dup2(old_stdout_fd, 1)
            os.dup2(old_stderr_fd, 2)
            os.close(old_stdout_fd)
            os.close(old_stderr_fd)

def _run() -> bool:
    if not check_no_gui_bypass(DESKTOP):
        return False

    import uuid

    runtime_base = Path(__file__).resolve().parent / "_runtime"
    runtime_base.mkdir(parents=True, exist_ok=True)
    root = runtime_base / ("engiworld_eval_" + uuid.uuid4().hex)
    root.mkdir(parents=True, exist_ok=False)
    try:
        _materialize_bundle(root)
        _apply_runtime_env()
        with _suppress_output():
            result = _call_inner(root)
        passed = _is_pass(result)
        if not passed:
            passed = _accept_capture_metadata_only(result)
        if not passed:
            sys.stderr.write("OrCAD inner evaluator did not pass: %r\n" % (result,))
        return passed
    except Exception:
        sys.stderr.write(traceback.format_exc())
        return False
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    print("True" if _run() else "False")

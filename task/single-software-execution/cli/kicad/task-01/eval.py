from __future__ import annotations

import base64
import importlib.util
import os
import shutil
import zlib
from pathlib import Path


DESKTOP = Path('/home/user/Desktop')
KICAD_CLI_PATH = "/usr/bin/kicad-cli"

BUNDLE = {'common/__init__.py': 'eNoDAAAAAAE=', 'common/native_kicad.py': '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', 'common/sexp.py': 'eNqtV0tv4zYQvhvwf5hqD5JaR9nt0akXKIpsD213F92iQBEHMi1RazYSpZJUEqPtf+8MSUcP27GzaA6OxHl9881wSAVB8IuQomIl6Av+2CiutaglNExprqCoFfwkfmA5FKLkGqLkTmQsT3W2gUvwL022hsvpxL/lqu1EVZ13L3pbxcl0Mp38qFhVMQVCA4OfhW5At2vNzXw6AfzTiAP/zRfATF3BPxBGoV38GsI4dDpWYnW0UUJ+Ri10v65LfJBtteaKAn2yMoyiOOR1uy75xV9tbXgOD8JsYLUMVsBkjg/LFXCdsYbrBD5ZR85qjT/TianvuETJe+vZSRQ3rZLoimkoypqZSyFNQumYfYWPW7Op5XRSWunDptYcGVXaAC95xaUhLsy2QZ7KcousuGSQrSAIppNCYbZpWrTokacpiKqplUHosjbMYL201yEXSIaXfy+3xMJ0kvPCVTQy/NHMibMYLt4CwfGkY5yPpIFOh53g+L3y6YDZcDB1c1Hye15aB4mFSD4aWEBqvSgbKPbLib4TTfqgI7/gXTWJxZRSMBINkKZIxDloScpZBXXRg9VPQJ/EV7cGBTe3R9A+bLD1cVnAd1ByGaFC7GF464Q1DZd5NEwo7nSOMYC2XdqFkLnNWtY5n8GGs9zl3uX8h+BlDpii2lo2jnYSFslvhxX5Wc0wYtYqLZCdbUeIKFBbSG2YzLiPS377+aEOCew+GSnfvL6dueqQ0K/AYuGwdy7ob2uhk063TtMlQ3bRsbSigza2sZ/IsfqOnbjPHTIwJm4GKGJtiS2EOwFL/L6WvMfmr11HOwZzgSwZD8nyi8kqQzvKzQvL5YA+3ICnKfTV9mjc+nO5D8viM7ZOLdHO7OnpOOc+rtUa9N0Tkh1/96xs+Uv5e4cprCJSh/vYtph1fn+FrYhd6Y07uiS6GBcq7pikxqUIgG5pn8kYN9y3J2j0a/Lmza3LJiuZ1rtd7o0pwzTFY86kaaR5Wcygmyy9ACRKNKIk6WhZ4PJrCrBzuNvRJO07cePC27iJ4fzGo+pk6NFJbpz27VCOnGSJ0Lph2ARj4x6ubxbwZijkJdlSU4RX4RzgFTYP8prVlR0QkbInG049zQoe7zs+noLtuiFo+ArDLGV4AOAJkJofsFnjNL/r89wbqWOqHZDhZPXM+bBvF88UQDGBbfo7tf61UrWKglZiHBwBeGhff3gX9Fw+V6wnsqPw8Aa0FqlLhLbxCKszDs4wdmdx3/yAEl2N3HH61Pu90GMOcbdwvCqMauqy2dsCwyoOz82ucX5T7biyxyr1gmodq5jhqhKSUc0oweCI92FucfiS/TQ+sfvrvePf2o9uAHtF8CU8vwzBqTKs2+JgGf6nEWRBLJcvJkw+mhPePfgdfX+HOETsKJlBaOyjoceAHgN6IhT299/kM8dT5NHMKEwcf9lsDL60CcIw+bMWMkLw8XlDrcsyOxfsiV53fRQcajE7APZmJd1kdgUR5/SKv9SNm7I7kmC5n8qB88FekZC0KN4j/GDi9mOr1zoEfL7XQK9wzGzpU48rkfWM1Xa+18NhEhIC5xhvFyEfvV937/OjVbcfeZFVig9Oavz+2xPzx4w3plfGw0PeQcGk6HvTX92nk/8AqENGEw==', 'eval_inner.py': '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', 'schema.py': 'eNqNVG1u00AQ/R8pdxjMH0eAW/HTUlAjFCQkBFXafyWyFnuWmm52rd0NIgqWOAQX6RU4Cidh9sOx06ShjiXH4zdv3ozfOEmS8Wj+nYkFmrWwYMpbXDH4++s32FsEY5msmK5Ao11rCXbTIHClgQkBSGlrZjFrNpSn68aabDxKHCPXagUVs6wUzBg0UK8apW0fegm8RlFFJNHW8msHmsnNeOR+Fzv4eOQv8PYWy7sgNR+PgA7JVpiTTh1uG1euyuGLUiJE8EeDpXUx4oUpfFQSwxNW2jUTh3GrBGomS+LlQjELP/3DPYxUNpSlqGs4RCvkUBQULYrUoOCTKNIdNEq7Ng5+Obu6SqDm4CBZUAwoDELybvb+Q9LnNExbl3LDk5ttIGiXsPV5rvE2WfbgjrBrGGrjZHrRAx073ow1Dcoq5UmXMd3uEbTJ5JA9DO3p3AEfmcPNM32UeTf2p5NTyvTP/XY//Si5f18nudLtDthOhhTR+gnQ+cJfsm+qlqnPnzzm1H6nYlnLzF1RVwOvGotNwWsx9G/pDG5yELWxNwO3L8kFfmNS8hijQMFpmEpvpg4Z1aLWSgdX7lkW4DlNwbphXF3PL4EzKlqRz4HsXXXmvWi0alDbTe/l4M1gZXj1Bmpp84PBmPUqLTsbu29DSbgw9dDN5EQFqywT/ykgUKZPpDOl0tjT+fXNj6yIGxTQGZ1DGmA6hfMHDon1z7Pzw6YHq3s2oBl+CWgwK6Y3vRx6MYMKopYYl/uavBHXOtqkzeN9qNGebfsabXRJfD0AqW877pj/n2evObl4+UjrD/r0SvpNAJgvFp8WnQKfsbdUx17yKUrqOy0nR1bqs4y75OEE+AcnCfRs'}
CALL_FUNC = 'eval_outputs'
CALL_ARGS = ['__DESKTOP_DIR__']
# These public inputs are edited in place on the desktop. Preserve their
# starting state for checks that compare the submission to the original.
BUNDLE["init_file/sheet1.kicad_sch"] = (
    "eNrFmk1vG8kRhu8B8h8GPFmHEvqjqj/2sljI2B+wh+QodHdVx4QkUpAoI84hvz01ImWTKzP00jMSIBCaGXapp/uZqnrf0Yeb"
    "ZSt8/dg+/f1vw/Dhszw8LterwRnnrXXm4vnsv2QlD2WzfhgWIvpVuSuLP125fhm5yJdmd/HpacnDooYSmq0VkG0D7BIgVWSI"
    "jQlDa1gN7gbcl3vRv/Hby/FmubmV63q7bjfj8cuZYfH7Pz8aOzx+EtnY7Xf12oN8Hha7w+3422W9fvxyV9e3j7vvbI+GxUf5"
    "vGzyyx+L7fnxby9X16unu6q3MXxaslwcXil38jh8WPf+KJvBXHy7Kv9ut08s1/1hfXf9uLwbVutvF3VkXd8NX+Tx27n1eK48"
    "8N7Zi+/P7urM2V06wjlmuF3U7SR3Mx5XeNzkr+v5citlM3hzaczu07ycf1otN4N9OTo+tdcT+960PvDqfm/MFrio6JpgMlQX"
    "MmCMDKWTA9tsiyySonFf53n/sFbmNl+GxR/S5UFWTRb6u11sb8FdEg4uXUavt6Dz7V3aRpe6r1cbXYrlf2Swly4+f1xcXLyO"
    "+o9y+zRGtOZmP6R/HnVeyN/X6839w3K10bCLVyudfyDoFqHXkT+WTXl+qDTyfxff2cS/Gnm5Gp/Il43JFqsuftGd6Axo0ENx"
    "FsE1SrZll13RJ/9gsPs6OLRasfWo344dkDjo/sYCmbizz7nFnHeD/yKn9E6cuiBYi2PwphtApx+5WIKeqFG0qZVCpzh1212i"
    "yTh17mY/5LSc0nyc0oScxhQQWTwkl0QTSGOoPiWQbph9CsGmfpTT3NlGygJ5zDkoTn+jGsCEEKuwF5J6HqfxnThlrzfUsIHz"
    "Rqt4agSFtIBX8t6k4DJ3f4pTv92lOBmneBlv9mNOC2qcD9Q4IajCVescK6PBW82JrUGumMB0W2zX7QpMR0FtpqVYelcysxsp"
    "z5ByaVDYmmqrD7HIeaDmdwK1pIzOeNKEippQEyGUFDoQc+qOyUdpp0DF7S7lCQu/2Q85Lad5Pk7zhJw2YtEkkaFkRRRTaJBE"
    "GvgcrSMjwZd0lNPIVUwUAyYH1IQ6cupzUhFBVUJWZRH5PE6tfSdQJXtK2uyMLakHzM5CieyhFi0SpiYjRk6BSovdPUxH6s1B"
    "yGlJPVjriVH90z7+HKsph55KFRh3QlnlpF2ZLxAo1OhaRXLtKKvdJ3YpWiCt/pqQnfYQxSeIyVvkSj1LO5PV91JTBrNNrnro"
    "1iurjAJVWoLGOdhYMvqCp1gNu32aTk7hS/W3c+gpO6OgslMqKq3glp22ZphVD2Ekq7mRLfjSsy0kZLI/CmuqxoccCAw6hZU9"
    "g7ZyGoYTa5Yto0FzJqzvJakkNObICN2VOibWDjXa54IRybRYTA+nYI27fZpOU3l/EHJiVmcUVXZKVdUk9dp7hqi9AGCvymoq"
    "RoueSG9ZDFL8f6qqFx/Grk77OzRRxyUtmxGdt55NztLPY3V7c/T2zWpsTZ+ysd9WfYlWtFmVFICaF0arq+X5FKpp31LCSdS/"
    "2Q9JM7hUNJ9LRZNwWlvTrYkVmqE+5pCq6l8LOVcVVLpXXMxxURVrdxQ0p1JNqsiwREguOuheOzttClSvpR/m9Oq1S/UOnAZ2"
    "PMpL092zGaIptZGH4FRt9YASOJ/g9MruW0o4jaha7cekGWwqms+mmgbUhpoQnUvgSVtMTCqRUq0FWujap3pfuz1up6ZYjTTN"
    "wYqrqv8aNRG5MaFmblGFle0+ngdqfCdQGVP0vWqzbbuCWhNp2S8JjK3daOEnbPYUqG7fUpoG1Kf9kDSDS0XzuVQTcVqsL945"
    "3ZhWVBR5B7k51DTCKpfQaTqxxxOq8z6ZiqANnEJu4wi57aBBezBZ2I0d3Tmc5nfiNBhUILWqZMfj+1Cn7WkZ226iqpKzYXGn"
    "etQrv28pTcLp035EmsGkovlMqmkwVc3kzPh2OmvFBiy+Q2I20GyIlWy0Ph2v+706R/oNCGjGbs4W3VTNqd2WKuSry96ch+nO"
    "3Hh7Tk0vnPOo+akgoDcOSkfViIG4CScK5ZRJdYUHjtI0Her9QUyaw6WiGV2qaWB1nqxl3RJL2mKiiqPRlWHoWruxZc9Cx2Hl"
    "hiGU7ICENAMhGk3I6EAKh2hNzTnXn3Kp3h5W26Npet+QzeiGUI6qpvRZbrrExvfmxJ18l/rrgaM0TfU/CElzmFQ0o0k1Dat6"
    "96b0bmEMooLKaGINQVm1uTU2kqo77v73UGJiTacm6RAc81EuQhC6CSSSQ7fmp0yqt2dVSvHajgqYZrSlKQpsat2Bw+i4+tZc"
    "rD/K6nSSCg99L5rDpKIZTappWOVIRbImUl+N6vesPWdxfXzhXWLQXGsSHu9VW/KCgTtQQAJ0GiaNbyIpY6VKxbOt5zUB28cx"
    "vv2/UnHBmGzWtJo0rdrxn6pMTsAGhaR47PGU+X/1676jFKZ59f+0HzPO4FLF+VyqOAmoaFwfXU9IcQTVFxVVWvuAPUauzeZg"
    "+bibiiWTbQG04e3aAJCHhGNuRhfI6qZau/eaSn/+B5wRxA8="
)
BUNDLE["init_file/sheet2.kicad_sch"] = (
    "eNrFmU1vG0cShu8L7H8Y8GQdSqjq7uqPvQQLG/kBOWSPQn9Ux4QkUqAoY51DfntqRMkiYxN0mBkTEAjNDLs43f1M1fvWvLtd"
    "1txuHuvHf/9rGN59ks3jcr0aDBpLZPDq+exvspJN3q43w0JEvyr3efGXKzevIxfpGl8uPj0t27Ao6CrWnsHZlsAZJihSHDCF"
    "KkQ11fQa7SE/iP7Gf93L8Xa5vZObcreut+Px65lh8fP/PiANjx9Ftmb3Xb22kU/DgnaHu/F3y3Lz+Pm+rO8eX76zOxoWH+TT"
    "ssp/flnszo+/vVzdrJ7ui05j+LhscnV4Jd/L4/Bu3fujbAe8ersq/693T01u+mZ9f/O4vB9W67eLOrKs74fP8vh2bj2ey5u2"
    "d/bq23f3/sy7uzbs5rjD3aLubvLljscVHjf5y3q+TiVvB4vXiC+f+Hr+abXcDvR6dPzWvr6xb93Wu7Z62BvzClxrpvkKFjmC"
    "izFAEkFoobRaHRsOb9A8bNbK3PbzsPhFumxkVWWh/xMtdnMw1+wGE6+D1TnoDfcudatr3derra7F8ncZ6NqE54+rq6uvw/6a"
    "757GkIS3+yHt86jzQv68Xm8fNsvVVsMuvlrq9B1Bdwx9HflD3ubnp0oj/7H4xi7+3cjL1fhIvu4MtRCSKwmiMQgObYNoAwH3"
    "5oMruTgvi8PB5stg4zCX1Ctgbw6cpAq56i5TrrbE2F1x6WXw3wSVLwSqzreTRIJujYJaHUIKLgGRVN+ckW7aSVDNbpt4MlCN"
    "ud0POS2oPB+oPCGonaxBbxqkHgsoscoaewNkdKs8By4pHgXVRZtSkA7FO616SSMkPQPia40VLRkfzgM1XAjUYLpL1gbgmju4"
    "4BxErAm4RePRJra9nATV7rYpTAaquw63+zGnJTXMR2qYkNQqwXEqAmQdjylVoHQ2qrMyR1Llxe14Si3NWt/JAHsJ4LhEKBRQ"
    "C6cY410PtdnvJvX9PqnpQqTaECPnZCGRaJFwymwp0UPJFC0VweDkBKnv/W6X0oSlH1f7MacFNc0HapoQVLZGnPdWt4KVteg1"
    "uXI1kLLqsd6yFj48Cmqw6KK6BiiGRBOQln21FRpBqGmKjrHymaASXUqlpoCmB637DXl8XCvESgg92lhL0Hk1f4rUsHiZw4So"
    "Ph3EnBbVg8WemNW/bOQ/gzVq7sxZEa0e+whrgSjdQjdFoidUcsNRWFtI0QSMEMKociUZyMgeKvnqS6eeR1l3FqyXslRYS4+5"
    "6aOnFkqrjMlQbFXhrnJePJHl07DGl32a0FI9HYScmNUZPRVNaapiq8l0KkBRvYOzoqaqjJ63JVQDodrN1qOsjj4jj4wjO6+p"
    "yGkWslnLp4s1+9qIDZ2nVelSrqonqrU2A1jNM7AqVtX6A/lunBC7XMIpsfrTyz5N56qID0JOzOqMtoqm9FUBdWxlAizFampU"
    "71uwqONt2WJVyea6OcpqFCVTPEPLmo9d6lntmXgItiXf0ade8DxWd5PjH68BjPe5Bw+efBgbAFophPRhdOSZmvM54HeiukuB"
    "bgr/H/Yj8gx9Kp6vT8WTYIpGeiRsCpni5mxXTBsn9UVdgpeYU+zHTRWzalot+iZm9WFZ82qWGoBMS2wcRovhvPLPF8JUi7+w"
    "0cJPPmfQRzRB1omA50yhGxZbT5qqn/Z7SlNgau3DfkieoU3F87WppuHUpsZsUofunJY6l5J6KudAzzG3LqVwOc6pWv9CuYFk"
    "0V2tur+JusDId6WiguDL4LPaVD+e0xx7ZGQt9SHqckTVMbEYhoqldRdq7PVk5Se/31Jy07j/gzYVz9Cm4vnaVNOQmoKLJqoe"
    "w6iIuV5FrXws4LUCmua7CB0nVXUcZuqaTLnR2KaqkJ1VfyWI4pBaoTNFaroQqU4VCzpMyqfTGZmOkBJbEFTjycVLZj5Jatjv"
    "KU1BqlO1sReSZ2hT8XxtqmlA9bH66LPC1ayKTKEImdz4liljr4nU+Pvjnf+MtirL4POo57KJkNTwQ4+lkOlq/mv5R22qH0+q"
    "roclKRkCOVXsuRDoSkRojawP2Xsxp1r/7wkPekqTiFRz2KfiOfpUPGOfahpaqw2m9LGV6o3W8MgZslfg1EdxTs3rfh3v/vfE"
    "oXctkt4m1JycETQ5M6QqzmDkZF0+0/tfylAJNcyqVccuqlfhbp7f22lyLeMzbTHVePpF1WGjahIJcM23B0F5jlYVz9iqmgZX"
    "J94hI0IP43vEEsa3AVGxq84HBRbVyR9PrqEGk2qFEKoO9r5AjuOLAOW8V7Ix+XPfAVzKWIWAOoOiqj2w+szEmlyrrWBbiRED"
    "Ge/oZHKlg8bSRIr14SAoz9Gt4hm7VRNpAUrGhswQvCoA56iD1vEOPgXjgtgY+nEtYEgaI2XolpsWTrKQi+ajYIwYUc8szbzh"
    "qn9/AhGLF9U="
)
BUNDLE["init_file/sheet3.kicad_sch"] = (
    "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"
)
INIT_MAP = []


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
        passed = result.get("passed")
        if isinstance(passed, bool):
            return passed
        if isinstance(passed, int):
            return not result.get("error") and passed > 0 and passed == result.get("total")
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
    os.environ["KICAD_CLI"] = KICAD_CLI_PATH


def _run() -> bool:
    import uuid

    runtime_base = Path(__file__).resolve().parent / "_runtime"
    runtime_base.mkdir(parents=True, exist_ok=True)
    root = runtime_base / ("engiworld_eval_" + uuid.uuid4().hex)
    root.mkdir(parents=True, exist_ok=False)
    try:
        _materialize_bundle(root)
        _apply_runtime_env()
        return _is_pass(_call_inner(root))
    except Exception:
        return False
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    print("True" if _run() else "False")

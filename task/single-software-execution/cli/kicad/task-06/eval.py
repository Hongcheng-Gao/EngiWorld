from __future__ import annotations

import base64
import importlib.util
import os
import shutil
import zlib
from pathlib import Path


DESKTOP = Path('/home/user/Desktop')
KICAD_CLI_PATH = "/usr/bin/kicad-cli"

BUNDLE = {'common/__init__.py': 'eNoDAAAAAAE=', 'common/native_kicad.py': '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', 'common/sexp.py': 'eNqtV0tv4zYQvhvwf5hqD5JaR9nt0akXKIpsD213F92iQBEHMi1RazYSpZJUEqPtf+8MSUcP27GzaA6OxHl9881wSAVB8IuQomIl6Av+2CiutaglNExprqCoFfwkfmA5FKLkGqLkTmQsT3W2gUvwL022hsvpxL/lqu1EVZ13L3pbxcl0Mp38qFhVMQVCA4OfhW5At2vNzXw6AfzTiAP/zRfATF3BPxBGoV38GsI4dDpWYnW0UUJ+Ri10v65LfJBtteaKAn2yMoyiOOR1uy75xV9tbXgOD8JsYLUMVsBkjg/LFXCdsYbrBD5ZR85qjT/TianvuETJe+vZSRQ3rZLoimkoypqZSyFNQumYfYWPW7Op5XRSWunDptYcGVXaAC95xaUhLsy2QZ7KcousuGSQrSAIppNCYbZpWrTokacpiKqplUHosjbMYL201yEXSIaXfy+3xMJ0kvPCVTQy/NHMibMYLt4CwfGkY5yPpIFOh53g+L3y6YDZcDB1c1Hye15aB4mFSD4aWEBqvSgbKPbLib4TTfqgI7/gXTWJxZRSMBINkKZIxDloScpZBXXRg9VPQJ/EV7cGBTe3R9A+bLD1cVnAd1ByGaFC7GF464Q1DZd5NEwo7nSOMYC2XdqFkLnNWtY5n8GGs9zl3uX8h+BlDpii2lo2jnYSFslvhxX5Wc0wYtYqLZCdbUeIKFBbSG2YzLiPS377+aEOCew+GSnfvL6dueqQ0K/AYuGwdy7ob2uhk063TtMlQ3bRsbSigza2sZ/IsfqOnbjPHTIwJm4GKGJtiS2EOwFL/L6WvMfmr11HOwZzgSwZD8nyi8kqQzvKzQvL5YA+3ICnKfTV9mjc+nO5D8viM7ZOLdHO7OnpOOc+rtUa9N0Tkh1/96xs+Uv5e4cprCJSh/vYtph1fn+FrYhd6Y07uiS6GBcq7pikxqUIgG5pn8kYN9y3J2j0a/Lmza3LJiuZ1rtd7o0pwzTFY86kaaR5Wcygmyy9ACRKNKIk6WhZ4PJrCrBzuNvRJO07cePC27iJ4fzGo+pk6NFJbpz27VCOnGSJ0Lph2ARj4x6ubxbwZijkJdlSU4RX4RzgFTYP8prVlR0QkbInG049zQoe7zs+noLtuiFo+ArDLGV4AOAJkJofsFnjNL/r89wbqWOqHZDhZPXM+bBvF88UQDGBbfo7tf61UrWKglZiHBwBeGhff3gX9Fw+V6wnsqPw8Aa0FqlLhLbxCKszDs4wdmdx3/yAEl2N3HH61Pu90GMOcbdwvCqMauqy2dsCwyoOz82ucX5T7biyxyr1gmodq5jhqhKSUc0oweCI92FucfiS/TQ+sfvrvePf2o9uAHtF8CU8vwzBqTKs2+JgGf6nEWRBLJcvJkw+mhPePfgdfX+HOETsKJlBaOyjoceAHgN6IhT299/kM8dT5NHMKEwcf9lsDL60CcIw+bMWMkLw8XlDrcsyOxfsiV53fRQcajE7APZmJd1kdgUR5/SKv9SNm7I7kmC5n8qB88FekZC0KN4j/GDi9mOr1zoEfL7XQK9wzGzpU48rkfWM1Xa+18NhEhIC5xhvFyEfvV937/OjVbcfeZFVig9Oavz+2xPzx4w3plfGw0PeQcGk6HvTX92nk/8AqENGEw==', 'eval_inner.py': 'eNrNO2uP2ziS3/0reBrgTkpsp+3OY8aIB8hlM7ONJD1BJ7u3gGFoZYu2NW1LiiR329vT/33rQYqkJHc6c/fhGkgkkcVisd4s0p7nvbuJtvuoygqxgn/XyTKKBz8K/+rL1dm5GAzEx4tPFyJJqyIa5FFSiK1M19VG7KJquUnSdTDs9d5u5PK6nPRGQyF+SbZS5FFRylJEpQDkScxYw3y56I0HL4fiF5hIRsuNyFai2kjxgidB9GVf/PEh/CQG4kN4+Yd4PRWvXux3vVeA+c12Kz49uxSlXO9kWolUVqWQh6Ssej9idwWkRWUF2KI4TqokS6OtBi6FX8oih7ckRcLiWMZB7ycYdpmJbXSUhVhuonQthR/BNEROPbSsoqPIUvHL8O0+6I3OhuJzjctAbaIbKZZAQhGlSyl+noqz4ehstxOrItvBjL9HS0V1PaYn4M8vk12+TVaJjCdABHBS7JJUxLAuQrSQ1a2UKdEU/gNYE6Wx/jDMkGmcZwnSUU8MpIJAkGtZkawT5MalADEukQGFFPuUlxwLX8m0rBKAPj8bngPZT58NakSe5/VoGWG42lf7QoahAKqzogJq0qyKkNtlTzVl9Vt5rF9BXzaMY5ltt3JJIzSSt9k+rWTRF7FcRfttFSfLCj++7mWvB0iGOYweJinIsPLP+jADt/wOS/b1R5wUabSTPtAIOhiGQV94w6EXBDxtCbzdRfWMyOgrWcJkfYEmwO+awt0uS4elPOQanjS6L1ZJGoegIfhWgOL1ekCxCEGo4TKLZelXhZTBhAQLTLsEYVfRAiziDkmbiHS/W8jiHhU/EossKmIwgKgSezQX7gR5kGb7d/dkke+Tt1EsRmfBEKWAiAsJIkgB5Ww8B5Sz0ZwAU7BSgfPPRpM5Aeq/ZCWSErhHCuWnfbEF5QpIkUDyfhqg0pzTdzo7m4vpVHhAg+cgwV4bC0zbR78QtHvG0FNWRXCv+UP2PzoL9QqRYcyrviC+TS+z1OLblYQl64WTyRRyBQNT1F30GCVwU9yCWUYW2wBFCd4IcdRjb4ukgjE+4vAu33x85wVoynkUg6dBY7iG500CaHAV/8rIO8DbBhFnosrywVbeyC1hTbU4h+K3bQw+gyRY8iQ8x2V7Fm4PhNyW8nYDlPZFvt3DNISznqE5Xk10JRk7rrpeFYh7h9LOt2DNKISM+jMkirASQMmt5FNK8CPb7Bb4CBgWGZiLuCS+lajtkp0UQtOS/qsU2W3KJPSZzA24oH+SrP4JlCL7Bz8r1gfiFnvXyY0E3QLcsrhNSqQLPA+yCbSdzAXVXM8rY8099EVbuaqMQxpqPegp7QUXY2sYKw4p8aTWUWUV2MfCAhpjMRWzOasEKqJyPX4K67CGovVAMNvGSDL2oQVNmiaERPgWFTTCtiVqCNxx+LfMMFTsZRMhwdv2VlskY8L2cdO6eNBIWVh7Mlr2MMohPsW+ppHWdDYHV2iDokJ2Ucs8YhqYd7qNvJstFJrttAxQiaYt98jiUdo3FXeeNxFn93brcJ/HUQWLxUGgROLuPujqB/yB1ndaZF+EJEOXLCIWpTpnTUo1Hnf1qnGmYEEuELUOvp4T8yRYQhCIp2JEA0GdUcP8O429i4x78Qcu8T6AnKaUVRfNEFwwhrcJJzubauJNs1JR1O6aaAAFpaAHLljhRNUCN+SRsBvQjHADHgHFMKvV0Q0X3WrO+NBru9aDAma8ENWmik8IgdMggO8BE/a5B8GZ8q7SCxxBaTgiy5UPYaR2SAViefDx3UhD/y3Ax12z08JgGFWTqCJWzcjI+qKTZSQNZDfMXULEl7GP4u2La3mcahVYyyqY95qabucMKaRCN5IDns4doAulgflvCCkFNPV6X958fh9e/AXI8lTK7fX++u7qHTSczGd67/7x6berLyEGCBy4Wu6H5c3a0+3vLy4Jod325urXz7h29qhAATKeicA3BGUH7w0GO1CrAQh+vZV14xahMPE1YPKw3O4BMi6iWwAelBuJbNXdebRGLP+ShA+Hj+vODD/vql1+/0wT3++Bf/705uKKlmVo9T3Kcd9+eB9+wlH116UX9G2Iv5wRgKi/WgAjB2DUBhg7AOM2wLkDcM4A895l+NvVxa8Xl28+hB/eXf765a/hx4+wAEyge5/fv/uf8MPFx4sv3Hg2PHv1QogfeD/DeREk72GSrjLYm6yVFYDRFajmFC+xHYWEbR47DfDqjV5oUX23SQxJvNtLbaqf9zluP7Wpfsw/3F60l8DWd9/EzG0WARiSBq4Jcm27YWwagDy7Hz+xt4GHyEQ4dAG8DnIwwDUDCgHPJ3o1IC+IAD3PwEE+hLmUhsJlMTIGCRT3i2xfSYhLN7IAlfX1pqyPA0K0vNIkpO+lzEW+OZZgq1vOG4UeiVkwWgTYglhHOSDAji29ASrMcCEaF4pa9KC0wDqd56QHXbDaBvkmPujtHTolRZ/xiYdRXxzh32EMT/hHaPs8D68iQWWxtQwxmCTgB/G30s4s0yiFXBB8mlgXMBQJwM4t7nORbr3JhBVBYgc7ygoTbiMeVl0fGAu5x2EknkCuSn8gfm482o2GENZqPXDcNXDcOdCPDn0RHQHMX8Db4hjggtl9sy72Ebk1gpW8FjG6dJ9ZpVlmYGNAGR8BfHGA4B3RBPhyNBDJTQLTUaYAIl0vY58HBXZMq6HADbghTcl+5nvEWE9pjBKhEqha41w8nTZCXSuzrCmOD+LZMz0xtZlPS/5fQLwp7BVAqfMi+5235SKJsbixStRmC+U/JFAIY7D5lQ4wpfilKUAYhSC9mdK+prkkphOfINYImQoUwtvB8K1mDaLRkAeI9gzZ4kcX/KKGXyD8QMP/IN5QTguQERjZfkGcwdVEMe5IlC6jzkcpaSfkHnkhl7Ct2R7NDpRWPHQ25bTDm8BuY1tFZEFqy8cNYMeKziFs6naQTZJ+YN+9CQpopaEuAPkRqJ3yRBGafIQ2H6HRR2j1T0LbxiNm4AIBFwi4QMBFG3ARmG1RViQwIxVx/Bwkk4NkvsLzKzwLeBbH9j7L/4o2kR8CYK5foATzI6a4/lf9ju0KxpoqDdUCHz/TLmGyigNOMJKDn7AuCPO/5gRd9z3lPpBaa1NDKI6E30ZxrFGoPkZh0ZugQy5B1UFUhrJshHmaxbUuwWgZGJXOxo8axgKzhp03hnVJV6Oyhj1/1DCe1/FXGXppIPa1GAA7RrwHBSqeIE7d6DoyJasvheWMWjkDe+xF6WejADlvITdqYXhi6K2pDITlvgy68ePQtRZ9At35aXQ2TU3Ep9A9fxy6lgIYmVgKSS4nrLKWGbnZgKWsdUyAwDpgMHw5jpwQdaDoRPQhcCtSKWFSmNsc8wwnVujyI6Ez5FZq54zZG5neCF98PQJdQ4ye2dcjsQGs75nwyW3HtduGVosNJ2jAVOMpTIoDA0UOZhqqDVD0dM2i25wVXiDXduVIeA3SYnuXmtaS6z80rukfHjeuS/FqPX5wXNNDtMbphHgTlSHuPDFRhNy1zPbFEiIXhELc9zK71kWU4x7DKtQDeOVkrCpbfSBTdUMR7n5qUIx2dhLZFy+t7BG/MNnTmaLTS18GE5E6i+ZDiOkY7tz2BberePl1L/eSlgVv/oyXPuc+zAwqKvTccTuXqm43eNJFAycu+wGSmod5lmNh03ecqwKZKr5+241SZUIm680CXoC1TD+hgZRGk+fiUY20RD3WLf4xhapO6IIoIn6JYNNk7VT5kIikhbVf2rj97zeturBqMi7M179pm+gCyq9F5fvONhP40diYgm95IsbobJwNaANwrAG1LUg+FZU+GsQEt56wkaCySVi3iD+4ADalBzHFnCTxCnBnYNr8KiqvYYcxVdUfrOHKnMo7U8TqcESXgeiEsyQ6bLYMZVHQxmPl4XgaskI7mIg7hL33miwsVE3saLDcJrDRzkAFGD2epqxcRarkgSQ7xIMDS5HzJVrpiYMdOizzcagyR3lYyrwS7+hBaTZsGLoXQ2MFfcNKZNcyVAo/GAz4GE+M8J35PeTTDq3Y1jGf71RVpx6dTIf1ybRVP8ijspTx1K71A4BdAsXVq6eu3xtEljcGjYFYA7isbvC8y2ofbadqsFtt7ZiorrQqbx1oBvz3HouuuKF1z2PAOnJd0KFdLsYD6EIPdm869jtq5xKz6qjPEfVBJxPEhSCnTmsdHDaq6O6kMzwOxPIrVWXQItvQhpJZDYVDcKi72Pq0HTbieuHsgiDehItjyNt7azUqHjXWo/DYayJKslieLIFp29RwSUlSmTy8I09TvXY1zmFBqiv8Lhu4KpHSGQ88raBmrXMIcVeFYZ/w9MVsHmjNp6Dac43cOTbHajOsL0mTijwQFll3SZ4MLU1uegQCZtNnG9d+QXku7G7olVuVw8VPeFXkhdv6pqfQrG/oGqG7N7M9Wu4W3v8D4TcOBxuU2JJp8oRE29QHmArcRrf4LEdXivHg5cS+jFNey1uBxUX60l4Q15+zRqT6TMOU2K1shYjmVKymHenLa3UyHDoFm7Zhc8wVEHS/8+3MgeVd0sk1obPRf3NI2hhCa58K3GLxhAPGYu0XHhMN6oiw8hBjeEeLn01eze8BW4jleis22PGBCICdnVvqpxLCy8AdYgLB62kHRhURVt4d4nyCdc7JcLS6bwFW2VbS/aKpM6kBCtpaI15NRKTuTpk7U2wckDhopQEQit4kYqWexo0Pr+Wx1HZeQJac6GiPZpeyyqEOOqpm7Bv77r83RCNJ6JJonpDIbodph5hhUpb7BdKvl9MVjVWB2BlpwSlpKKiaL/8pugZ0MfzHCQiqMrfPICrs4f+f8eqG/4LvucHO9HJAJvUUdlpgo5+EdUMtcMSiLA/TAv9UIAsUFb/pu154gwXmMxfgxrWjCIbiTVrewpcCeiqeP3kxPT8DFoFrIRMn0X36XolZSwjpkl1bXkg7OvTTPgc8Pbn8llttgLWqfK7rC11d7EzL6BbiJ74VR8zYZYV1p6/aRKC9VWlu0EHoimCvVPHpkddSGvYeE/GtFZ6m897VqzyElCLFWvtNUh3D7BoUod4ensZi1So16VPxDYY20zs9MhD/MRUjN+R1kcUbxgezoYcLAXpCvKrSa9y8cYoT3fT3uxSC63APVRO+OaqryhB8Dzu+w4DykHQx1KwI63MVPUOXTbWmf0DXSXHBle0i2HSIGml9z9RR93r2tqZ72bVH9YzW0vlANk5Kgxwv/NY3VNUtL++0A/1pgpfvTt/LLevruLWfJOAO81B5oHaj/8/zfa8xN3VSiaLENF7dR/Aa2sdr71iMfbpvG7eBpxtn9SfeYQJb5wsf7athFo//lHKnWcgoWKZtPdYTdKlv+1620oHTqlnTyxrp6FMsK9uYurRwdAZxHHRJHeAPZLy2b3hrg5E3sjhy8pOt3LvdPyCNcbKiu6sVk09piviyAXVa4h16Cc8iK/HeDV89pTNJYGaRRdSLt6o2UuHbJXEMSZs1UZ+rRen2aM7nYewh2YE58tnkLklDopvuoXDdv15Hw2ZM+02SbfliN9+iZEyQjdUC0Hd1yFmyG6bqoL5L1WdbVeVg7bStg89T6t2sJNMs89qm6fZXn6cMI5oljAIElmBUkCBX0ncobdz1pHELHrfAYQ7wjNBjHt91CZSmxIoPI3nsbU8Ib0gpPReN4jfQ3ncbFi2TZQSzF2SfjAU+Hjk7Km5oFHfaPmMmKhRD6BRXzfd8DnxQ0z2f4wnNWBViLdoa6F9b+kZnrS87yHS1r505nFLF+marlr2WJUdnlxSO1L0/n8SGNp1td2X3drislYc/5LB/EnJXc+Z+tzvttxzukO/qYsVs8mL+gPMaTczPPfJCwqJu+K4PXkfcgvczUX4t6drPcVhH0zQ0vw6ZYvA0PGpfmzpRDug3o5xRajCfBprO1NTG1ayjBI5Fh52VDnW69b1RilOw0rCgLXmLP12xKknzPd7lVze/NH+bV7TY21e1eOLTKmELhKOZEi5ZPO0xO7MqNE9zbNHOYezO6cO/q6Ejgr6wLqHq4j6hABPQrxCQ0Mu0770aVtPdf5qWTj6sS377BQQu4GIIUSFZARumFo0G7hq89NS6+NpvLikq1uXUugXb/5PawBd6y5u1WkO446gd0hLaqmHY0aEY6tYrtMDCIGIrXOr+3dsPF5TRiM9//1Utw/wwo2aMaE6sVMVivqsD5uCkPtoKwfpARUufnxAICj7SguRv6NFRFh7tsp50Kkc9rqNs3PuWZlmDW+qENDinb87Bm3NCaYrLnjpZ8yYgW/WO1ZElbOepjd76eBcehURN/Nq3cGDNhjHgGx5T4jEUtdCbBcv6A10zJ2zdeag10Lwcsu8yEy71hHT/mnNPbNUfjX2ox1IlEH7tI4Wq/EfN9RduW0DqPC283PeaJZElOkat9XXv3FpQud/touLIzOJ3X+2N8WYa+JGQ64EhHXeFIe4fw9BzVAR/qgd2d4P7CFVE0E1Y1Bkp19XQlw51qRGNOxGNGdGfcld5gbuzBzTMLD/o/Rty/44W', 'schema.py': 'eNqNVG1u00AQ/R8pdxjMH0eAW/HTUlAjFCQkBFXafyWyFnuWmm52rd0NIgqWOAQX6RU4Cidh9sOx06ShjiXH4zdv3ozfOEmS8Wj+nYkFmrWwYMpbXDH4++s32FsEY5msmK5Ao11rCXbTIHClgQkBSGlrZjFrNpSn68aabDxKHCPXagUVs6wUzBg0UK8apW0fegm8RlFFJNHW8msHmsnNeOR+Fzv4eOQv8PYWy7sgNR+PgA7JVpiTTh1uG1euyuGLUiJE8EeDpXUx4oUpfFQSwxNW2jUTh3GrBGomS+LlQjELP/3DPYxUNpSlqGs4RCvkUBQULYrUoOCTKNIdNEq7Ng5+Obu6SqDm4CBZUAwoDELybvb+Q9LnNExbl3LDk5ttIGiXsPV5rvE2WfbgjrBrGGrjZHrRAx073ow1Dcoq5UmXMd3uEbTJ5JA9DO3p3AEfmcPNM32UeTf2p5NTyvTP/XY//Si5f18nudLtDthOhhTR+gnQ+cJfsm+qlqnPnzzm1H6nYlnLzF1RVwOvGotNwWsx9G/pDG5yELWxNwO3L8kFfmNS8hijQMFpmEpvpg4Z1aLWSgdX7lkW4DlNwbphXF3PL4EzKlqRz4HsXXXmvWi0alDbTe/l4M1gZXj1Bmpp84PBmPUqLTsbu29DSbgw9dDN5EQFqywT/ykgUKZPpDOl0tjT+fXNj6yIGxTQGZ1DGmA6hfMHDon1z7Pzw6YHq3s2oBl+CWgwK6Y3vRx6MYMKopYYl/uavBHXOtqkzeN9qNGebfsabXRJfD0AqW877pj/n2evObl4+UjrD/r0SvpNAJgvFp8WnQKfsbdUx17yKUrqOy0nR1bqs4y75OEE+AcnCfRs'}
CALL_FUNC = 'eval_outputs'
CALL_ARGS = ['__DESKTOP_DIR__']
# These public inputs are edited in place on the desktop. Preserve their
# starting state for checks that compare the submission to the original.
BUNDLE["init_file/mipi.kicad_pcb"] = (
    "eNq1V1tvmzAYfZ+0/2D5KTwE2dxC+pZrVa3NskbbK3LBSVESiDBZm/36mlvBzEBHOqko+PTjnO/gzyfKYO+7xHNO7tPXLwAM"
    "ftOI+WEANKQZCCNbSdEdDWhE4jACkBcG9AVW8QMYxM++uw8oYwCrlgIGB7oj7sWJKYm8KDwxEIRK9siJnCinmRg5xYFcuGRy"
    "yxcIwKU6O0PA/F1ADkoO6xjAqQy3EnzjH/YbCM4s4c2WzI0oDeB73SjhFeqWsjpjDODC21EuFbOsMv1X1imj8fmUGPCcOHSO"
    "hO0d98ANksClAKnIxLnFgMaAd3y7msMS0AB8uFvfObP7b866gusVfFXBjRyfI6HcLOFqtVXAWKgelXC12i5gTagel3C1GqMC"
    "14VyjEu8qN+GYXyK/CAGcE3cPdlR58dydcOvoa455qt5PDprpPIPmL/zdP/zbS/2gSSvC9vF8sQniEbxBcBHuqUR5e8bAvgT"
    "w7QSgaGhVHiybeYI3W6pG7OkKd7PgPl/KN8WrFSnFanYVBTlb6Vf5HBOVDaL1eb7Y6EkCC3JU18Z4gHI22dHD0T84ZQdqyYY"
    "akrOgFSDX1ahx4qDwT/WhMU0vXvgM5i0IJkvQUqTSWHV7i1WG1pBTJeK9ZYSz4GgZMiU0BW2xMMlaJkSLdRbSDyugpAlE1L7"
    "z4UYAYLUSCLVf6PEUBGEbJnQFZ7EoBKkxhKp/kK16BPPL5JJXeGqlqeVbx5Jqk5vJzf8GuKx5WDzFSfBek8u4TnGxis2nDVW"
    "UWfI6nZ3ymrvKWv+v5SdrJ3EeSFlfmLMTuo5O9TAsBIRyekyPydmJ5pEaqT2F2uL2anMl9VbqiVmpzJb5hW2WmJ2JnNl9FZq"
    "ydmZzJV+hauWoJ3LXGm9lVqSdi5zha9w1RK1C4kr1FuoLWoXElfCd+K/ajUmLaO7I03zJSZRMqk4cUQDD+j5/Yvvxc9J0ii1"
    "WM3zQWkkShvOqFS9WHfQ6Y10RqUvo5vIaCaq9WV8pC+zkc6u9GV3E1nNRLW+7I/0NWqi00qy7L6DyG4mEvvK1x1040Y6q9KX"
    "1U3EZ7CRqdaY9ZHGcPGjdRc52fHK+BAoBt8wOV/5cPn7uEKO0nngf28b6DZt"
)
INIT_MAP = []


# Standalone evaluator bundle used on the task VM.
SVG_PLOT_SOURCE = r'''import re
import xml.etree.ElementTree as ET

_SVG = "{http://www.w3.org/2000/svg}"
_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
_PATH_TOKEN = re.compile(r"[MLZ]|" + _NUMBER)

def _attributes(attributes):
    values = dict(attributes)
    if "style" in values:
        values["style"] = ";".join(part.strip() for part in values["style"].split(";"))
    return tuple(sorted(values.items()))


def _plot_signature(data):
    """Read the line paths and circles in a native, board-cropped KiCad plot."""
    root = ET.fromstring(data)
    if root.tag != _SVG + "svg":
        raise ValueError("not an SVG")
    attrs = dict(root.attrib)
    width, height = (float(attrs.pop(key).removesuffix("mm")) for key in ("width", "height"))
    if not all(root.attrib[key].endswith("mm") for key in ("width", "height")):
        raise ValueError("unexpected units")
    if list(map(float, attrs.pop("viewBox").split())) != [0, 0, width, height]:
        raise ValueError("unexpected plot scale")
    groups = []
    coords = []
    for group in root:
        if group.tag in (_SVG + "title", _SVG + "desc") and not len(group) and not group.attrib:
            groups.append((group.tag, (group.text or "").strip(), ()))
            continue
        if group.tag != _SVG + "g" or not set(group.attrib).issubset({"style", "transform"}):
            raise ValueError("unsupported plot group")
        shapes = []
        for shape in group:
            attrib = dict(shape.attrib)
            if len(shape):
                raise ValueError("unsupported nested shape")
            if shape.tag == _SVG + "path":
                d = attrib.pop("d")
                if _PATH_TOKEN.sub("", d).strip(" ,\r\n\t"):
                    raise ValueError("unsupported path command")
                tokens = _PATH_TOKEN.findall(d)
                if len(tokens) < 3 or tokens[0] != "M" or tokens[1] == "L" or tokens.count("M") != 1:
                    raise ValueError("expected a single absolute path")
                closed = tokens[-1] == "Z"
                tokens = tokens[1:-1] if closed else tokens[1:]
                # KiCad uses explicit L or implicit line-to after the first pair.
                pairs = []
                i = 0
                while i < len(tokens):
                    if tokens[i] == "L":
                        i += 1
                    pairs.append((float(tokens[i]), float(tokens[i + 1])))
                    i += 2
                kind = "closed" if closed else "open"
            elif shape.tag == _SVG + "circle":
                pairs = [(float(attrib.pop("cx")), float(attrib.pop("cy")))]
                kind = "circle"
            else:
                raise ValueError("unsupported plot primitive")
            if not pairs or not set(attrib).issubset({"style", "r"}):
                raise ValueError("unsupported plot attributes")
            coords.extend(pairs)
            shapes.append((kind, _attributes(attrib), pairs))
        groups.append((group.tag, _attributes(group.attrib), shapes))
    origin = tuple(min(pt[i] for pt in coords) for i in (0, 1))
    signature = []
    for tag, style, shapes in groups:
        items = []
        for kind, props, pairs in shapes:
            points = tuple((round(x - origin[0], 4), round(y - origin[1], 4)) for x, y in pairs)
            items.append((kind, props, points))
        # A native plot may enumerate same-ink primitives in a different order.
        # Keep paint groups, different styles and their drawing order intact.
        paints = {tuple((k, v) for k, v in props if k == "style") for _, props, _ in items}
        if len(paints) == 1:
            items.sort()
        signature.append((tag, style, items))
    return attrs, signature, (width, height), origin

def _same_board_plot(actual, expected):
    try:
        a, shapes_a, page_a, origin_a = _plot_signature(actual)
        b, shapes_b, page_b, origin_b = _plot_signature(expected)
    except (ET.ParseError, KeyError, TypeError, ValueError, IndexError):
        return False
    # KiCad 10.0 patch releases differ in whether board cropping includes
    # the Edge.Cuts stroke. Permit only a small framing shift at unit scale.
    return (a == b and shapes_a == shapes_b
            and all(abs(x - y) <= 0.13 for x, y in zip(page_a, page_b))
            and all(abs(x - y) <= 0.065 for x, y in zip(origin_a, origin_b))
            and all(abs((x - y) - (w - h) / 2) <= (0.013 if w != h else 0.0001)
                    for x, y, w, h in zip(origin_a, origin_b, page_a, page_b)))
'''


def _decode(payload: str) -> bytes:
    return zlib.decompress(base64.b64decode(payload.encode("ascii")))


def _materialize_bundle(root: Path) -> None:
    for rel, payload in BUNDLE.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(_decode(payload))
    (root / "common" / "svg_plot.py").write_text(SVG_PLOT_SOURCE, encoding="utf-8")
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

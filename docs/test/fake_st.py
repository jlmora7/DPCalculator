"""Fake streamlit: devuelve valores de un dict por etiqueta y captura salidas."""
import sys, types, json, contextlib

class Ctx:
    def __enter__(self): return self
    def __exit__(self, *a): return False

class FakeST(types.ModuleType):
    def __init__(self, inputs):
        super().__init__("streamlit")
        self.inputs = inputs
        self.metrics = {}
        self.codes = []
        self.msgs = []
        self.sidebar = self
    def _get(self, label, default):
        return self.inputs.get(label, default)
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def set_page_config(self, **k): pass
    def markdown(self, *a, **k): self.msgs.append(("md", a[0] if a else ""))
    def title(self, *a, **k): pass
    def caption(self, *a, **k): pass
    def header(self, *a, **k): pass
    def subheader(self, *a, **k): pass
    def divider(self): pass
    def number_input(self, label, min_value=None, max_value=None, value=None, step=None, format=None, **k):
        return self._get(label, value)
    def radio(self, label, options, **k): return self._get(label, options[0])
    def selectbox(self, label, options, **k): return self._get(label, options[0])
    def select_slider(self, label, options, **k): return self._get(label, options[0])
    def checkbox(self, label, **k): return self._get(label, False)
    def success(self, m): self.msgs.append(("success", m))
    def info(self, m): self.msgs.append(("info", m))
    def warning(self, m): self.msgs.append(("warning", m))
    def error(self, m): self.msgs.append(("error", m))
    def metric(self, label, value, **k): self.metrics[label] = value
    def code(self, s, **k): self.codes.append(s)
    def columns(self, n): return [self] * (n if isinstance(n, int) else len(n))
    def tabs(self, names): return [Ctx() for _ in names]
    def container(self): return Ctx()

def run(path, inputs):
    st = FakeST(inputs)
    sys.modules["streamlit"] = st
    src = open(path, encoding="utf-8").read()
    g = {"__name__": "__main__"}
    exec(compile(src, path, "exec"), g)
    keep = {k: g.get(k) for k in ["asc","v_dist","vol_sugerido","t_horas_sugerido","dwell_sugerido","ciclos_final","vol_total_final","vol_dpca_final","dwell_diurno_dpca","recambios_dpca","hallazgo_vol","transporte_val","sol_dpa_ciclos","sol_dpca_diurna","last_fill","noc_dpca","icodextrina_recomendada","ktv_p","ktv_r","ccr_p","ccr_r","uf_neta","urgencia","vexus_grade"]}
    return {"vars": keep, "metrics": st.metrics, "codes": st.codes, "msgs": [m for m in st.msgs if m[0] != "md"]}

if __name__ == "__main__":
    cases = json.load(open(sys.argv[2]))
    out = [run(sys.argv[1], c) for c in cases]
    json.dump(out, sys.stdout, ensure_ascii=False, default=str)

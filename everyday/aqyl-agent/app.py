"""Aqyl Agent: Streamlit-интерфейс (RU/KZ)."""
import os
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from aqyl.columns import detect_columns
from aqyl.engine import ColumnsMissing, build_proposal
from aqyl.i18n import check_text, tr
from aqyl.loader import LoadError, load_xlsx
from aqyl.planner import PlannerError, make_plan
from aqyl.report import audit_markdown, write_clean_xlsx
from aqyl.verify import verify

load_dotenv(Path(__file__).parent / ".env")
SAMPLE = Path(__file__).parent / "sample" / "dirty_students.xlsx"
USE_CLAUDE = bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())

st.set_page_config(page_title="Aqyl Agent", page_icon="🧠", layout="wide")
lang = st.sidebar.radio("Язык / Тіл", ["ru", "kk"], format_func=lambda x: {"ru": "Русский", "kk": "Қазақша"}[x])
t = lambda k: tr(lang, k)  # noqa: E731

st.title(t("title"))
st.caption(t("subtitle"))
st.sidebar.info(t("mode_claude") if USE_CLAUDE else t("mode_basic"))

# ---- 1. файл ----
up = st.file_uploader(t("upload"), type=None)
if st.button(t("use_sample")):
    st.session_state.update(src=("dirty_students.xlsx", SAMPLE.read_bytes()), proposal=None, result=None)
if up is not None and st.session_state.get("src_id") != up.file_id:
    st.session_state.update(src=(up.name, up.getvalue()), src_id=up.file_id, proposal=None, result=None)

src = st.session_state.get("src")
if not src:
    st.stop()
try:
    df = load_xlsx(*src)
except LoadError as e:
    st.error(t(e.code))
    st.stop()
st.write(f"**{src[0]}**: {len(df)} {t('rows').lower()}")
st.dataframe(df.head(10), width="stretch")

# ---- 2. запрос и план ----
request = st.text_input(t("request"), placeholder=t("request_ph"))
if st.button(t("make_plan"), type="primary"):
    st.session_state.update(proposal=None, result=None)
    try:
        plan, mode = make_plan(request, USE_CLAUDE)
        if not plan:
            st.error(t("err_no_plan"))
        else:
            st.session_state.update(plan=plan, mode=mode, request=request)
    except PlannerError as e:
        st.error(t("err_empty_request") if str(e) == "EMPTY_REQUEST" else str(e))

plan = st.session_state.get("plan")
if not plan:
    st.stop()

st.subheader(t("plan"))
if st.session_state.get("mode") == "basic_fallback":
    st.warning(t("mode_fallback"))
for i, tool in enumerate(plan, 1):
    st.write(f"{i}. {t('tool_' + tool)}")

# ---- 3. колонки ----
cols = detect_columns(df)
opts = [None] + list(df.columns)
fmt = lambda x: t("none") if x is None else str(x)  # noqa: E731
try:
    prop = build_proposal(df, plan, cols)
except ColumnsMissing as miss:
    st.warning(t("pick_cols"))
    if "name" in miss.missing:
        cols["name"] = st.selectbox(t("col_name"), opts, format_func=fmt)
    if "phone" in miss.missing:
        cols["phone"] = st.selectbox(t("col_phone"), opts, format_func=fmt)
    try:
        prop = build_proposal(df, plan, cols)
    except ColumnsMissing:
        st.stop()
if cols.get("phone") and "fix_phones" in plan:
    share = df[cols["phone"]].dropna().astype(str).str.count(r"\d").ge(7).mean()
    if share < 0.5:
        st.error(t("err_bad_phone_col"))
        st.stop()

# ---- 4. предпросмотр ----
dels = sum(c.kind == "delete_row" for c in prop.changes)
st.subheader(t("preview"))
st.write(f"**{len(prop.changes)}** {t('changes')}, из них **{dels}** {t('to_delete')}")
if not prop.changes:
    st.success(t("nothing"))
else:
    st.dataframe(pd.DataFrame([{
        t("col_row"): c.row, t("col_col"): c.column, t("col_old"): c.old,
        t("col_new"): "🗑" if c.kind == "delete_row" else c.new, t("col_reason"): c.reason} for c in prop.changes]),
        width="stretch", hide_index=True)
if prop.issues:
    with st.expander(f"{t('issues')}: {len(prop.issues)}"):
        st.dataframe(pd.DataFrame([{t("col_row"): i.row, t("col_col"): i.column, t("col_old"): i.value,
                                    t("col_reason"): i.reason} for i in prop.issues]), hide_index=True)

# ---- 5. применить + проверка ----
if prop.changes and st.button(t("apply"), type="primary"):
    out_dir = Path(tempfile.mkdtemp(prefix="aqyl_"))
    out = out_dir / "clean.xlsx"
    write_clean_xlsx(df, prop.changes, out)
    rep = verify(df, out, prop.changes, cols)
    md = audit_markdown(src[0], st.session_state.get("request", ""), st.session_state.get("mode", ""),
                        prop, prop.changes, rep, lang)
    st.session_state["result"] = (rep, out.read_bytes(), md)

res = st.session_state.get("result")
if res and prop.changes:
    rep, xlsx_bytes, md = res
    st.subheader(t("verify"))
    (st.success if rep.ok else st.error)(t("all_ok") if rep.ok else t("problems"))
    c1, c2 = st.columns(2)
    c1.metric(t("rows"), str(rep.rows_after))
    c1.caption(f"{t('was')} {rep.rows_before}")
    for k, v in rep.errors_before.items():
        c2.write(f"{t('errors')} «{t('kind_' + k)}»: {t('was')} **{v}**, {t('left')} **{rep.errors_after.get(k, 0)}**")
    for c in rep.checks:
        st.write(f"{'✅' if c.ok else '❌'} {check_text(lang, c.code, c.params)}")
    d1, d2 = st.columns(2)
    d1.download_button(t("dl_xlsx"), xlsx_bytes, "clean.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    d2.download_button(t("dl_audit"), md.encode("utf-8"), "audit_report.md", "text/markdown")

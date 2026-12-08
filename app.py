import io
import base64
import zipfile
import streamlit as st
from PIL import Image

from pattern_engine import Params, base_measures
from svg_export import (build_body_for, build_sleeve, needs_sleeve,
                        split_svg_to_a4_pages, svg_pages_to_pdf_bytes)
from pose_estimator import estimate_proportions
from garment_classifier import classify_garment, label_ru, GARMENTS

st.set_page_config(
    page_title="PatternMaker · выкройка по фото",
    page_icon="🧵",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def load_css(path="style.css"):
    with open(path, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


load_css()

HEADER_HTML = """
<div class="app-header">
  <div class="app-logo">🧵</div>
  <div>
    <h1>PatternMaker</h1>
    <p>Фото + параметры → выкройка в масштабе 1:1 → печать A4 / PDF</p>
  </div>
</div>
"""
st.markdown(HEADER_HTML, unsafe_allow_html=True)


def steps(state: int):
    labels = ["Фото", "Параметры", "Выкройка"]
    html = '<div class="steps">'
    for i, label in enumerate(labels, 1):
        cls = "step"
        if i < state:
            cls += " done"
        if i == state:
            cls += " active"
        html += (f'<div class="{cls}"><div class="num">{i}</div>'
                 f'<div>{label}</div></div>')
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


left, right = st.columns([1, 1], gap="large")

with left:
    steps(1)
    st.markdown(
        '<div class="card"><h3>1. Фото изделия</h3>'
        '<div class="sub">Загрузите фото — мы определим тип изделия '
        'и пропорции тела</div>',
        unsafe_allow_html=True,
    )

    photo = st.file_uploader(
        "Фото (JPG/PNG)",
        type=["jpg", "jpeg", "png"],
        label_visibility="collapsed",
    )
    cv_data = {}
    detected = None

    if photo:
        img = Image.open(photo)
        st.image(img, use_column_width=True)

        if st.button("Определить тип изделия", use_container_width=True):
            with st.spinner("Анализируем фото..."):
                detected = classify_garment(photo.getvalue())
                cv_data = estimate_proportions(photo.getvalue(), 170)
            st.session_state["detected"] = detected
            st.session_state["cv_data"] = cv_data

        detected = st.session_state.get("detected")
        cv_data = st.session_state.get("cv_data", {})

        if detected:
            conf = detected["confidence"]
            src = detected["source"]
            src_ru = {"clip": "CLIP", "heuristic": "эвристика",
                      "fallback": "по умолчанию"}.get(src, src)
            st.info(
                f"Определено: **{label_ru(detected['garment'])}** "
                f"· уверенность {conf:.0%} ({src_ru})"
            )

        if cv_data:
            c = cv_data.get("confidence", 0)
            if c > 0.4:
                st.success(f"Пропорции тела определены ({c:.0%})")
            else:
                st.markdown(
                    '<div class="note">Поза не распознана — '
                    'используем типовые пропорции.</div>',
                    unsafe_allow_html=True,
                )
    st.markdown("</div>", unsafe_allow_html=True)

    steps(2)
    st.markdown(
        '<div class="card"><h3>2. Параметры изделия</h3>'
        '<div class="sub">Чем точнее — тем лучше посадка</div>',
        unsafe_allow_html=True,
    )

    # ---- тип изделия: ручная корректировка ----
    default_garment = (st.session_state.get("detected") or {}).get(
        "garment", "jumpsuit")
    garment = st.selectbox(
        "Тип изделия (можно скорректировать)",
        GARMENTS,
        index=GARMENTS.index(default_garment),
        format_func=label_ru,
    )

    c1, c2 = st.columns(2)
    with c1:
        size = st.number_input("Размер (рус.)", 36, 60, 38)
        height = st.number_input("Рост, см", 140, 210, 170)
        material = st.selectbox(
            "Материал",
            ["stretch", "knit", "woven"],
            format_func=lambda x: {"stretch": "Стрейч",
                                   "knit": "Трикотаж",
                                   "woven": "Ткань"}[x],
        )
    with c2:
        sleeve_len = st.number_input("Длина рукава, см", 30, 80, 58)
        cuff_w = st.slider("Ширина манжеты, см", 3.0, 12.0, 6.0)
        ease_chest = st.slider("Прибавка к груди, см", 0.0, 20.0, 10.0)

    with st.expander("Дополнительные прибавки"):
        ease_waist = st.slider("Прибавка к талии, см", 0.0, 25.0, 12.0)
        ease_hip = st.slider("Прибавка к бедрам, см", 0.0, 20.0, 10.0)
        ease_crotch = st.slider("Глубина сидения, см", 0.0, 10.0, 4.0)

    if photo and st.session_state.get("cv_data"):
        cv_data = estimate_proportions(photo.getvalue(), height)

    params = Params(
        size=size,
        height=height,
        sleeve_len=sleeve_len,
        material=material,
        ease_chest=ease_chest,
        ease_waist=ease_waist,
        ease_hip=ease_hip,
        ease_crotch=ease_crotch,
        cuff_width=cuff_w,
        garment=garment,
        cv=cv_data,
    )
    st.markdown("</div>", unsafe_allow_html=True)

with right:
    steps(3)
    st.markdown(
        '<div class="card"><h3>3. Выкройка</h3>'
        '<div class="sub">Масштаб 1:1 · контрольный квадрат 10×10 см</div>',
        unsafe_allow_html=True,
    )

    build = st.button("Построить выкройку", type="primary",
                      use_container_width=True)

    if build:
        m = base_measures(params)
        svg_body = build_body_for(garment, m)
        svg_sleeve = build_sleeve(m) if needs_sleeve(garment) else None

        # мерки
        metrics = {
            "Грудь (1/2)": m["chest_half"],
            "Талия (1/2)": m["waist_half"],
            "Бёдра (1/2)": m["hip_half"],
            "Длина спины": m["back_len"],
            "Длина рукава": m["sleeve_len"],
            "Глубина сидения": m["crotch_depth"],
        }
        metrics_html = '<div class="metrics">' + "".join(
            f'<div class="metric"><div class="k">{k}</div>'
            f'<div class="v">{v:.1f} см</div></div>'
            for k, v in metrics.items()
        ) + "</div>"
        st.markdown(metrics_html, unsafe_allow_html=True)

        # превью + SVG
        items = [(f"{label_ru(garment)} — корпус", svg_body, "body")]
        if svg_sleeve:
            items.append(("Рукав (×2)", svg_sleeve, "sleeve"))

        for title, svg, key in items:
            st.markdown(f"**{title}**")
            b64 = base64.b64encode(svg.encode()).decode()
            st.markdown(
                f'<div class="pattern-frame">'
                f'<img src="data:image/svg+xml;base64,{b64}"/>'
                f"</div>",
                unsafe_allow_html=True,
            )
            st.download_button(
                f"⬇️ Скачать SVG — {title}",
                svg,
                file_name=f"{key}.svg",
                mime="image/svg+xml",
                key=f"dl_{key}",
                use_container_width=True,
            )

        # ---- A4 ----
        st.markdown("---")
        st.markdown("**Печать A4 (1:1)**")
        pages_body = split_svg_to_a4_pages(svg_body)
        all_pages = list(pages_body)
        pages_sleeve = []
        if svg_sleeve:
            pages_sleeve = split_svg_to_a4_pages(svg_sleeve)
            all_pages += pages_sleeve
        st.caption(
            f"Всего страниц A4: {len(all_pages)} "
            f"({len(pages_body)} корпус"
            + (f" + {len(pages_sleeve)} рукав" if pages_sleeve else "")
            + "). Печатайте с масштабом 100%.")

        b64 = base64.b64encode(all_pages[0].encode()).decode()
        st.markdown(
            f'<div class="pattern-frame">'
            f'<img src="data:image/svg+xml;base64,{b64}" '
            f'style="max-width:60%"/></div>',
            unsafe_allow_html=True,
        )

        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as z:
            for i, p in enumerate(all_pages, 1):
                z.writestr(f"page_{i:02d}.svg", p)
        st.download_button(
            "⬇️ Скачать все страницы A4 (ZIP)",
            zip_buf.getvalue(),
            "pattern_a4.zip",
            "application/zip",
            use_container_width=True,
        )

        # ---- PDF ----
        st.markdown("---")
        st.markdown("**PDF для печати 1:1**")
        st.caption(
            "A4, масштаб 1:1. При печати выберите «Реальный размер» (100%), "
            "иначе контрольный квадрат 10×10 см будет неверным."
        )

        pdf_col1, pdf_col2 = st.columns([2, 1])
        with pdf_col1:
            try:
                with st.spinner("Собираем PDF..."):
                    pdf_bytes = svg_pages_to_pdf_bytes(all_pages)
                st.download_button(
                    "⬇️ Скачать PDF (все страницы, A4)",
                    data=pdf_bytes,
                    file_name=f"pattern_{garment}_A4.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key="dl_pdf_all",
                )
                st.success(
                    f"PDF готов · {len(all_pages)} стр. · "
                    f"{len(pdf_bytes)/1024:.0f} КБ"
                )
            except Exception as e:
                st.error("Не удалось собрать PDF.")
                st.code(str(e), language="text")
                st.info(
                    "Установите пакет: `pip install svglib reportlab`\n\n"
                    "Либо используйте ZIP со SVG-страницами."
                )
        with pdf_col2:
            try:
                pdf_body = svg_pages_to_pdf_bytes(pages_body)
                st.download_button(
                    "⬇️ PDF — корпус",
                    data=pdf_body,
                    file_name="pattern_body.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key="dl_pdf_body",
                )
            except Exception:
                pass
            if pages_sleeve:
                try:
                    pdf_sleeve = svg_pages_to_pdf_bytes(pages_sleeve)
                    st.download_button(
                        "⬇️ PDF — рукав",
                        data=pdf_sleeve,
                        file_name="pattern_sleeve.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        key="dl_pdf_sleeve",
                    )
                except Exception:
                    pass

    else:
        st.markdown(
            '<div class="pattern-frame" style="height:260px;color:#B9B2CE;'
            'flex-direction:column;gap:8px">'
            '<div style="font-size:42px">📐</div>'
            '<div style="font-size:14px">Заполните параметры слева и нажмите '
            "«Построить выкройку»</div></div>",
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)

FOOTER_HTML = (
    '<div style="text-align:center;color:#B9B2CE;font-size:12px;'
    'margin-top:18px">PatternMaker · прототип · выкройки базовые, '
    "требуют примерки</div>"
)
st.markdown(FOOTER_HTML, unsafe_allow_html=True)
import html
import math
import os
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="名刺サイズ POP自動生成ツール", layout="wide")


# --- Gemini 構造化出力スキーマ ---
class CardPopContent(BaseModel):
    one_liner: str = Field(
        description=(
            "名刺サイズPOPに載せる一言コメント（24〜42文字以内）。"
            "味の特徴・素材・食べ方がパッと伝わる自然な語り口。改行を1回入れて読みやすくしてよい。"
            "誇大表現や煽り文句（「至福」「絶対買い」など）は避ける。"
        )
    )
    recommended_theme: Literal["classic", "seasonal", "craft", "warm"] = Field(
        description=(
            "商品の雰囲気に合う配色テーマ。"
            "classic=定番・落ち着き（深緑）、"
            "seasonal=旬・フレッシュ（茜色）、"
            "craft=こだわり・和風（濃紺）、"
            "warm=惣菜・おやつ・温かみ（焦げ茶）"
        )
    )


# --- デザインテーマ定義 ---
THEMES = {
    "classic": {
        "label": "深緑（定番・落ち着き）",
        "bg": "#FAF9F5",
        "border": "#2D4A3E",
        "accent": "#2D4A3E",
        "comment_bg": "#EEF3EF",
        "text": "#1F2421",
        "subtext": "#555B57",
    },
    "seasonal": {
        "label": "茜色（季節・フレッシュ）",
        "bg": "#FFFFFF",
        "border": "#B84A39",
        "accent": "#B84A39",
        "comment_bg": "#FDF0EE",
        "text": "#222222",
        "subtext": "#5A5250",
    },
    "craft": {
        "label": "濃紺（こだわり・和）",
        "bg": "#F9FAFC",
        "border": "#263859",
        "accent": "#263859",
        "comment_bg": "#EDF1F7",
        "text": "#1D2430",
        "subtext": "#4E5869",
    },
    "warm": {
        "label": "焦げ茶（惣菜・おやつ）",
        "bg": "#FDF9F3",
        "border": "#7A4B2A",
        "accent": "#7A4B2A",
        "comment_bg": "#F5ECE0",
        "text": "#2B2118",
        "subtext": "#5C4B3B",
    },
}


def get_server_api_key() -> str:
    """サーバー側の Secrets または環境変数からAPIキーを取得する"""
    try:
        if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
            return str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "").strip()


def generate_card_with_gemini(
    api_key: str,
    product_name: str,
    features: str,
) -> CardPopContent:
    client = genai.Client(api_key=api_key)

    system_instruction = """
あなたは地域密着型のこだわりスーパーマーケットの熟練売場担当者です。
棚に差し込む「名刺サイズ（91mm×55mm）横書きPOP」に載せる【一言コメント】を作成してください。

【ルール】
- 文字数は24〜42文字以内。短く、ひと目で意味が入ってくること。
- お客様にそっと伝えるような誠実で自然な日本語にすること。
- 大げさな宣伝文句（「絶品！」「至福の味わい」「大人気！」など）は使わないこと。
- 「どんな味か」「何が良いか」「どう食べると美味しいか」のどれか1点に絞ること。
"""

    prompt = f"""
以下の商品の名刺サイズPOP用「一言コメント」と「配色テーマ」を作成してください。

- 商品名: {product_name}
- 商品の特徴・メモ:
{features}
"""

    response = client.models.generate_content(
        model="gemini-3-flash-preview",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=CardPopContent,
            temperature=0.7,
        ),
    )
    return response.parsed


def build_card_html(
    theme_key: str,
    product_name: str,
    one_liner: str,
    base_price: int,
    tax_rate: int,
    print_count: int,
) -> str:
    t = THEMES[theme_key]
    tax_included = math.floor(base_price * (1 + tax_rate / 100))

    e_name = html.escape(product_name)
    e_comment = html.escape(one_liner).replace("\n", "<br>")

    if len(product_name) <= 13:
        name_size = "15pt"
    elif len(product_name) <= 19:
        name_size = "13pt"
    else:
        name_size = "11.5pt"

    single_card_markup = f"""
    <div class="biz-card">
      <div class="card-top-bar"></div>
      <div class="card-inner">
        <div class="product-name" style="font-size: {name_size};">{e_name}</div>
        <div class="comment-area">{e_comment}</div>
        <div class="price-area">
          <span class="price-label">本体</span>
          <span class="price-main">{base_price:,}</span>
          <span class="price-yen">円</span>
          <span class="price-tax">（税込 {tax_included:,}円）</span>
        </div>
      </div>
    </div>
    """

    sheet_cards = "\n".join([single_card_markup for _ in range(print_count)])

    return f"""
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@500;700&display=swap');

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  body {{
    background-color: #E5E7EB;
    font-family: 'Noto Sans JP', sans-serif;
    padding: 16px;
    display: flex;
    flex-direction: column;
    align-items: center;
  }}

  .toolbar {{
    width: 100%;
    max-width: 680px;
    background: #FFFFFF;
    padding: 12px 16px;
    border-radius: 8px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.08);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 18px;
  }}

  .toolbar span {{
    font-size: 12.5px;
    color: #374151;
    line-height: 1.4;
  }}

  .print-btn {{
    background-color: {t["accent"]};
    color: #FFFFFF;
    border: none;
    padding: 10px 18px;
    font-size: 13.5px;
    font-weight: 700;
    border-radius: 6px;
    cursor: pointer;
    white-space: nowrap;
  }}

  .print-btn:hover {{
    opacity: 0.9;
  }}

  .preview-label {{
    font-size: 12px;
    font-weight: 700;
    color: #4B5563;
    margin-bottom: 8px;
  }}

  /* 画面確認用（実寸の約1.35倍拡大表示） */
  .screen-preview-wrap {{
    margin-bottom: 24px;
    transform: scale(1.35);
    transform-origin: top center;
    height: 78mm;
  }}

  /* 名刺サイズ実寸: 横91mm × 縦55mm */
  .biz-card {{
    width: 91mm;
    height: 55mm;
    background-color: {t["bg"]};
    border: 0.35mm dashed #9CA3AF;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    position: relative;
    box-shadow: 0 4px 12px rgba(0,0,0,0.12);
  }}

  .card-top-bar {{
    height: 3.2mm;
    width: 100%;
    background-color: {t["accent"]};
    flex-shrink: 0;
  }}

  .card-inner {{
    flex: 1;
    padding: 3.2mm 4.5mm 3mm 4.5mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  .product-name {{
    font-weight: 700;
    color: {t["text"]};
    line-height: 1.25;
    border-bottom: 0.4mm solid {t["border"]};
    padding-bottom: 1.6mm;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}

  .comment-area {{
    background-color: {t["comment_bg"]};
    border-left: 1mm solid {t["accent"]};
    padding: 1.8mm 2.6mm;
    font-size: 9.2pt;
    font-weight: 500;
    color: {t["text"]};
    line-height: 1.42;
    border-radius: 0.8mm;
    margin: 1.5mm 0;
  }}

  .price-area {{
    display: flex;
    align-items: baseline;
    justify-content: flex-end;
    color: {t["accent"]};
    line-height: 1;
  }}

  .price-label {{
    font-size: 8pt;
    font-weight: 700;
    margin-right: 1.2mm;
    color: {t["subtext"]};
  }}

  .price-main {{
    font-size: 21pt;
    font-weight: 700;
    letter-spacing: -0.02em;
  }}

  .price-yen {{
    font-size: 10pt;
    font-weight: 700;
    margin-left: 0.6mm;
  }}

  .price-tax {{
    font-size: 8pt;
    font-weight: 500;
    color: {t["subtext"]};
    margin-left: 1.5mm;
  }}

  .print-sheet {{
    display: none;
  }}

  @page {{
    size: A4 portrait;
    margin: 8mm;
  }}

  @media print {{
    body {{
      background: none;
      padding: 0;
      display: block;
    }}
    .toolbar,
    .preview-label,
    .screen-preview-wrap {{
      display: none !important;
    }}
    .print-sheet {{
      display: grid;
      grid-template-columns: repeat(2, 91mm);
      grid-auto-rows: 55mm;
      gap: 0;
      justify-content: center;
      align-content: start;
    }}
    .biz-card {{
      box-shadow: none;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }}
  }}
</style>
</head>
<body>

  <div class="toolbar">
    <span>印刷するとA4用紙に名刺サイズ（91×55mm）が<b>{print_count}枚分</b>並びます。<br>※ 印刷設定の「倍率：100%」を選んでください。</span>
    <button class="print-btn" onclick="window.print()">🖨️ 名刺サイズPOPを印刷 / PDF</button>
  </div>

  <div class="preview-label">▼ 仕上がりプレビュー（実寸 91mm × 55mm の拡大表示）</div>
  <div class="screen-preview-wrap">
    {single_card_markup}
  </div>

  <div class="print-sheet">
    {sheet_cards}
  </div>

</body>
</html>
"""


# --- UI構築 ---
st.title("🏷️ 名刺サイズ POP自動生成（91mm × 55mm 横書き）")

if "card_data" not in st.session_state:
    st.session_state.card_data = {
        "one_liner": "美山の平飼い卵と牛乳だけで丁寧に蒸し上げた、やさしい甘さのプリンです。",
        "theme": "classic",
    }

col_input, col_preview = st.columns([1, 1.25], gap="large")

with col_input:
    st.subheader("1. 商品情報の入力")
    with st.form("input_form"):
        product_name = st.text_input(
            "商品名（必須）",
            value="京都・美山平飼い卵の濃厚プリン",
        )
        features = st.text_area(
            "商品の特徴・メモ（AIが一言コメントに要約します）",
            value="・美山の平飼い卵と牛乳を使用\n・香料や保存料は不使用\n・固すぎずとろけすぎない食感",
            height=100,
        )

        p_col1, p_col2, p_col3 = st.columns([1.2, 1, 1])
        with p_col1:
            base_price = st.number_input(
                "本体価格（税抜・円）",
                min_value=1,
                max_value=999999,
                value=380,
                step=10,
            )
        with p_col2:
            tax_rate = st.selectbox("税率", options=[8, 10], index=0)
        with p_col3:
            print_count = st.selectbox("A4印刷枚数", options=[1, 2, 4, 6, 8, 10], index=5)

        submitted = st.form_submit_button(
            "✨ AIで一言コメントを作成",
            use_container_width=True,
            type="primary",
        )

    if submitted:
        api_key = get_server_api_key()
        if not api_key:
            st.error("サーバー側に GEMINI_API_KEY が設定されていません。")
        elif not product_name.strip():
            st.error("商品名を入力してください。")
        else:
            with st.spinner("一言コメントを作成中..."):
                try:
                    result = generate_card_with_gemini(
                        api_key=api_key,
                        product_name=product_name,
                        features=features,
                    )
                    st.session_state.card_data = {
                        "one_liner": result.one_liner,
                        "theme": result.recommended_theme,
                    }
                    st.success("生成しました！下の欄でそのまま微調整できます。")
                except Exception as e:
                    st.error(f"エラーが発生しました: {e}")

    st.divider()
    st.subheader("2. 文言・色の微調整")

    theme_keys = list(THEMES.keys())
    current_idx = theme_keys.index(st.session_state.card_data["theme"])
    selected_theme = st.selectbox(
        "カラーライン",
        options=theme_keys,
        index=current_idx,
        format_func=lambda k: THEMES[k]["label"],
    )
    st.session_state.card_data["theme"] = selected_theme

    st.session_state.card_data["one_liner"] = st.text_area(
        "一言コメント（25〜40文字目安・改行も反映されます）",
        value=st.session_state.card_data["one_liner"],
        height=80,
    )

with col_preview:
    st.subheader("3. プレビュー・印刷")
    card_html = build_card_html(
        theme_key=st.session_state.card_data["theme"],
        product_name=product_name,
        one_liner=st.session_state.card_data["one_liner"],
        base_price=int(base_price),
        tax_rate=int(tax_rate),
        print_count=int(print_count),
    )
    components.html(card_html, height=460, scrolling=False)

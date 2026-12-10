import html
import math
import os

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
            "名刺サイズPOPに載せる商品説明文（40〜65文字以内）。"
            "素材や製法、味わい、食べ方のポイントを少し詳しく、落ち着いた上品な日本語でまとめる。"
            "読みやすさのため改行を1〜2回入れてよい。誇大表現や煽り文句（「至福」「絶対買い」など）は避ける。"
        )
    )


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
あなたは上質な食材を扱うこだわりスーパーマーケットの熟練売場担当者です。
棚に差し込む「名刺サイズ（91mm×55mm）横書きPOP」に載せる【商品説明文】を作成してください。

【ルール】
- 文字数は40〜65文字以内。名刺サイズに収まりつつ、素材やこだわり・食べ方が具体的に伝わるようにすること。
- 読みやすくなるよう、適度に改行（1〜2回）を入れること。
- お客様にそっと伝えるような誠実で上品な日本語にすること。
- 大げさな宣伝文句（「絶品！」「至福の味わい」「大人気！」など）は使わないこと。
"""

    prompt = f"""
以下の商品の名刺サイズPOP用「商品説明文」を作成してください。

- 商品名: {product_name}
- 商品の特徴・メモ:
{features}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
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
    product_name: str,
    one_liner: str,
    base_price: int,
    tax_rate: int,
    unit_value: float,
    unit_label: str,
) -> str:
    tax_included = math.ceil(round(base_price * (1 + tax_rate / 100), 6))

    e_name = html.escape(product_name)
    e_comment = html.escape(one_liner).replace("\n", "<br>")

    if unit_value > 0:
        formatted_val = (
            f"{int(unit_value):,}"
            if float(unit_value).is_integer()
            else f"{unit_value:g}"
        )
        e_unit = f"{formatted_val}{html.escape(unit_label)}"
    else:
        e_unit = ""

    if len(product_name) <= 13:
        name_size = "14.5pt"
    elif len(product_name) <= 19:
        name_size = "12.5pt"
    else:
        name_size = "11pt"

    comment_size = "8.1pt" if len(one_liner) > 52 else "8.5pt"

    card_markup = f"""
    <div class="biz-card">
      <div class="outer-border">
        <div class="inner-border">
          <div class="product-name" style="font-size: {name_size};">{e_name}</div>
          <div class="divider"></div>
          <div class="comment-area" style="font-size: {comment_size};">{e_comment}</div>
          <div class="bottom-row">
            <div class="unit-area">{e_unit}</div>
            <div class="price-area">
              <span class="price-main">{tax_included:,}</span>
              <span class="price-yen">円</span>
            </div>
          </div>
        </div>
      </div>
    </div>
    """

    return f"""
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500&family=Noto+Serif+JP:wght@600;700&display=swap');

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  body {{
    background-color: #EBEBEB;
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
    border-radius: 6px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.08);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 18px;
  }}

  .toolbar span {{
    font-size: 12.5px;
    color: #333333;
    line-height: 1.45;
  }}

  .print-btn {{
    background-color: #111111;
    color: #FFFFFF;
    border: none;
    padding: 10px 18px;
    font-size: 13px;
    font-weight: 500;
    letter-spacing: 0.04em;
    border-radius: 4px;
    cursor: pointer;
    white-space: nowrap;
  }}

  .print-btn:hover {{
    background-color: #333333;
  }}

  .preview-label {{
    font-size: 12px;
    font-weight: 500;
    color: #555555;
    margin-bottom: 10px;
  }}

  /* 画面確認用（実寸の約1.35倍拡大表示） */
  .screen-preview-wrap {{
    transform: scale(1.35);
    transform-origin: top center;
    height: 78mm;
  }}

  /* 名刺サイズ実寸: 横91mm × 縦55mm */
  .biz-card {{
    width: 91mm;
    height: 55mm;
    background-color: #FFFFFF;
    border: 0.25mm dashed #BDBDBD;
    padding: 2.2mm;
    display: flex;
    overflow: hidden;
    position: relative;
    box-shadow: 0 4px 14px rgba(0,0,0,0.1);
  }}

  /* 上品な二重枠線 */
  .outer-border {{
    width: 100%;
    height: 100%;
    border: 0.45mm solid #1A1A1A;
    padding: 0.8mm;
    display: flex;
  }}

  .inner-border {{
    width: 100%;
    height: 100%;
    border: 0.18mm solid #1A1A1A;
    padding: 2.8mm 4.2mm 2.5mm 4.2mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  .product-name {{
    font-family: 'Noto Serif JP', serif;
    font-weight: 700;
    color: #111111;
    letter-spacing: 0.04em;
    line-height: 1.22;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}

  .divider {{
    width: 100%;
    height: 0.2mm;
    background-color: #CCCCCC;
    margin: 1mm 0 1.2mm 0;
  }}

  .comment-area {{
    font-family: 'Noto Sans JP', sans-serif;
    font-weight: 400;
    color: #262626;
    line-height: 1.42;
    letter-spacing: 0.015em;
    flex-grow: 1;
    display: flex;
    align-items: center;
    overflow: hidden;
  }}

  .bottom-row {{
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 2mm;
    padding-top: 1mm;
  }}

  .unit-area {{
    font-family: 'Noto Sans JP', sans-serif;
    font-size: 9.5pt;
    font-weight: 500;
    color: #333333;
    letter-spacing: 0.02em;
    white-space: nowrap;
  }}

  .price-area {{
    display: flex;
    align-items: baseline;
    justify-content: flex-end;
    color: #111111;
    line-height: 1;
    margin-left: auto;
  }}

  .price-main {{
    font-family: 'Noto Serif JP', serif;
    font-size: 20.5pt;
    font-weight: 700;
    letter-spacing: 0.01em;
  }}

  .price-yen {{
    font-family: 'Noto Serif JP', serif;
    font-size: 9.5pt;
    font-weight: 600;
    margin-left: 0.8mm;
  }}

  @page {{
    size: A4 portrait;
    margin: 12mm;
  }}

  @media print {{
    body {{
      background: none;
      padding: 0;
      display: block;
    }}
    .toolbar,
    .preview-label {{
      display: none !important;
    }}
    .screen-preview-wrap {{
      transform: none;
      height: auto;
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
    <span>名刺サイズ（91×55mm）を<b>1枚</b>印刷します。<br>※ 印刷設定の「倍率：100%」を選んでください。</span>
    <button class="print-btn" onclick="window.print()">🖨️ 1枚印刷 / PDF</button>
  </div>

  <div class="preview-label">▼ 仕上がりプレビュー（実寸 91mm × 55mm の拡大表示）</div>
  <div class="screen-preview-wrap">
    {card_markup}
  </div>

</body>
</html>
"""


# --- UI構築 ---
st.title("🏷️ 名刺サイズ POP自動生成（白黒・91mm × 55mm）")

if "one_liner" not in st.session_state:
    st.session_state.one_liner = (
        "美山の平飼い卵と牛乳だけで丁寧に蒸し上げました。\n"
        "香料・保存料不使用で、やさしい甘さと滑らかな口当たりです。"
    )

col_input, col_preview = st.columns([1, 1.25], gap="large")

with col_input:
    st.subheader("1. 商品情報の入力")
    with st.form("input_form"):
        product_name = st.text_input(
            "商品名（必須）",
            value="京都・美山平飼い卵の濃厚プリン",
        )
        features = st.text_area(
            "商品の特徴・メモ（AIが商品説明文にまとめます）",
            value="・美山の平飼い卵と牛乳を使用\n・香料や保存料は不使用\n・固すぎずとろけすぎない食感\n・ほろ苦いカラメルが大人にも人気",
            height=105,
        )

        p_col1, p_col2 = st.columns([1.3, 1])
        with p_col1:
            base_price = st.number_input(
                "本体価格（税抜・円）",
                min_value=1,
                max_value=999999,
                value=380,
                step=10,
            )
        with p_col2:
            tax_rate = st.selectbox("税率", options=[8, 10, 1], index=0)

        u_col1, u_col2 = st.columns([1.3, 1])
        with u_col1:
            unit_value = st.number_input(
                "内容量の数値（0なら非表示）",
                min_value=0.0,
                max_value=999999.0,
                value=120.0,
                step=10.0,
            )
        with u_col2:
            unit_label = st.selectbox(
                "単位",
                options=["g", "ml", "袋", "個", "パック", "枚", "本"],
                index=0,
            )

        submitted = st.form_submit_button(
            "✨ AIで商品説明文を作成",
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
            with st.spinner("商品説明文を作成中..."):
                try:
                    result = generate_card_with_gemini(
                        api_key=api_key,
                        product_name=product_name,
                        features=features,
                    )
                    st.session_state.one_liner = result.one_liner
                    st.success("生成しました！下の欄でそのまま微調整できます。")
                except Exception as e:
                    st.error(f"エラーが発生しました: {e}")

    st.divider()
    st.subheader("2. 文言の微調整")
    st.session_state.one_liner = st.text_area(
        "商品説明文（40〜65文字目安・改行も反映されます）",
        value=st.session_state.one_liner,
        height=95,
    )

with col_preview:
    st.subheader("3. プレビュー・印刷")
    card_html = build_card_html(
        product_name=product_name,
        one_liner=st.session_state.one_liner,
        base_price=int(base_price),
        tax_rate=int(tax_rate),
        unit_value=float(unit_value),
        unit_label=unit_label,
    )
    components.html(card_html, height=440, scrolling=False)
